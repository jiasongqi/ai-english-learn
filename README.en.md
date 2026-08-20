<h1 align="center">AI English Quest</h1>

<p align="center">
  <b>Instant local vocab. LLM for grammar. FSRS for review.</b><br/>
  A gamified English app for WeChat mini program and H5, with a FastAPI backend.
</p>

<p align="center">
  <a href="./LICENSE"><img src="https://img.shields.io/badge/License-MIT-green.svg" alt="MIT"></a>
  <a href="https://www.python.org/"><img src="https://img.shields.io/badge/Python-3.11-blue" alt="Python"></a>
  <a href="https://taro.zone/"><img src="https://img.shields.io/badge/Taro-4-orange" alt="Taro"></a>
  <a href="https://fastapi.tiangolo.com/"><img src="https://img.shields.io/badge/FastAPI-async-009688" alt="FastAPI"></a>
  <a href="https://www.deepseek.com/"><img src="https://img.shields.io/badge/LLM-DeepSeek-7B61FF" alt="DeepSeek"></a>
</p>

<p align="center">
  <a href="#-highlights">Highlights</a> ·
  <a href="#why-this-project">Why</a> ·
  <a href="#design-local-first-llm-when-needed">Design</a> ·
  <a href="#-architecture">Architecture</a> ·
  <a href="#-quick-start">Quick start</a> ·
  <a href="#-features">Features</a>
</p>

<p align="center">
  <a href="./README.en.md"><b>English</b></a> · <a href="./README.md">简体中文</a>
</p>

---

## ✨ Highlights

> **AI English Quest = local word banks + FSRS reviews + game loops.**
>
> - **Local first**: CET-4 / CET-6 / listening never call the LLM. Items are sampled from bundled JSON, Quizlet-style.
> - **LLM only when needed**: speaking, tense, prepositions, and reading go through DeepSeek as async tasks.
> - **Reviews that schedule**: correct answers stretch the interval; misses come back tomorrow — not a flat dump of wrong cards.

| Scenario | Engine | Wait | DeepSeek |
| :--- | :--- | :---: | :---: |
| **CET-4 / CET-6 vocab** | Built-in MCQ | **milliseconds** | No |
| **Listen and choose** | Local audio + options | **milliseconds** | No |
| **CEFR placement** | Warmed 8-item set | **prefetched** | No |
| **Due reviews** | Forced FSRS words | **milliseconds** | No |
| **Speaking / grammar / reading** | Async DeepSeek | Progress copy | **Yes** |
| **Session report** | Local for vocab, LLM for grammar | Score first, coaching later | Grammar only |

> Rule: if a local bank can do it, the user should not stare at “generating…”.

---

## Why this project

**English practice should not restart from zero every session.** The system should remember which words matter, and leave attention for the next sentence you actually say.

This is a quest-style English app for Chinese learners. Tap CET-4, CET-6, or listening, or type a custom topic. H5 uses demo login; the mini program uses WeChat login.

Vocab rounds follow Quizlet / Anki: meaning choice, listen-and-choose, FSRS for misses. Grammar and reading use DeepSeek. After a round you see accuracy first, then coaching. Hearts, streaks, freezes, and combo XP turn “one more round” into a habit.

> **Word banks handle repetition. The model handles expression. You spend time on the items you still miss.**

---

## Design: local first, LLM when needed

Generation, review, and waiting UX share one idea: **layers**. High-frequency vocab is deterministic. Long-tail language calls the model.

### 1. Generation layers

“Type a topic → wait for AI” is the wrong default for CET grinding. Paths are split:

- **Evidence**: CET JSON, the `word` field on each item, FSRS rows.
- **Routing**: shortcuts, due words, placement warmup, skip recently seen words.
- **Generation**: speaking / grammar / reading only; JSON must validate.

```mermaid
graph LR
    Topic["Pick a topic"] --> Gate{"CET-4/6, listening,<br/>or due review?"}
    Gate -->|"yes"| Local["Local MCQ<br/>milliseconds"]
    Gate -->|"no"| Async["Async task"]
    Async --> LLM["DeepSeek JSON"]
    Local --> Quiz["Quiz page"]
    LLM --> Quiz
    Quiz --> Report{"Vocab?"}
    Report -->|"yes"| Fast["Local report + FSRS"]
    Report -->|"no"| Coach["AI coaching"]

    style Topic fill:#f8fafc,stroke:#cbd5e1
    style Gate fill:#eff6ff,stroke:#3b82f6,stroke-width:2px
    style Local fill:#ecfdf5,stroke:#10b981,stroke-width:2px
    style Async fill:#fff7ed,stroke:#f97316
    style LLM fill:#fff7ed,stroke:#f97316
    style Quiz fill:#eef7eb,stroke:#3f8f50,stroke-width:2px
    style Fast fill:#ecfdf5,stroke:#10b981
    style Coach fill:#fffbeb,stroke:#f59e0b
```

**Every vocab item traces back to a word.** TTS, the wrong book, and FSRS all bind to `word`.

### 2. Review and game loops

- **FSRS-4.5**: stretch or shrink intervals; home “review today”.
- **Hearts / practice**: quests spend hearts; practice does not.
- **Streak freeze**: miss one day and spend a freeze; earn one after 5 daily levels.
- **Combo XP**: bonuses at 3-in-a-row and 5-in-a-row; the report shows XP immediately.

