<h1 align="center">AI 英语闯关</h1>

<p align="center">
  <b>词汇本地秒出，语法交给 AI，复习用 FSRS。</b><br/>
  游戏化英语学习：微信小程序 / H5 双端，FastAPI 后端。
</p>

<p align="center">
  <a href="./LICENSE"><img src="https://img.shields.io/badge/License-MIT-green.svg" alt="MIT"></a>
  <a href="https://www.python.org/"><img src="https://img.shields.io/badge/Python-3.11-blue" alt="Python"></a>
  <a href="https://taro.zone/"><img src="https://img.shields.io/badge/Taro-4-orange" alt="Taro"></a>
  <a href="https://fastapi.tiangolo.com/"><img src="https://img.shields.io/badge/FastAPI-async-009688" alt="FastAPI"></a>
  <a href="https://www.deepseek.com/"><img src="https://img.shields.io/badge/LLM-DeepSeek-7B61FF" alt="DeepSeek"></a>
</p>

<p align="center">
  <a href="#-效果亮点">效果亮点</a> ·
  <a href="#项目简介">项目简介</a> ·
  <a href="#核心设计拒绝全走大模型">核心设计</a> ·
  <a href="#-系统架构">系统架构</a> ·
  <a href="#-快速开始">快速开始</a> ·
  <a href="#-功能一览">功能一览</a>
</p>

<p align="center">
  <a href="./README.en.md">English</a> · <a href="./README.md"><b>简体中文</b></a>
</p>

---

## ✨ 效果亮点

> **AI 英语闯关 = 本地词库秒出题 + FSRS 间隔复习 + 游戏化坚持。**
>
> - **本地词库优先**：四级 / 六级 / 听力不请求大模型，从 CET 词库抽题，体感接近 Quizlet。
> - **大模型补位**：口语、时态、介词、阅读仍走 DeepSeek，异步出题，避免小程序超时。
> - **复习可调度**：答对拉长间隔，答错明天再见；不是把错词丢进一个扁平列表。

| 场景 | 出题方式 | 等待体验 | 是否需要 DeepSeek |
| :--- | :--- | :---: | :---: |
| **四级 / 六级词汇** | 内置词库 MCQ | **毫秒级** | 否 |
| **听力选义** | 本地听音 + 选项 | **毫秒级** | 否 |
| **CEFR 定级** | 预热缓存的 8 题 | **进页即预取** | 否 |
| **到期复习** | 强制使用 FSRS 到期词 | **毫秒级** | 否 |
| **口语 / 语法 / 阅读** | DeepSeek 异步任务 | 轮询进度文案 | **是** |
| **复盘报告** | 词汇走本地，语法走 AI | 分数先出，点评后补 | 语法题需要 |

> 设计原则：能本地完成的，绝不让用户盯着「正在生成」。大模型只处理真正需要生成的题型。

---

## 项目简介

**学英语不该每次都从零解释「我卡在哪」——系统应该记住该记的词，把注意力留给下一次开口。**

这是一个面向中国学习者的闯关式英语 App。你可以点四级、六级、听力，也可以自定义主题；H5 用演示登录即可体验，微信小程序走正式登录。

词汇关对标 Quizlet / Anki：释义选择、听音选义、错词进入 FSRS。语法和阅读交给 DeepSeek，通关后先看正确率，再看教练点评。爱心、连胜、冰冻卡、连对 XP 用来把「再来一局」做成习惯，而不是惩罚。

> **让词库处理重复劳动，让大模型处理表达和讲解，让人把时间花在真正不会的那几道题上。**

---

## 核心设计：拒绝「全走大模型」

出题、复习、等待体验围绕同一件事：**分层**。高频词汇走确定性题库，长尾表达才调用 LLM。

### 1. 出题分层：本地 MCQ 与异步 LLM

传统「主题进框 → 等 AI」会把四级刷词也变成 10 秒白屏。我们把路径拆开：

- **底层证据**：CET-4 / CET-6 JSON、题目上的 `word` 字段、FSRS 复习记录。
- **中层调度**：快捷主题、到期词、定级预热、避开最近做过的词。
- **高层生成**：仅口语 / 语法 / 阅读走 DeepSeek，输出必须是可校验的 JSON。

