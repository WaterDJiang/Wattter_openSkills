// Adapted from WTT 题库 0.6.1. See LICENSE-DSH.txt.
export const types = {
  single: '单选',
  multi: '多选',
  judge: '判断',
  essay: '议论',
};
export const MAX_PAPER_SIZE = 60;
export function validCounts(counts) {
  if (!counts || typeof counts !== 'object' ||
      Object.keys(counts).length !== Object.keys(types).length) return false;
  const values = Object.keys(types).map((key) => counts[key]);
  const total = values.reduce((n, value) => n + value, 0);
  return values.every((n) => Number.isInteger(n) && n >= 0) &&
    total >= 1 && total <= MAX_PAPER_SIZE;
}

export const norm = (text) =>
  text
    .normalize('NFKC')
    .replace(/[\s\p{P}]/gu, '')
    .toLowerCase();
export function validateQuestions(
  rows,
  counts,
  sources,
  existing = [],
  focus = '',
) {
  if (
    !Array.isArray(rows) ||
    rows.length !== Object.values(counts).reduce((a, b) => a + b, 0)
  )
    throw Error('生成题数与设置不符，请重试');
  const seen = new Set(existing.map((q) => norm(q.stem)));
  const actual = {};
  const textField = (value) => typeof value === 'string' && !!value.trim();
  const questions = rows.map((q, i) => {
    const fail = (message) => {
      throw Error('第 ' + (i + 1) + ' 题' + message + '，请重新生成');
    };
    if (
      !q ||
      !Object.hasOwn(types, q.type) ||
      ![q.stem, q.topic, q.explanation, q.quote].every(textField)
    )
      fail('缺少题干、考点、解析或引文');
    const source = sources.find((s) => s.key === q.source && s.text.includes(q.quote.trim()));
    if (!source)
      fail('的引文无法定位');
    if (focus && q.topic.trim() !== focus) fail('偏离指定知识点');
    if (seen.has(norm(q.stem))) fail('题干重复');
    seen.add(norm(q.stem));
    actual[q.type] = (actual[q.type] || 0) + 1;
    const options = q.type === 'essay' ? [] : q.options;
    let answer = [];
    if (q.type === 'essay') {
      if (
        !textField(q.reference) ||
        !Array.isArray(q.rubric) ||
        !q.rubric.length ||
        !q.rubric.every(textField)
      )
        fail('缺少参考答案或评分要点');
    } else {
      if (
        !Array.isArray(options) ||
        options.length < 2 ||
        options.length > 10 ||
        !options.every(textField) ||
        new Set(options.map(norm)).size !== options.length
      )
        fail('选项不完整或重复');
      if (
        q.type === 'judge' &&
        (options.length !== 2 || options.join('|') !== '对|错')
      )
        fail('判断选项格式错误');
      answer = q.answer;
      if (
        !Array.isArray(answer) ||
        !answer.length ||
        new Set(answer).size !== answer.length ||
        !answer.every(
          (n) => Number.isInteger(n) && n >= 0 && n < options.length,
        )
      )
        fail('答案不在选项内');
      if (q.type === 'multi' ? answer.length < 2 : answer.length !== 1)
        fail('正确项数量不符');
    }
    return {
      type: q.type,
      topic: q.topic.trim(),
      stem: q.stem.trim(),
      options,
      answer,
      explanation: q.explanation,
      reference: q.type === 'essay' ? q.reference : '',
      rubric: q.type === 'essay' ? q.rubric : [],
      quote: q.quote.trim(),
      source: {
        key: source.key,
        name: source.name,
        title: source.title,
        index: source.index,
        version: source.version,
      },
    };
  });
  for (const key of Object.keys(types))
    if ((actual[key] || 0) !== (counts[key] || 0))
      throw Error('生成题型分布与设置不符，请重试');
  return questions;
}
export function grade(q, value) {
  if (q.type === 'essay') {
    if (typeof value !== 'string' || !value.trim() || value.length > 20000)
      throw Error('请填写作答（最多 2 万字）');
    return null;
  }
  if (
    !Array.isArray(value) ||
    !value.length ||
    !value.every(
      (i) => Number.isInteger(i) && i >= 0 && i < q.options.length,
    ) ||
    new Set(value).size !== value.length ||
    (q.type !== 'multi' && value.length !== 1)
  )
    throw Error('请选择有效选项');
  return (
    q.answer.length === value.length && q.answer.every((i) => value.includes(i))
  );
}
export function roundScore(round, questions) {
  let earned = 0;
  let graded = 0;
  for (const id of round.ids) {
    const answer = round.answers[id];
    if (answer?.correct == null) continue;
    graded++;
    const checks = answer.checks;
    if (questions.get(id)?.type === 'essay' && checks?.length) {
      earned += checks.filter(Boolean).length / checks.length;
    } else if (answer.correct) {
      earned++;
    }
  }
  const total = round.ids.length;
  return {
    points: total ? Math.round(1000 * earned / total) / 10 : 0,
    graded,
    complete: total > 0 && graded === total,
  };
}

