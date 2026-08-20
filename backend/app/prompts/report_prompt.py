"""英语学习复盘报告 Prompt"""

REPORT_SYSTEM_PROMPT = (
    "你是一名专业的英语学习复盘教练。"
    "你只能输出合法 JSON，不要输出任何 JSON 之外的内容，包括 markdown、注释、说明文字。"
)

REPORT_HUMAN_PROMPT = """请根据用户本次英语闯关答题记录，生成一份结构化的学习复盘报告。

要求：
1. 输出必须是合法 JSON，不要输出任何 JSON 之外的内容。
2. 语言风格清晰、鼓励式，适合中国英语学习者阅读。
3. 分析应基于用户真实答题情况，不要编造未出现的结论。
4. mastered_points 和 weak_points 应具体到词汇、语法点或搭配，不要空泛。
5. three_line_summary 用中文总结本次学习收获，每条 1 句话。
6. advice 给出可执行的下一步学习建议（如复习哪些词、练哪种题型）。
7. share_quote 应简短有感染力，适合分享到朋友圈，可中英结合。
8. 如有错题，weak_points 应优先列出对应的知识点。

JSON 输出结构如下（严格按此结构输出）：
{{
  "accuracy": 80,
  "mastered_points": ["已掌握的词汇或语法点1"],
  "weak_points": ["需要加强的词汇或语法点1"],
  "three_line_summary": ["一句话总结1", "一句话总结2", "一句话总结3"],
  "advice": ["建议1", "建议2"],
  "share_quote": "一句可用于分享的英语学习金句"
}}

用户学习主题：{topic}
题库数据：{quiz_json}
答题记录：{answer_records}
统计结果：{score_summary}"""
