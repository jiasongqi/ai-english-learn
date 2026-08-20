# 系统架构（以当前代码为准）

仓库：<https://github.com/jiasongqi/ai-english-learn>  
产品说明见根目录 [README.md](../README.md) / [README.en.md](../README.en.md)。

## 1. 一句话

微信小程序 / H5 输入主题或点快捷关卡；词汇题走内置 CET 词库，语法/口语/阅读走 DeepSeek；通关后出报告并用 FSRS 安排复习。

## 2. 架构图

```mermaid
flowchart TB
  subgraph clients [客户端 Taro 4 + React]
    MP[微信小程序]
    H5[H5]
  end

  subgraph api [FastAPI /api/v1]
    Quiz[quiz_service]
    Local[local_quiz_service]
    Place[placement_service]
    Report[report_service]
    SRS[srs_service FSRS-4.5]
    User[user / streak / hearts / VIP]
    KB[knowledge RAG]
    Speak[speak_service]
    PK[pk_service]
  end

  subgraph store [存储]
    SQLite[(SQLite demo.db)]
    PG[(PostgreSQL)]
    Chroma[(Chroma)]
    JSON[cet4.json / cet6.json]
  end

  MP --> api
  H5 --> api
  Quiz --> Local
  Quiz --> JSON
  Place --> Local
  Local --> JSON
  Report --> SRS
  User --> SQLite
  User --> PG
  Quiz --> SQLite
  Quiz --> PG
  KB --> Chroma
```

## 3. 出题分流

```mermaid
flowchart LR
  A[主题] --> B{四级/六级/听力/到期复习?}
  B -->|是| C[本地 MCQ]
  B -->|否| D[异步 DeepSeek]
  C --> E[答题]
  D --> E
  E --> F[报告 + FSRS]
```

- 本地出题：不依赖大模型，每局随机抽词并避开最近做过的词。
- LLM 出题：`POST /quiz/generate/async` + 轮询任务；进程内 `asyncio.create_task`，多 worker / 重启会丢进行中任务。
- 定级：启动时预热 8 题缓存；前端进定级页即预取。

## 4. 技术栈

| 层 | 选型 |
| --- | --- |
| 客户端 | Taro 4 + React 18 + TypeScript |
| 后端 | FastAPI + Uvicorn + Pydantic v2 |
| LLM | DeepSeek + LangChain |
| 复习 | FSRS-4.5（SM-2 仅测试对照） |
| 演示库 | SQLite `backend/data/demo.db` |
| 正式库 | PostgreSQL，schema `ai_english_learn` |
| 向量库 | Chroma（知识库 RAG） |
| 鉴权 | JWT；H5 `demo-login`；小程序微信 `code` |

Repository 不感知具体数据库。`core/db.py` 把 `%s` 转成 Postgres `$1` 或 SQLite `?`。

## 5. 主要接口

前缀：`/api/v1`

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/health` | 健康检查 |
| POST | `/user/demo-login` | H5 演示登录 |
| POST | `/user/login` | 微信登录 |
| GET | `/user/placement` | 定级题 |
| POST | `/user/placement/submit` | 提交定级 |
| POST | `/quiz/generate/async` | 异步出题 |
| GET | `/quiz/task/{id}` | 任务状态 |
| POST | `/report/generate` | 复盘；词汇走本地 |
| GET | `/user/reviews/due` | 到期复习 |
| CRUD | `/knowledge/documents` | 知识库 |
| POST | `/speak/score` | 口语评分 |
| POST | `/pk/rooms` | 对战房 |
| GET | `/social/leaderboard` | 排行榜 |
| POST | `/user/pay/vip/order` | VIP 下单 |
| POST | `/user/pay/vip/demo-confirm` | 演示确认支付 |

## 6. 关键设计

### 登录

H5 有 token 时先 `resolveLogin()` 再刷资料，避免 `/user/profile` 与 `waitForLogin()` 死锁。业务请求在无 token 时才等待登录。

### 降幻觉 / 提速

1. 词汇关不走 LLM。
2. 语法关 Prompt 只出 JSON，Pydantic 校验。
3. 每题带 `word`，TTS 和错题用该字段。
4. 浏览器禁止自动播放，需用户点击后再朗读。

### 游戏化

爱心、每日 5 关、连胜、冰冻卡、连对 XP、练习模式。VIP 未配商户号时走演示支付。

### 双数据库

`DB_BACKEND=sqlite`（默认）或 `postgres`。`.env`、`venv/`、`backend/data/` 不进 Git。

## 7. 页面

| 页面 | 能力 |
| --- | --- |
| 闯关 | CEFR、快捷主题、待复习、爱心/连胜 |
| 定级 | 8 题推荐等级 |
| 答题 | 选项、讲解、听音、口语入口 |
| 报告 | 分数先出，AI 点评后台补齐 |
| 我的 | 资料、历史、VIP |
| 错题本 | 再练、发音 |
| 知识库 | 上传文档出题 |
| 口语 / PK / 排行 | 跟读、对战、XP 榜 |

## 8. 仍可加强

- 正式微信支付需配置商户证书。
- 异步出题任务未做跨进程队列（Redis / Celery）。
- 语法题仍依赖 DeepSeek，无本地题库。
