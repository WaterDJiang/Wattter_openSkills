const bank = JSON.parse(document.getElementById('bank').textContent);
const questions = bank.questions;
const byId = new Map(questions.map(q => [q.id, q]));
const prefix = 'wtt-quiz:v1:' + bank.key + ':';
const app = document.getElementById('app');
const homeButton = document.getElementById('home');
document.title = bank.title + ' · 练习题库';
const rounds = new Map();
let active = location.hash.slice(1);
let persistent = true;
function storageWarning() {
  persistent = false;
  const note = document.getElementById('notice');
  note.hidden = false;
  note.textContent = '浏览器无法保存练习记录。本次仍可练习，关闭或刷新后可能丢失进度。';
}
function readRound(key, value) {
  if (!value) return;
  const r = JSON.parse(value);
  if (prefix + r.id === key && r.answers && Array.isArray(r.ids) && r.ids.length &&
      r.ids.every(id => byId.has(id)) && Number.isInteger(r.pos) && r.pos >= 0 && r.pos < r.ids.length)
    rounds.set(r.id, r);
}
try {
  for (let i = 0; i < localStorage.length; i++) {
    const key = localStorage.key(i);
    if (key.startsWith(prefix)) readRound(key, localStorage.getItem(key));
  }
} catch { storageWarning(); }
function save(r) {
  rounds.set(r.id, r);
  if (persistent) try { localStorage.setItem(prefix + r.id, JSON.stringify(r)); } catch { storageWarning(); }
}
function route(id = '') {
  active = id;
  history.replaceState(null, '', location.href.split('#')[0] + (id ? '#' + id : ''));
  render();
}
homeButton.onclick = () => route();
window.addEventListener('storage', event => {
  if (!event.key?.startsWith(prefix)) return;
  if (event.newValue) readRound(event.key, event.newValue);
  else rounds.delete(event.key.slice(prefix.length));
  if (event.key === prefix + active || !active) render();
});
function el(tag, text = '', cls = '') {
  const node = document.createElement(tag);
  node.textContent = text;
  if (cls) node.className = cls;
  return node;
}
function button(text, action, cls = '') {
  const b = el('button', text, cls);
  b.type = 'button';
  b.onclick = action;
  return b;
}
function section(title) {
  const box = el('section', '', 'card');
  if (title) box.append(el('h2', title));
  return box;
}
function field(name, control) {
  const label = el('label', name, 'field');
  label.append(control);
  return label;
}
function metrics(items) {
  const group = el('div', '', 'metrics');
  for (const [name, value] of items) {
    const item = el('div');
    item.append(el('strong', String(value)), el('small', name));
    group.append(item);
  }
  return group;
}
function distribution(pool) {
  const mix = el('div', '', 'distribution');
  const bar = el('div', '', 'distribution-bar');
  bar.setAttribute('aria-hidden', 'true');
  const legend = el('div', '', 'mix-list');
  for (const [type, count] of Object.entries(inventory(pool))) {
    if (!count) continue;
    const segment = el('i');
    segment.dataset.type = type;
    segment.style.flexGrow = count;
    bar.append(segment);
    const key = el('span', types[type] + ' ' + count, 'mix-key');
    key.dataset.type = type;
    legend.append(key);
  }
  mix.append(el('h3', '题型分布'), bar, legend);
  return mix;
}
function numberInput(max, value, min = 0) {
  const input = el('input');
  input.type = 'number';
  input.min = min;
  input.max = max;
  input.value = value;
  input.required = true;
  return input;
}
function mixedCounts(pool, amount) {
  const stock = inventory(pool);
  const counts = inventory([]);
  for (let selected = 0; selected < amount;) {
    for (const type of Object.keys(types)) {
      if (counts[type] < stock[type] && selected < amount) {
        counts[type]++;
        selected++;
      }
    }
  }
  return counts;
}
function questionPicker(pool, selection) {
  const panel = el('div');
  const search = el('input');
  search.type = 'search';
  const status = el('p', '', 'meta');
  status.setAttribute('role', 'status');
  const list = el('fieldset', '', 'choices picker');
  function updateCount() { status.textContent = '已选 ' + selection.size + ' 题 · 每轮最多 60 题'; }
  function filter() {
    const term = search.value.trim().toLowerCase();
    list.replaceChildren(el('legend', '选择本轮练习题', 'sr'));
    const matches = pool.filter(q => (q.stem + ' ' + q.topic + ' ' + types[q.type]).toLowerCase().includes(term));
    for (const q of matches) {
      const input = choice(list, 'checkbox', 'question', types[q.type] + ' · ' + q.stem, q.id, selection.has(q.id), false);
      input.onchange = () => {
        if (input.checked) selection.add(q.id);
        else selection.delete(q.id);
        updateCount();
      };
    }
    if (!matches.length) list.append(el('p', '没有匹配的题目。', 'muted'));
  }
  search.oninput = filter;
  updateCount();
  filter();
  panel.append(field('搜索题干、考点或题型', search), status, list);
  return panel;
}
function start(ids, mode) {
  const r = {id: crypto.randomUUID(), mode, ids, answers: {}, pos: 0, created: Date.now()};
  save(r);
  route(r.id);
}
function home(retry = false) {
  active = '';
  homeButton.hidden = true;
  const all = [...rounds.values()];
  const stats = progress(questions, all);
  const pending = stats.mistakes.filter(m => m.pending).map(m => byId.get(m.id));
  const first = stats.topics.reduce((n, t) => n + t.first, 0);
  const right = stats.topics.reduce((n, t) => n + t.right, 0);
  const layout = el('div', '', 'home-layout');
  const overview = section('题库概览');
  overview.classList.add('overview');
  overview.append(metrics([['题库总量', questions.length], ['待重做', pending.length],
    ['客观题首答正确率', first ? Math.round(100 * right / first) + '%' : '—']]), distribution(questions));
  layout.append(overview);
  app.replaceChildren(el('h1', bank.title), layout);
  const box = section('组一轮练习');
  const modes = el('div', '', 'modes');
  for (const [label, flag] of [['题库抽题', false], ['错题重做', true]]) {
    const b = button(label, () => home(flag));
    b.setAttribute('aria-pressed', String(flag === retry));
    modes.append(b);
  }
  box.append(modes);
  const pool = retry ? pending : questions;
  if (pool.length) {
    const form = el('form');
    const max = Math.min(MAX_PAPER_SIZE, pool.length);
    const amount = numberInput(max, Math.min(bank.defaultCount, max), 1);
    const method = el('select');
    for (const name of ['按总题数', '按题型数量', '手动选题']) method.add(new Option(name));
    const controls = el('div', '', 'form-fields');
    controls.append(field('组题方式', method));
    const countsPane = el('div', '', 'grid');
    const stock = inventory(pool);
    const counts = mixedCounts(pool, amount.valueAsNumber);
    const inputs = {};
    const selection = new Set();
    function configure() {
      controls.dataset.method = method.selectedIndex;
      countsPane.replaceChildren();
      if (!method.selectedIndex) countsPane.append(field('本轮题量（最多 ' + max + '）', amount));
      else if (method.selectedIndex === 2) countsPane.append(questionPicker(pool, selection));
      else for (const [type, name] of Object.entries(types)) {
        inputs[type] ??= numberInput(Math.min(stock[type], MAX_PAPER_SIZE), counts[type]);
        countsPane.append(field(name + '（共 ' + stock[type] + '）', inputs[type]));
      }
    }
    method.onchange = configure;
    configure();
    const err = el('p', '', 'error');
    err.setAttribute('role', 'alert');
    const submit = el('button', retry ? '开始重做' : '开始练习', 'primary');
    controls.append(countsPane);
    form.append(controls, err, submit);
    form.onsubmit = event => {
      event.preventDefault();
      try {
        if (method.selectedIndex === 2) {
          if (!selection.size || selection.size > MAX_PAPER_SIZE) throw Error('请选择 1–60 道练习题');
          start([...selection], retry ? 'retry' : 'practice');
          return;
        }
        const request = method.selectedIndex ? Object.fromEntries(Object.entries(inputs).map(([k,v]) => [k, v.valueAsNumber]))
          : mixedCounts(pool, amount.valueAsNumber);
        const papers = all.filter(r => r.mode === 'practice').map(r => ({ids:r.ids, fromBank:true}));
        const selected = selectFromBank(pool, papers, all, request);
        start(selected.map(q => q.id), retry ? 'retry' : 'practice');
      } catch (e) { err.textContent = e.message; }
    };
    box.append(form);
  } else box.append(el('p', '没有待重做的错题。', 'muted'));
  layout.append(box);
  if (all.length) {
    const historyBox = section('练习记录');
    for (const r of all.sort((a,b) => b.created - a.created)) {
      const score = roundScore(r, byId);
      const row = el('div', '', 'row history');
      const info = el('div');
      info.append(el('strong', (r.mode === 'retry' ? '错题重做' : '题库练习') + ' · ' + r.ids.length + ' 题'),
        el('div', new Date(r.created).toLocaleString('zh-CN') + ' · ' +
          (score.complete ? score.points + ' 分' : '已评 ' + score.graded + ' 题'), 'meta'));
      row.append(info, button(score.complete ? '查看成绩' : '继续练习', () => {
        if (score.complete && !r.finished) { r.finished = true; save(r); }
        route(r.id);
      }, 'compact'));
      historyBox.append(row);
    }
    app.append(historyBox);
  }
}
function choice(group, type, name, label, value, checked, disabled) {
  const wrap = el('label', '', 'choice');
  const input = el('input');
  input.type = type;
  input.name = name;
  input.value = value;
  input.checked = checked;
  input.disabled = disabled;
  wrap.append(input, el('span', label));
  group.append(wrap);
  return input;
}
function feedback(q, answer) {
  const panel = el('div', '', 'feedback');
  let label = answer.correct ? '回答正确' : '已加入错题';
  if (q.type === 'essay') label = answer.correct === null ? '对照要点自评' : answer.correct ? '要点已全部覆盖' : '有遗漏，已加入错题';
  panel.append(el('h3', label, answer.correct === null ? '' : answer.correct ? 'success' : 'wrong'));
  if (q.type === 'essay') panel.append(el('p', q.reference));
  else {
    const letter = i => String.fromCharCode(65 + i);
    panel.append(el('p', '正确答案　' + q.answer.map(letter).join('、')));
    if (q.type === 'multi' && !answer.correct) {
      const missed = q.answer.filter(i => !answer.value.includes(i));
      const extra = answer.value.filter(i => !q.answer.includes(i));
      if (missed.length) panel.append(el('p', '漏选　' + missed.map(letter).join('、')));
      if (extra.length) panel.append(el('p', '误选　' + extra.map(letter).join('、')));
    }
  }
  panel.append(el('p', q.explanation));
  const evidence = el('details');
  evidence.append(el('summary', '查看课程依据'), el('p', q.source.name + ' · ' + q.source.title + ' · 第 ' + q.source.index + ' 段', 'meta'),
    el('blockquote', q.quote));
  panel.append(evidence);
  return panel;
}
function practice(r) {
  homeButton.hidden = false;
  const q = byId.get(r.ids[r.pos]);
  const answer = r.answers[q.id];
  const heading = el('h1', r.mode === 'retry' ? '错题重做' : '题库练习');
  const step = el('div', '', 'row meta');
  step.append(el('span', '第 ' + (r.pos + 1) + ' / ' + r.ids.length + ' 题'), el('span', types[q.type] + ' · ' + q.topic));
  const bar = el('progress');
  bar.max = r.ids.length;
  bar.value = roundScore(r, byId).graded;
  bar.setAttribute('aria-label', '已评分题数');
  const card = section();
  card.append(el('h2', q.stem, 'stem'));
  app.replaceChildren(heading, step, bar, card);
  let readAnswer;
  if (q.type === 'essay') {
    const input = el('textarea');
    input.maxLength = 20000;
    input.value = answer?.value ?? r.draft ?? '';
    input.disabled = !!answer;
    input.oninput = () => { r.draft = input.value; save(r); };
    card.append(field('你的回答', input));
    readAnswer = () => input.value;
  } else {
    const group = el('fieldset', '', 'choices');
    group.append(el('legend', types[q.type] + '题选项', 'sr'));
    const selected = answer?.value ?? r.draft ?? [];
    const inputs = q.options.map((opt, i) => {
      const chosen = selected.includes(i);
      const input = choice(group, q.type === 'multi' ? 'checkbox' : 'radio',
        'option', String.fromCharCode(65 + i) + '　' + opt, i, chosen, !!answer);
      if (answer && (chosen || q.answer.includes(i))) {
        const correct = q.answer.includes(i);
        const row = input.parentElement;
        row.dataset.outcome = correct ? 'good' : 'bad';
        let status = '误选';
        if (correct) status = chosen ? '选对' : (q.type === 'multi' ? '漏选' : '正确项');
        row.append(el('small', status, 'outcome'));
      }
      return input;
    });
    readAnswer = () => inputs.filter(input => input.checked).map(input => Number(input.value));
    group.onchange = () => { r.draft = readAnswer(); save(r); };
    card.append(group);
  }
  if (!answer) {
    const err = el('p', '', 'error');
    err.setAttribute('role', 'alert');
    card.append(err, button('提交答案', () => {
      try {
        const value = readAnswer();
        r.answers[q.id] = {value, correct: grade(q, value), seq: Date.now()};
        delete r.draft;
        save(r);
        render();
      } catch (e) { err.textContent = e.message; }
    }, 'primary'));
    return;
  }
  card.append(feedback(q, answer));
  if (q.type === 'essay') {
    const rubric = el('fieldset', '', 'choices');
    rubric.append(el('legend', '勾选你的回答已覆盖的要点'));
    const checks = q.rubric.map((s,i) => choice(rubric, 'checkbox', 'rubric', s, i,
      !!answer.checks?.[i], answer.correct !== null));
    card.append(rubric);
    if (answer.correct === null) {
      card.append(button('确认自评', () => {
        answer.checks = checks.map(input => input.checked);
        answer.correct = answer.checks.every(Boolean);
        answer.seq = Date.now();
        save(r);
        render();
      }, 'primary'));
      return;
    }
  }
  const last = r.pos === r.ids.length - 1;
  card.append(button(last ? '查看本轮成绩' : '下一题', () => {
    if (last) r.finished = true;
    else r.pos++;
    save(r);
    render();
  }, 'primary'));
}
function results(r) {
  const score = roundScore(r, byId);
  const errors = r.ids.filter(id => !r.answers[id].correct);
  homeButton.hidden = false;
  const box = section('逐题回顾');
  box.classList.add('review');
  for (const [i,id] of r.ids.entries()) {
    const q = byId.get(id);
    const detail = el('details');
    const answer = r.answers[id];
    const value = q.type === 'essay' ? answer.value : answer.value.map(n => q.options[n]).join('、');
    detail.append(el('summary', (i + 1) + '. ' + (answer.correct ? '✓' : '✗') + '　' + q.stem),
      el('p', '你的回答　' + value, 'answer'), feedback(q, answer));
    box.append(detail);
  }
  const actions = el('div', '', 'actions');
  actions.append(button('再做这套题', () => start([...r.ids], r.mode)));
  if (errors.length) actions.prepend(button('重做本轮错题', () => start(errors, 'retry'), 'primary'));
  app.replaceChildren(el('h1', '本轮成绩'), metrics([['得分 / 100', score.points], ['已评题数', score.graded], ['本轮错题', errors.length]]), actions, box);
}
function render() {
  const r = rounds.get(active);
  if (!r) home();
  else if (r.finished) results(r);
  else practice(r);
}
render();
