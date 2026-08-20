# AI 英语闯关

[English](./README.en.md)

游戏化英语学习应用：微信小程序 / H5 双端，FastAPI 后端。词汇关卡走本地词库（对标 Quizlet / Anki），语法、口语、阅读由 DeepSeek 出题；复习使用 FSRS 间隔算法。

仓库：<https://github.com/jiasongqi/ai-english-learn>

## 功能说明

| 模块 | 说明 |
| --- | --- |
| 闯关出题 | 四级 / 六级 / 听力本地秒出；口语、时态、介词、阅读走大模型异步出题 |
| CEFR 定级 | 8 道由易到难的词汇题（含听音选义），推荐 A1–C1，写入档案 |
| 间隔复习 | FSRS-4.5 调度到期单词；首页「今日待复习」 |
| 听音选义 | 先听单词再选中文释义，支持再听 |
| 爱心与练习 | 每日爱心；练习模式不扣爱心 |
| 连胜与冻结 | 连续打卡；漏一天可用冰冻卡保连胜（完成每日 5 关获得） |
| 经验与连对 | 答对加 XP；连对 3 / 5 额外奖励 |
| 复盘报告 | 正确率、薄弱点、建议；词汇关本地秒出，语法关走 AI 点评 |
| 错题本 | 错词归档，可再练 |
| 知识库 | 上传 PDF / Word / Markdown，RAG 按文档出题 |
| 口语跟读 | 听示范、跟读识别、打分 |
| PK 与排行 | 邀请对战、XP 排行榜 |
| VIP | 本地演示支付可跑通；配置商户号后可接微信支付 |
| 配图（可选） | 千问文生图 + 腾讯云 COS |

## 系统架构

```mermaid
flowchart TB
  subgraph clients [客户端]
    MP[微信小程序<br/>Taro 4 + React]
    H5[H5 浏览器<br/>localhost:10086]
  end

  subgraph api [后端 FastAPI :8000]
    GW["/api/v1"]
    Quiz[出题服务]
    Local[本地词库 CET-4/6]
    LLM[DeepSeek / LangChain]
    SRS[FSRS 复习]
    Place[CEFR 定级]
    Report[复盘报告]
    User[用户 / 爱心 / 连胜 / VIP]
    KB[知识库 RAG]
  end

  subgraph data [数据]
    SQLite[(SQLite 演示库)]
    PG[(PostgreSQL 正式库)]
    Chroma[(Chroma 向量库)]
    Banks[内置词库 JSON]
  end

  subgraph vendors [可选外部服务]
    DS[DeepSeek]
    Dash[阿里云百炼 Embedding / 生图]
    COS[腾讯云 COS]
    Tavily[Tavily 搜索]
    WX[微信登录 / 支付]
  end

  MP --> GW
  H5 --> GW
  GW --> Quiz
  GW --> Report
  GW --> User
  GW --> Place
  GW --> KB
  Quiz --> Local
  Quiz --> LLM
  Quiz --> Banks
  Local --> Banks
  Place --> Local
  Report --> LLM
  Report --> SRS
  LLM --> DS
  KB --> Dash
  KB --> Chroma
  User --> SQLite
  User --> PG
  Quiz --> SQLite
  Quiz --> PG
  User --> WX
```

### 出题分流

```mermaid
flowchart LR
  A[用户选题 / 输入主题] --> B{四级 六级 听力<br/>或到期复习?}
  B -->|是| C[本地 MCQ<br/>毫秒级]
  B -->|否| D[异步任务]
  D --> E[DeepSeek 生成]
  C --> F[闯关页]
  E --> F
  F --> G[交卷]
  G --> H{词汇题?}
  H -->|是| I[本地报告 + FSRS]
  H -->|否| J[AI 教练点评]
```

更细的模块说明见 [docs/ARCHITECTURE.md](./docs/ARCHITECTURE.md)。

## 目录结构

