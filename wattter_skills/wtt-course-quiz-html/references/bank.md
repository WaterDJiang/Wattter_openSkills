# 题库字段

`prepare.py` 输出段落数组，每段含 `key/name/title/index/text`，分别为段落标识、文件名、章节名、段号和正文。题库 JSON 采用以下结构。此例假设 d1-p1 中确实有引用的这句话。

```json
{
  "title": "器材交接",
  "counts": {"single": 1, "multi": 0, "judge": 0, "essay": 0},
  "defaultCount": 1,
  "questions": [{
    "type": "single",
    "topic": "交接顺序",
    "source": "d1-p1",
    "quote": "交接双方清点配件后签收。",
    "stem": "接收人拿到器材，签收前要先做什么？",
    "options": ["与移交人清点配件", "填写使用反馈", "提交下次借用申请"],
    "answer": [0],
    "explanation": "清点是签收的前置步骤，须由交接双方一起完成。"
  }]
}
```

- `counts` 填目标题数；整库可以超过 60 题。`defaultCount` 可省略，指定时为 1 到 min(60, 题库总量) 的整数。学员仍可自行调整。
- 单选 `single` 只允许一个正确下标。多选 `multi` 至少两个不同正确下标。判断 `judge` 固定用 `["对","错"]`。三者的 `answer` 都是从 0 开始的数组。
- 议论或简答用 `essay`。将 `options/answer` 换为 `"reference":"参考作答"` 和 `"rubric":["评分要点一","评分要点二"]`。学员先作答，再对照参考答案逐项自评。
- `quote` 取一个来源段落内可连续定位的文字。`source` 必须是该段 key。构建器仅嵌入题目使用的引文和出处。
