# 面试介绍稿与问题清单

用当前仓库里的实现来答，不要把早期方案文档里「MVP 不做用户系统」当成现状。

---

## A. 项目介绍（建议 90 秒）

我做的是一个 **AI 英语闯关微信小程序**。用户选 CEFR 等级或点「四级词汇」这类入口，后端用 DeepSeek 生成结构化选择题；答完立刻给中文讲解和例句，通关后出复盘报告，还可以生成分享海报。

和通用「万物学习」模板相比，我改了三件事：英语专用 Prompt、内置四六级词库降低乱编单词、以及完整用户闭环——微信静默登录、闯关落库、错题本再练、连胜打卡。

技术上前端是 Taro + React，后端 FastAPI 异步。出题是慢操作，所以做成创建任务再轮询。数据库支持两套：演示用 SQLite 文件，正式用 PostgreSQL，业务表放在独立 schema，避免污染已有库。

---

## B. 30 秒版

AI 出英语题的小程序。选难度、答题讲解、报告海报。登录后有历史和错题本。词库约束 LLM，双库适配方便演示和上云。

---

## C. 可能被问到的问题

### 产品与取舍

**Q. 为什么 fork 而不是从零写？**  
先验证英语场景的 Prompt 和闭环，复用已有出题/报告骨架，把时间花在词库、登录时序、错题本这些差异点上。

**Q. 为什么不做口语？**  
跟读评分要语音评测服务、权限和标注数据，和当前「读写闯关」不是同一条验证路径。文档里标成 P3。

**Q. 爱心和关卡为什么在本地？**  
连胜已经上服务端，因为跨设备最痛。爱心是节流，丢了也不破坏学习记录。面试里可以说：下一步把爱心做成服务端配额，避免改系统时间刷。

---

### 前端 / 小程序

**Q. 为什么用 Taro 而不是原生？**  
React 生态、TypeScript、和 Web 开发心智一致；也方便 H5 预览。代价是要处理小程序包体积、`navigationStyle`、合法域名。

**Q. 冷启动进「我的」为什么会 401？怎么修的？**  
`wx.login` 还没回来时页面已经 `getProfile`。现在所有业务请求先 `waitForLogin()`，登录接口本身跳过等待，避免死锁。

**Q. 小程序请求 LLM 会超时吗？**  
会。所以主路径是 `POST /quiz/generate/async` + 轮询 `GET /quiz/task/{id}`。同步接口留给调试。

**Q. 发音怎么做的？**  
题目带 `word` 字段，优先朗读它；没有再从题干抽英文。音频走有道词典 `dict.youdao.com`。正式环境要配 downloadFile 合法域名。

**Q. 海报怎么生成？**  
报告页隐藏 2D Canvas，画正确率、金句、XP，再 `canvasToTempFilePath` 预览并尝试写入相册。

---

### 后端 / FastAPI

**Q. 为什么 FastAPI？**  
出题是 IO 密集（等 LLM）。async/await 适合。Pydantic 同时服务 API 入参和 LLM 出参校验。

**Q. 可选登录和强制登录怎么区分？**  
`get_optional_user`：没 token 当游客，出题仍可用。`get_current_user`：错题本、资料、知识库必须登录。知识库按 `user_id` 隔离文档。

**Q. JWT 存在哪？刷新吗？**  
存在小程序 Storage。过期时间较长（配置里约 30 天）。没有 refresh token。过期走静默重新 `wx.login`。

**Q. 异步任务存在哪？有什么坑？**  
状态在 `quiz_tasks` 表。真正的生成协程是 `asyncio.create_task`，绑在当前进程。多 worker、进程重启、任务会丢。改进：Celery / ARQ / Redis Queue，worker 拉任务。

**Q. 敏感词怎么做的？够用吗？**  
本地关键词黑名单，MVP 级别。生产应接微信内容安全接口或云服务，并记录拦截审计。

---

### LLM

**Q. 怎么保证模型输出能被程序用？**  
System/Human Prompt 要求只输出 JSON；字段写死；再用 Pydantic `QuizOutput` 校验。解析失败整单失败，而不是把半截文本塞给前端。

**Q. 如何减少编造单词？**  
内置 CET-4/6 JSON 词库，按用户输入或显式 `word_bank` 抽样塞进 Prompt，要求拼写和释义与词表一致。CEFR 约束难度。`word` 字段让下游发音不依赖模型在题干里的发挥。

**Q. 词库抽样为什么要 seed？**  
同一主题多次出题要可复现，便于测试；用输入做 hash 当随机种子，避免每次都是同一批词，也避免完全不可测。

**Q. RAG 和搜索怎么选？**  
用户上传了文档并传 `doc_id` → RAG。否则可走联网搜索。英语语法默认关搜索，减少噪声和费用。

**Q. 配图失败怎么办？**  
`try/except` 包住，返回题目 + 可选 `image_notice`。主链路不能被生图配额或 COS 拖死。

---

### 数据库

**Q. 为什么要 sqlite 和 postgres 两套？**  
演示和面试现场往往没有 RDS。SQLite 一个文件就能跑通登录后的落库。上云切 `DB_BACKEND=postgres`。Repository 仍写 `%s`，适配层负责方言。

**Q. 适配层做了什么？**  
统一 `pool.acquire()` / `cursor()`。Postgres：`%s`→`$n`，INSERT 补 `RETURNING id`。SQLite：`%s`→`?`，`CURDATE()`→`date('now')`，JSON 用 TEXT。

**Q. 为什么用独立 schema？**  
正式库名是已有业务库 `arkham`。`CREATE SCHEMA ai_english_learn` 后 `search_path` 指过去，避免和原表冲突。

**Q. 连阿里云 Postgres 遇到过什么？**  
`ssl=require` 被拒绝，改成关闭 SSL 才能连上（以当时实例为准）。本机 3306 没有 MySQL，所以才做 SQLite 演示模式。

**Q. 连胜如何避免一天打卡多次？**  
以服务端日期为准：`last_streak_date == today` 则 `already_checked_in=true` 且次数不变。前端本地 Storage 只是缓存。

**Q. SQLite 并发？**  
演示单进程够用。写操作 `commit`。正式高并发用 Postgres 连接池。

---

### 质量与工程

**Q. 怎么测 LLM？**  
Prompt 契约测试（占位符是否齐全）、词库/CEFR 单元测试、API 用 mock LLM。不在 CI 里打真实 DeepSeek。

**Q. 印象深的 Bug？**  
登录与拉资料的竞态；正确率前端误乘 100；自定义导航栏被胶囊挡住；报告页重复请求详情。这些都在 `需要修复的 Bug.md` 里，代码已修。

**Q. 如果流量变大你怎么改？**  
1. 出题队列独立 worker。2. LLM 超时、重试、降级模板题。3. 词库/报告缓存。4. 网关限流。5. 生图异步。6. Postgres 读写分离只在统计报表真有需要时再做。

---

## D. 白板时可画的图

```
小程序  --JWT-->  FastAPI
                    ├─ quiz_service ─ LLM / RAG / 词库
                    ├─ report_service ─ LLM + streak.checkin
                    └─ db adapter ─ sqlite 或 postgres
```

强调三点：可选登录、慢操作异步化、LLM 输出结构化。

---

## E. 诚实短板（问到就说）

1. 后台出题任务不是分布式队列。  
2. 敏感词是关键词表。  
3. 爱心未做服务端权威。  
4. 词库是公开词表转换，不是教育部官方扫描件。  
5. 口语能力还没有。
