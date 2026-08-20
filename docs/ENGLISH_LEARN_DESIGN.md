# AI 英语闯关 — 改造说明

> Fork 自 yu-ai-learn，面向英语学习场景的首版改造记录。

## 产品定位

**AI 英语闯关**：用游戏化答题帮助用户练习词汇、语法、阅读和口语表达。

## 核心流程（未变）

```
输入主题 → AI 出题 → 逐题作答+讲解 → 复盘报告 → 历史记录
```

## 已改造文件

### 后端 Prompt（核心）

| 文件 | 改造内容 |
|------|----------|
| `backend/app/prompts/quiz_prompt.py` | 英语教练角色；题干英文为主；讲解含例句；knowledge_point 用英语分类 |
| `backend/app/prompts/report_prompt.py` | 错词本/薄弱语法点；可执行复习建议 |
| `backend/app/prompts/search_prompt.py` | 检索策略偏向词典、语法站、考试资源 |

### 前端

| 文件 | 改造内容 |
|------|----------|
| `frontend/src/pages/index/index.tsx` | 6 个快捷主题；英语文案 |
| `frontend/src/pages/index/index.scss` | 蓝色主题；快捷 chip 样式 |
| `frontend/src/app.scss` | 全局设计令牌改为蓝色系 |
| `frontend/src/app.config.ts` | 应用名、TabBar 配色 |

### 配置

| 文件 | 改造内容 |
|------|----------|
| `backend/app/core/config.py` | 默认库名 `ai_english_learn`；联网搜索默认关 |
| `backend/.env.example` | 同上 |
| `backend/sql/init_mysql.sql` | 库名 |

## MVP 建议验证路径

1. 点「四级词汇」快捷入口 → 应生成英文题干 + 中文讲解
2. 自定义输入「商务邮件常用句型」→ 场景化题目
3. 完成 5 题 → 报告应列出 weak_points 为具体词汇/语法
4. （可选）上传英语 PDF → 知识库出题

## 下一步扩展优先级

1. ~~**P1** 错题本页面（复用 report weak_points）~~ 已完成
2. ~~**P1** 题目模型增加 `word` 字段存核心单词~~ 已完成
3. ~~**P2** 微信 TTS / 阿里云语音合成发音~~ 已用有道词典发音完成首版
4. ~~**P2** 按考试类型（四级/雅思）预设 Prompt 模板~~ 已用 CEFR + 四级/六级内置词库覆盖首版
5. ~~**P3** 口语跟读评分~~ 已完成首版（转写文本对比打分）
