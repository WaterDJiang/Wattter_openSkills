import { readFile, writeFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import { resolve } from 'node:path';
import { types, validateQuestions } from '../assets/exam.mjs';

const resource = (name) => readFile(new URL('../' + name, import.meta.url), 'utf8');
const digest = (text) => createHash('sha256').update(text).digest('hex');

async function build() {
  const [sourcesPath, bankPath, outPath] = process.argv.slice(2);
  if (process.argv.length !== 5 || !outPath.toLowerCase().endsWith('.html'))
    throw Error('用法：node build.mjs 段落.json 题库.json 练习.html');
  if ([sourcesPath, bankPath].some(path => resolve(path) === resolve(outPath)))
    throw Error('输出位置与输入相同');
  const sources = JSON.parse(await readFile(sourcesPath, 'utf8'));
  const bank = JSON.parse(await readFile(bankPath, 'utf8'));
  if (typeof bank.title !== 'string' || !bank.title.trim()) throw Error('缺少题库名称');
  if (!Array.isArray(sources) || !sources.length ||
      sources.some(s => !s || ![s.name, s.text, s.key, s.title].every(v => typeof v === 'string' && v.trim()) ||
        !Number.isInteger(s.index) || s.index < 1) || new Set(sources.map(s => s.key)).size !== sources.length)
    throw Error('段落文件无效，请用 prepare.py 重新提取');
  if (!bank.counts || Object.keys(bank.counts).some(k => !Object.hasOwn(types, k)) ||
      !Object.values(bank.counts).every(v => Number.isSafeInteger(v) && v >= 0) ||
      !Object.values(bank.counts).some(v => v > 0)) throw Error('请填写各题型的目标题量');
  const questions = validateQuestions(bank.questions, bank.counts, sources).map((q, i) => ({...q, id: 'q' + (i + 1)}));
  const max = Math.min(60, questions.length);
  const defaultCount = bank.defaultCount ?? Math.min(15, max);
  if (!Number.isInteger(defaultCount) || defaultCount < 1 || defaultCount > max)
    throw Error('默认每轮题量须为 1 到 ' + max + ' 的整数');
  const payload = {title: bank.title.trim(), questions, defaultCount};
  payload.key = digest(JSON.stringify(payload));
  const [template, core, app, license, style] = await Promise.all([
    resource('assets/page.html'), resource('assets/exam.mjs'), resource('assets/practice.js'), resource('LICENSE-DSH.txt'), resource('assets/theme.css')
  ]);
  const inserts = {DATA: JSON.stringify(payload).replaceAll('<', '\\u003c'), CORE: core, APP: app, LICENSE: license, STYLE: style};
  const html = template.replace(/@@(DATA|CORE|APP|LICENSE|STYLE)@@/g, (_, key) => inserts[key]);
  await writeFile(outPath, html, 'utf8');
  console.log(`${questions.length} 题 → ${outPath}`);
}

build().catch(error => { console.error(error.message); process.exitCode = 1; });