export function progress(questions, rounds) {
  const byId = new Map(questions.map((q) => [q.id, q]));
  const topics = new Map(),
    mistakes = new Map(),
    seen = new Set();
  const responses = rounds
    .flatMap((r) =>
      Object.entries(r.answers).map(([id, a]) => ({ id, mode: r.mode, ...a })),
    )
    .sort((a, b) => a.seq - b.seq);
  for (const q of questions)
    if (!topics.has(q.topic))
      topics.set(q.topic, {
        topic: q.topic,
        first: 0,
        right: 0,
        retry: 0,
        corrected: 0,
      });
  for (const { id, correct, mode, seq } of responses) {
    const q = byId.get(id);
    if (!q || correct === null) continue;
    const t = topics.get(q.topic);
    if (q.type !== 'essay') {
      if (!seen.has(id)) {
        t.first++;
        if (correct) t.right++;
      } else if (mode === 'retry') {
        t.retry++;
        if (correct) t.corrected++;
      }
      seen.add(id);
    }
    if (!correct || mistakes.has(id)) {
      const prev = mistakes.get(id);
      mistakes.set(id, {
        id,
        topic: q.topic,
        errors: (prev?.errors || 0) + Number(!correct),
        pending: !correct,
        seq,
      });
    }
  }
  return {
    topics: [...topics.values()].sort(
      (a, b) =>
        (a.first ? a.right / a.first : 2) - (b.first ? b.right / b.first : 2),
    ),
    mistakes: [...mistakes.values()].sort(
      (a, b) =>
        Number(b.pending) - Number(a.pending) ||
        b.errors - a.errors ||
        b.seq - a.seq,
    ),
  };
}

export function inventory(questions) {
  const counts = { single: 0, multi: 0, judge: 0, essay: 0 };
  for (const q of questions) counts[q.type]++;
  return counts;
}

export function selectFromBank(questions, papers, rounds, counts) {
  if (!validCounts(counts)) throw Error('每套抽取 1–60 题，题数须为非负整数');
  const draws = new Map();
  for (const paper of papers.filter((p) => p.fromBank)) {
    for (const id of paper.ids) draws.set(id, (draws.get(id) || 0) + 1);
  }
  const answered = new Set(rounds.flatMap((r) => Object.keys(r.answers)));
  const topics = new Map();
  const selected = [];
  for (const type of Object.keys(types)) {
    const pool = questions.filter((q) => q.type === type)
      .map((q) => ({ q, tie: Math.random() }));
    if (pool.length < counts[type]) throw Error(`${types[type]}需要 ${counts[type]} 题，题库现有 ${pool.length} 题`);
    for (let i = 0; i < counts[type]; i++) {
      pool.sort((a, b) => (draws.get(a.q.id) || 0) - (draws.get(b.q.id) || 0) ||
        Number(answered.has(a.q.id)) - Number(answered.has(b.q.id)) ||
        (topics.get(a.q.topic) || 0) - (topics.get(b.q.topic) || 0) || a.tie - b.tie);
      const { q } = pool.shift();
      topics.set(q.topic, (topics.get(q.topic) || 0) + 1);
      selected.push(q);
    }
  }
  return selected;
}