```mermaid
graph LR
    Topic["用户选题 / 输入主题"] --> Gate{"四级 六级 听力<br/>或到期复习?"}
    Gate -->|"是"| Local["本地词库 MCQ<br/>毫秒级"]
    Gate -->|"否"| Async["异步任务"]
    Async --> LLM["DeepSeek 生成 JSON"]
    Local --> Quiz["闯关页"]
    LLM --> Quiz
    Quiz --> Report{"词汇题?"}
    Report -->|"是"| Fast["本地报告 + FSRS"]
    Report -->|"否"| Coach["AI 教练点评"]

    style Topic fill:#f8fafc,stroke:#cbd5e1
    style Gate fill:#eff6ff,stroke:#3b82f6,stroke-width:2px
    style Local fill:#ecfdf5,stroke:#10b981,stroke-width:2px
    style Async fill:#fff7ed,stroke:#f97316
    style LLM fill:#fff7ed,stroke:#f97316
    style Quiz fill:#eef7eb,stroke:#3f8f50,stroke-width:2px
    style Fast fill:#ecfdf5,stroke:#10b981
    style Coach fill:#fffbeb,stroke:#f59e0b
```

**每一道词汇题都可以回到单词本身**：发音、错题本、FSRS 都绑定 `word`，而不是从题干里猜。

### 2. 复习与游戏化：间隔，而不是堆错题

- **FSRS-4.5**：答对拉长间隔，答错缩短；首页「今日待复习」。
- **爱心 / 练习**：日常闯关扣爱心；练习模式不扣，适合把错词再过一遍。
- **连胜冰冻**：漏打一天可用冰冻卡保住 streak；完成每日 5 关可获得。
- **连对 XP**：3 连对、5 连对额外经验，报告页分数先展示、点评后补。

---

## 🏗️ 系统架构

```mermaid
flowchart TB
  subgraph clients ["客户端"]
    MP["微信小程序<br/>Taro 4 + React"]
    H5["H5<br/>localhost:10086"]
  end

  subgraph api ["FastAPI /api/v1"]
    QuizSvc["出题"]
    LocalSvc["本地词库"]
    PlaceSvc["CEFR 定级"]
    ReportSvc["复盘"]
    SrsSvc["FSRS"]
    UserSvc["用户 / 爱心 / VIP"]
    KbSvc["知识库 RAG"]
  end

  subgraph data ["存储"]
    SQLite[("SQLite 演示库")]
    PG[("PostgreSQL")]
    Chroma[("Chroma")]
    Banks["cet4.json / cet6.json"]
  end

  MP --> api
  H5 --> api
  QuizSvc --> LocalSvc
  LocalSvc --> Banks
  PlaceSvc --> LocalSvc
  ReportSvc --> SrsSvc
  UserSvc --> SQLite
  UserSvc --> PG
  KbSvc --> Chroma

  style MP fill:#e8f7eb,stroke:#3f8f50
  style H5 fill:#e8f7eb,stroke:#3f8f50
  style LocalSvc fill:#ecfdf5,stroke:#10b981,stroke-width:2px
  style Banks fill:#eff6ff,stroke:#3b82f6
```

更细的模块、接口与取舍见 [docs/ARCHITECTURE.md](./docs/ARCHITECTURE.md)。

**技术栈**：Taro 4 · React 18 · FastAPI · LangChain · DeepSeek · SQLite / PostgreSQL · FSRS-4.5

---

## 🚀 快速开始

### 1. 后端

```bash
cd backend
python -m venv venv
# Windows: .\venv\Scripts\activate
# macOS / Linux: source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

编辑 `backend/.env`：

```env
DEEPSEEK_API_KEY=sk-your-key
DB_BACKEND=sqlite
SQLITE_PATH=data/demo.db
JWT_SECRET=change-me-in-production
```

> 💡 只跑四级 / 听力 / 定级时，可以暂不填 DeepSeek Key。口语、语法、阅读需要 Key。

```bash
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

接口文档：<http://127.0.0.1:8000/docs>

### 2. 前端 H5

```bash
cd frontend
npm install
npm run dev:h5
```

打开 **http://localhost:10086/**（请用 localhost，不要用 VPN 网卡 IP）。开发环境请求 `http://localhost:8000/api/v1`。