```text
ai-english-learn/
├── backend/                 FastAPI + LangChain
│   ├── app/
│   │   ├── api/v1/routes/   REST：quiz / user / report / knowledge / speak / pk / social
│   │   ├── services/        出题、FSRS、定级、支付、RAG
│   │   ├── llm/             DeepSeek Chain
│   │   ├── data/word_banks/ CET-4 / CET-6 JSON
│   │   └── core/            配置、鉴权、SQLite / PostgreSQL
│   ├── tests/
│   ├── Dockerfile           微信云托管
│   └── .env.example
├── frontend/                Taro 4 小程序 + H5
│   └── src/pages/           闯关、测验、报告、定级、错题、口语、PK、VIP
├── README.md
└── README.en.md
```

## 技术栈

- 前端：Taro 4、React 18、TypeScript、Sass
- 后端：Python 3.11、FastAPI、Uvicorn、Pydantic v2
- LLM：LangChain + DeepSeek（`deepseek-chat`）
- 数据：SQLite（本地演示）或 PostgreSQL
- 复习：FSRS-4.5（SM-2 仅保留对照测试）

## 快速开始

### 1. 后端

```bash
cd backend
python -m venv venv
# Windows: .\venv\Scripts\activate
# macOS / Linux: source venv/bin/activate
pip install -r requirements.txt
copy .env.example .env   # 或 cp .env.example .env
```

编辑 `backend/.env`：

```env
DEEPSEEK_API_KEY=sk-your-key
DB_BACKEND=sqlite
SQLITE_PATH=data/demo.db
JWT_SECRET=change-me-in-production
```

只跑四级 / 听力 / 定级时，可以暂不填 DeepSeek Key。口语、语法、阅读需要 Key。

```bash
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

接口文档：<http://127.0.0.1:8000/docs>

### 2. 前端

```bash
cd frontend
npm install
npm run dev:h5
```

H5：<http://localhost:10086/>  
开发环境请求 `http://localhost:8000/api/v1`（见 `frontend/config/dev.ts`）。

微信开发者工具：

```bash
npm run dev:weapp
```

导入 `frontend/dist`，并填写 `WECHAT_APP_ID` / `WECHAT_APP_SECRET`。

### 3. 本地联调要点

- H5 使用 `POST /user/demo-login`，无需微信。
- 本机请打开 **http://localhost:10086/**，不要用 VPN 网卡 IP。
- 浏览器不能进页就自动发音，听力题请点「听发音」。
- 首次 Taro 编译可能要几分钟；编译完成后再强刷。

## 主要 API

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| POST | `/api/v1/user/demo-login` | H5 演示登录 |
| POST | `/api/v1/user/login` | 微信 `code` 登录 |
| GET | `/api/v1/user/placement` | 定级题（预热缓存） |
| POST | `/api/v1/user/placement/submit` | 提交定级结果 |
| POST | `/api/v1/quiz/generate/async` | 异步出题 |
| GET | `/api/v1/quiz/task/{id}` | 出题任务状态 |
| POST | `/api/v1/report/generate` | 复盘（词汇走本地） |
| GET | `/api/v1/user/reviews/due` | 到期复习 |
| POST | `/api/v1/knowledge/documents` | 上传知识库 |
| POST | `/api/v1/pk/rooms` | 创建对战房 |

## 测试

```bash
cd backend
.\venv\Scripts\python.exe -m pytest -q
```

## 部署

- 后端：`backend/Dockerfile` 面向微信云托管，健康检查 `/api/v1/health`。
- 正式库：`DB_BACKEND=postgres`，业务表在独立 schema `ai_english_learn`。
- 前端生产 API：`frontend/config/prod.ts`。

## 安全

- **不要提交** `backend/.env`、密钥、数据库文件。仓库已忽略 `.env`、`venv/`、`node_modules/`、`backend/data/`。
- DeepSeek / 微信 / COS / 支付密钥只放在环境变量。
- 生产环境请更换 `JWT_SECRET`。

## 许可

MIT License。使用前请自行遵守 DeepSeek、微信、阿里云、腾讯云等第三方服务条款。