---

## 🏗️ Architecture

```mermaid
flowchart TB
  subgraph clients ["Clients"]
    MP["WeChat mini program<br/>Taro 4 + React"]
    H5["H5<br/>localhost:10086"]
  end

  subgraph api ["FastAPI /api/v1"]
    QuizSvc["Quiz"]
    LocalSvc["Local bank"]
    PlaceSvc["CEFR placement"]
    ReportSvc["Report"]
    SrsSvc["FSRS"]
    UserSvc["User / hearts / VIP"]
    KbSvc["Knowledge RAG"]
  end

  subgraph data ["Storage"]
    SQLite[("SQLite demo")]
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

Module-level detail: [docs/ARCHITECTURE.md](./docs/ARCHITECTURE.md) (Chinese).

**Stack**: Taro 4 · React 18 · FastAPI · LangChain · DeepSeek · SQLite / PostgreSQL · FSRS-4.5

---

## 🚀 Quick start

### 1. Backend

```bash
cd backend
python -m venv venv
# Windows: .\venv\Scripts\activate
# macOS / Linux: source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

In `backend/.env`:

```env
DEEPSEEK_API_KEY=sk-your-key
DB_BACKEND=sqlite
SQLITE_PATH=data/demo.db
JWT_SECRET=change-me-in-production
```

> 💡 CET-4, listening, and placement run without a DeepSeek key. Speaking, grammar, and reading need one.

```bash
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

API docs: <http://127.0.0.1:8000/docs>

### 2. H5

```bash
cd frontend
npm install
npm run dev:h5
```

Open **http://localhost:10086/** (use localhost, not a VPN adapter IP). Dev API: `http://localhost:8000/api/v1`.

H5 uses `POST /user/demo-login`. Browsers block autoplay — tap play on listening items. The first Taro compile can take several minutes.

### 3. WeChat mini program

```bash
cd frontend
npm run dev:weapp
```

Import `frontend/dist` in WeChat DevTools and set `WECHAT_APP_ID` / `WECHAT_APP_SECRET`.

### Tests

```bash
cd backend
python -m pytest -q
```

---

## 🎮 Features

| Module | What it does |
| :--- | :--- |
| **Quests** | Instant CET-4/6 and listening; LLM for speaking, tense, prepositions, reading |
| **CEFR placement** | Eight easy-to-hard vocab items; recommends A1–C1 |
| **Spaced repetition** | FSRS-4.5; home “review today” |
| **Listening** | Hear then choose; replay |
| **Hearts & practice** | Daily hearts; practice spends none |
| **Streak freeze** | Cover a missed day |
| **Report** | Score first; local coaching for vocab |
| **Wrong book** | Missed words, retry |
| **Knowledge base** | PDF / Word / Markdown → RAG quizzes |
| **Speaking** | Listen, shadow, score |
| **PK / leaderboard** | Invite a duel; XP ranking |
| **VIP** | Demo checkout; WeChat Pay with merchant certs |

---

## 📡 Main APIs

Prefix: `/api/v1`.

| Method | Path | Purpose |
| :--- | :--- | :--- |
| `POST` | `/user/demo-login` | H5 demo login |
| `POST` | `/user/login` | WeChat `code` login |
| `GET` | `/user/placement` | Placement quiz |
| `POST` | `/user/placement/submit` | Save CEFR |
| `POST` | `/quiz/generate/async` | Create quiz task |
| `GET` | `/quiz/task/{id}` | Poll task |
| `POST` | `/report/generate` | Report |
| `GET` | `/user/reviews/due` | Due words |
| `POST` | `/knowledge/documents` | Upload a document |
| `POST` | `/pk/rooms` | Create a PK room |

---

## 📦 Layout

```text
ai-english-learn/
├── backend/                 FastAPI + LangChain
├── frontend/                Taro 4 mini program + H5
├── docs/ARCHITECTURE.md
├── README.md
└── README.en.md
```

---

## 🔒 Security and deploy

- Do not commit `backend/.env`, secrets, or database files.
- Rotate `JWT_SECRET` in production.
- Image: `backend/Dockerfile`; health check `/api/v1/health`.
- Production DB: `DB_BACKEND=postgres`, schema `ai_english_learn`.

---

## Docs

| Doc | Content |
| :--- | :--- |
| [docs/ARCHITECTURE.md](./docs/ARCHITECTURE.md) | Modules, APIs, design notes (zh) |
| [docs/README.md](./docs/README.md) | Extra design / interview docs |
| [backend/.env.example](./backend/.env.example) | Env template |

---

## Roadmap

- [x] Local CET banks and listening items
- [x] FSRS, placement, streak freeze
- [x] H5 demo login and faster reports
- [x] Knowledge RAG, speaking, PK, leaderboard
- [ ] Live WeChat Pay (merchant certs)
- [ ] Cross-process quiz queue
- [ ] Local grammar bank (less LLM)

---

<p align="center">
  If this helps you, a ⭐ is appreciated.<br/>
  Bugs and ideas:
  <a href="https://github.com/jiasongqi/ai-english-learn/issues">GitHub Issues</a>
</p>

<p align="center">
  <a href="./LICENSE">MIT</a> © AI English Quest
</p>