H5 使用 `POST /user/demo-login`，无需微信。浏览器禁止自动播放，听力题请点「听发音」。首次 Taro 编译可能要几分钟。

### 3. 微信小程序

```bash
cd frontend
npm run dev:weapp
```

用微信开发者工具导入 `frontend/dist`，并在环境变量中配置 `WECHAT_APP_ID` / `WECHAT_APP_SECRET`。

### 测试

```bash
cd backend
python -m pytest -q
```

---

## 🎮 功能一览

| 模块 | 说明 |
| :--- | :--- |
| **闯关出题** | 四级 / 六级 / 听力本地秒出；口语、时态、介词、阅读走大模型 |
| **CEFR 定级** | 8 道由易到难的词汇题（含听音），推荐 A1–C1 |
| **间隔复习** | FSRS-4.5；首页「今日待复习」 |
| **听音选义** | 先听再选，支持再听 |
| **爱心与练习** | 每日爱心；练习模式不扣爱心 |
| **连胜与冻结** | 漏一天可用冰冻卡 |
| **复盘报告** | 正确率先出；词汇本地点评，语法走 AI |
| **错题本** | 错词归档，可再练 |
| **知识库** | 上传 PDF / Word / Markdown，RAG 出题 |
| **口语跟读** | 听示范、跟读、打分 |
| **PK / 排行** | 邀请对战、XP 榜 |
| **VIP** | 演示支付可跑通；配齐商户号可接微信支付 |

---

## 📡 主要 API

前缀均为 `/api/v1`。

| 方法 | 路径 | 说明 |
| :--- | :--- | :--- |
| `POST` | `/user/demo-login` | H5 演示登录 |
| `POST` | `/user/login` | 微信 `code` 登录 |
| `GET` | `/user/placement` | 定级题（预热缓存） |
| `POST` | `/user/placement/submit` | 提交定级 |
| `POST` | `/quiz/generate/async` | 异步出题 |
| `GET` | `/quiz/task/{id}` | 出题任务状态 |
| `POST` | `/report/generate` | 复盘 |
| `GET` | `/user/reviews/due` | 到期复习 |
| `POST` | `/knowledge/documents` | 上传知识库 |
| `POST` | `/pk/rooms` | 创建对战房 |

---

## 📦 目录结构

```text
ai-english-learn/
├── backend/                   FastAPI + LangChain
│   ├── app/api/v1/routes/     quiz / user / report / knowledge / speak / pk
│   ├── app/services/          出题、FSRS、定级、支付、RAG
│   ├── app/data/word_banks/   CET-4 / CET-6
│   ├── Dockerfile             微信云托管
│   └── .env.example
├── frontend/                  Taro 4 小程序 + H5
├── docs/ARCHITECTURE.md       架构详解
├── README.md
└── README.en.md
```

---

## 🔒 安全与部署

- **不要提交** `backend/.env`、密钥和数据库文件。已忽略 `.env`、`venv/`、`node_modules/`、`backend/data/`。
- 生产请更换 `JWT_SECRET`。
- 后端镜像见 `backend/Dockerfile`，健康检查 `/api/v1/health`。
- 正式库：`DB_BACKEND=postgres`，schema `ai_english_learn`。

---

## 文档

| 文档 | 内容 |
| :--- | :--- |
| [docs/ARCHITECTURE.md](./docs/ARCHITECTURE.md) | 模块划分、接口、关键设计 |
| [docs/README.md](./docs/README.md) | 其余设计 / 面试文档索引 |
| [backend/.env.example](./backend/.env.example) | 环境变量模板 |

---

## Roadmap

- [x] 本地 CET 词库出题与听力选义
- [x] FSRS 复习、定级测试、连胜冰冻
- [x] H5 演示登录与报告等待体验
- [x] 知识库 RAG、口语、PK、排行榜
- [ ] 正式微信支付（需商户证书）
- [ ] 异步出题跨进程队列
- [ ] 语法题本地题库（减少 LLM 依赖）

---

<p align="center">
  如果这个项目对你有帮助，欢迎点亮 ⭐<br/>
  建议与 Bug 请走
  <a href="https://github.com/jiasongqi/ai-english-learn/issues">GitHub Issues</a>
</p>

<p align="center">
  <a href="./LICENSE">MIT</a> © AI 英语闯关
</p>
