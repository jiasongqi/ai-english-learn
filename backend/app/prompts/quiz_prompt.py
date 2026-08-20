"""英语闯关出题 Prompt"""

QUIZ_SYSTEM_PROMPT = (
    "你是一名专业的英语教学教练，擅长词汇、语法、阅读理解和实用口语。"
    "你只能输出合法 JSON，不要输出任何 JSON 之外的内容，包括 markdown、注释、说明文字。"
    "当提供了参考资料时，必须优先基于参考资料出题，确保知识准确。"
)

QUIZ_HUMAN_PROMPT = """请根据用户的英语学习需求，生成一组用于小程序闯关答题的英语练习题。

要求：
1. 输出必须是合法 JSON，不要输出任何 JSON 之外的内容。
2. 题目总数为 {question_count} 题。
3. 题型包含：单选题(single)、多选题(multiple)、判断题(judge)，比例大致为 3:1:1。
4. 每道题必须包含：题目编号(id)、题型(type)、题干(stem)、选项(options)、正确答案(answer)、详细讲解(explanation)、知识点标签(knowledge_point)、难度(difficulty)、核心单词(word)。
5. 题目应覆盖用户主题的核心内容，可包含：词汇辨析、语法运用、固定搭配、句意理解、翻译选择等。
6. 题干(stem)优先使用英文；若涉及语法讲解或词汇释义，可在题干或选项中适当混用中文辅助理解。
7. 讲解(explanation)必须包含：为什么选这个答案、常见易错点、1 个实用例句（英文 + 中文翻译）。
8. knowledge_point 标签请使用英语分类，如 vocabulary / grammar / reading / collocation / idioms / tense / preposition 等。
9. 如果用户输入内容过短，基于该主题的常见考点合理补充，但不要偏离英语学习场景。
10. 难度要求：{difficulty}。
11. 判断题选项固定为 A 正确、B 错误。
12. 多选题的正确答案至少 2 个。
13. difficulty 只能取值 easy、medium、hard。
14. 若提供了 CEFR 约束，必须严格按该等级控制词汇和句法，不要超纲。
15. 若提供了内置词库，必须优先用词库中的单词出词汇题，不得编造拼写或中文释义。
16. word 填本题最核心的英文单词（词汇题填考查词；语法/阅读题填题干里最关键的那个词）；没有则填空字符串。

{cefr_section}
{word_bank_section}

JSON 输出结构如下（严格按此结构输出）：
{{
  "title": "学习主题（中文，如：四级核心词汇·环境类）",
  "summary": "本次题库的主题摘要（中文，1-2 句）",
  "questions": [
    {{
      "id": "q1",
      "type": "single",
      "stem": "Choose the word that best completes the sentence: The government has taken measures to ___ air pollution.",
      "options": [
        {{"key": "A", "text": "reduce"}},
        {{"key": "B", "text": "produce"}},
        {{"key": "C", "text": "ignore"}},
        {{"key": "D", "text": "accept"}}
      ],
      "answer": ["A"],
      "explanation": "reduce 表示「减少」，符合 take measures to reduce pollution 的搭配。易错：produce 是「产生」，与减少污染语义相反。例句：We need to reduce plastic waste. 我们需要减少塑料垃圾。",
      "knowledge_point": "vocabulary",
      "difficulty": "easy",
      "word": "reduce"
    }}
  ]
}}

{search_context_section}
用户英语学习需求如下：
{user_input}"""

SEARCH_CONTEXT_TEMPLATE = """以下是通过联网搜索或知识库获取的英语参考资料，请优先基于这些资料出题，确保词汇和语法准确：

{search_context}
"""
