<div align="center">

<img src="https://placehold.co/1000x120/0f172a/38bdf8?text=AI+Interview+Coach" alt="AI Interview Coach Banner" width="100%">

<br/>

# 🎙️ AI Interview Coach
**Elevate your career with AI-driven interview simulations.**

[![Next.js 16](https://img.shields.io/badge/Next.js-16-000000?style=for-the-badge&logo=next.js)](https://nextjs.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-009688?style=for-the-badge&logo=fastapi)](https://fastapi.tiangolo.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-336791?style=for-the-badge&logo=postgresql)](https://www.postgresql.org/)
[![Docker](https://img.shields.io/badge/Docker-Ready-2496ED?style=for-the-badge&logo=docker)](https://www.docker.com/)

[**Live Application**](https://app-interview-xi.vercel.app/) • [**Backend API (Swagger)**](https://interview-backend-737275753890.asia-southeast1.run.app/docs) • [**Report a Bug**](https://github.com/Arfiadi/app-interview/issues)

</div>

---

## 🌟 Executive Summary

**AI Interview Coach** membantu kandidat berlatih wawancara melalui pertanyaan yang disesuaikan dengan role, industri, dan level pengalaman. Feedback berbantuan AI bersifat formatif untuk membantu latihan; skor bukan penilaian objektif atau prediksi hasil rekrutmen.

---

## ✨ Premium Features

| Feature | Description |
| :--- | :--- |
| 🎯 **Dynamic Tailoring** | Auto-generates nuanced questions based on your specific **Job Role**, **Industry**, and **Experience Level**. |
| 🧠 **Rubric per Level** | Jawaban diberi feedback pada relevansi, kontribusi pribadi, bukti, dan penalaran dengan ekspektasi yang disesuaikan untuk Internship hingga Managerial. |
| 💡 **Coaching Terstruktur** | Lihat bukti dari jawaban, kekuatan, area perbaikan, dan contoh pengembangan jawaban. |
| 📊 **Progres per Level** | Dashboard menampilkan tren dan ringkasan untuk level yang dipilih agar sesi dengan ekspektasi berbeda tidak tercampur. |
| 🖨️ **Cetak Laporan** | Gunakan dialog print browser untuk menyimpan laporan sesi sebagai PDF. |

---

## 🏗️ System Architecture

Arsitektur aplikasi memisahkan UI, BFF, API, penyimpanan, dan penyedia AI. Evaluasi berjalan sinkron pada request API; maksimal tiga pertanyaan diproses bersamaan dalam satu request evaluasi (bukan batas global antar-request atau replica). Belum ada worker/antrean; keputusan menambahkannya harus didasarkan pada pengukuran latensi dan beban.

```mermaid
graph LR
    User([Candidate]) <--> UI[Next.js UI]
    UI <--> BFF[Next.js API / BFF]
    BFF <-->|Server-to-server; JWT from HttpOnly cookie| API[FastAPI Backend]
    
    API -->|Source of truth| DB[(PostgreSQL)]
    
    API <-->|Questions and formative feedback| AI[OpenRouter API]
    Migration[One-shot Alembic job] --> DB
```

See [the system architecture](docs/architecture.md) for request flows, data lifecycle, failure handling, and current operational constraints. The rubric is formative and has not yet been validated with human reviewers; see the [calibration protocol](docs/rubric-calibration.md) before describing it as calibrated.

Operators should follow the [production runbook](docs/production-operations.md) for deployment, migration, backup, and rollback procedures.

---

## 🚀 Live Deployment

Experience the application in production:

- **Web Interface:** [app-interview-xi.vercel.app](https://app-interview-xi.vercel.app/)
- **Core Backend:** [interview-backend-737275753890.asia-southeast1.run.app](https://interview-backend-737275753890.asia-southeast1.run.app)

---

## ⚙️ Environment Variables

Before running the application, create a `.env` file in the repository root:

| Variable | Description | Required / default |
|---|---|:---:|
| `OPENROUTER_API_KEY` | Your OpenRouter API key | ✅ |
| `LLM_MODEL` | OpenRouter model ID (e.g. `openai/gpt-4o-mini`) | ✅ |
| `SECRET_KEY` | JWT signing secret | ✅ |
| `DATABASE_URL` | PostgreSQL connection string for direct backend development | Local default |
| `COMPOSE_DATABASE_URL` | Optional database URL injected into Compose services; defaults to the Compose PostgreSQL service | Compose default |
| `POSTGRES_DB` | Database name for the Compose PostgreSQL service | `interview_db` |
| `POSTGRES_USER` | User for the Compose PostgreSQL service | `interview_user` |
| `POSTGRES_PASSWORD` | Password for the Compose PostgreSQL service | Development only |
| `LOGIN_ATTEMPTS_PER_IP_PER_MINUTE` | Maximum login attempts per client IP (set high enough for trusted proxy traffic) | 100 |
| `LOGIN_ATTEMPTS_PER_IDENTITY_IP_PER_15_MINUTES` | Maximum attempts per client IP and normalized username | 5 |
| `DAILY_INTERVIEW_SESSIONS_PER_USER` | Maximum interview-generation attempts per user per UTC day | 5 |
| `DAILY_EVALUATION_QUESTIONS_PER_USER` | Maximum evaluated questions per user per UTC day | 50 |
| `GLOBAL_DAILY_INTERVIEW_SESSIONS` | Service-wide interview-generation attempts per UTC day | 100 |
| `GLOBAL_DAILY_EVALUATION_QUESTIONS` | Service-wide evaluated questions per UTC day | 500 |
| `EVALUATION_CLAIM_TTL_MINUTES` | Time before a claim left by a crashed evaluator can be retried | 30 |

The backend exits at startup when `SECRET_KEY` is missing. Keep `.env` and provider credentials out of source control and never expose them with a `NEXT_PUBLIC_` prefix. Compose database credentials are local-development defaults; use a deployment secret manager and unique credentials for staging and production. For a Compose deployment, inject the database URL as `COMPOSE_DATABASE_URL`; direct backend deployments use `DATABASE_URL`. See [the production operations runbook](docs/production-operations.md) before deployment.
Usage limits are enforced with atomic PostgreSQL counters shared across backend replicas, with both per-account and service-wide ceilings. Login identifiers are HMACed before storage. Evaluation attempts count against the quota even if the provider fails, which keeps retries from bypassing the cost guardrail.

---

## 💻 Developer Setup

Get the environment up and running on your local machine in under 2 minutes.

### 1. Ignition (Via Docker) - Recommended

Boot up the application stack—Frontend, Backend, and Database—with a single command:

**Windows:**
```batch
run_app.bat
```

**Linux / macOS:**
```bash
docker-compose up --build -d
```

> **Access Points:**
> - Frontend: `http://localhost:3005`
> - Backend Swagger UI: `http://localhost:8000/docs`

### 2. Run Manually (Without Docker)

<details>
<summary><strong>Backend Setup</strong></summary>

```bash
cd backend
python -m venv .venv

# Activate Virtual Env (Windows)
.venv\Scripts\activate
# Activate Virtual Env (Mac/Linux)
source .venv/bin/activate

pip install -r requirements.txt
alembic -c alembic.ini upgrade head
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```
*(Ensure PostgreSQL is running locally and configure `DATABASE_URL` in `.env`.)*
</details>

Database schema changes are versioned with Alembic. Docker Compose runs the migration service before starting the backend. For production deployments, run `alembic -c backend/alembic.ini upgrade head` once as a deployment step before rolling out API instances; do not run migrations concurrently from every API replica. The first revision creates a fresh schema or adopts the legacy schema after checking required tables, columns, and unique indexes. Back up an existing database before its first migration.

Create later revisions from the `backend` directory with `alembic revision --autogenerate -m "describe schema change"`, review the generated migration, and test both upgrade and downgrade behavior before deployment.

<details>
<summary><strong>Frontend Setup</strong></summary>

```bash
cd frontend-app
npm install
npm run dev
```
</details>

---

## 📡 API Reference

### Authentication
| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/auth/register` | Register new user |
| `POST` | `/auth/token` | Login (returns JWT) |

### Interview & Scoring
| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/interview/generate` | Generate questions for a session |
| `POST` | `/scoring/submit` | Submit a single answer |
| `POST` | `/scoring/evaluate` | Evaluate full session (returns scores & feedback) |

### History & Analytics
| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/history/all` | Get all past sessions |
| `DELETE` | `/history/all` | Delete all sessions and their answers, including unfinished sessions |
| `GET` | `/history/{session_id}` | Get single session detail |
| `DELETE` | `/history/delete/{session_id}` | Delete a session |
| `GET` | `/auth/me` | Return the authenticated user profile |
| `GET` | `/analytics/summary` | Overall stats (total sessions, avg/best score, top role) |
| `GET` | `/analytics/trend?limit=10` | Score trend over last N sessions |

### Health checks
| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/health` | Process liveness |
| `GET` | `/health/ready` | Database readiness |

---

## 📁 Project Structure

```text
app-interview/
├── backend/
│   ├── api/              # FastAPI routers (auth, interview, scoring, history, analytics)
│   ├── core/             # Config, database, security, deps
│   ├── models/           # SQLModel DB models & Pydantic schemas
│   ├── services/         # LLM feedback, OpenRouter client, similarity service
│   ├── tests/            # Pytest test suite
│   ├── Dockerfile
│   └── requirements.txt
├── frontend-app/
│   ├── src/
│   │   ├── pages/        # Next.js pages & API routes
│   │   ├── components/   # UI components
│   │   ├── context/      # AuthContext
│   │   ├── hooks/        # useApi, useInterviewSession
│   │   └── styles/
│   ├── Dockerfile
│   └── package.json
├── docker-compose.yaml
└── run_app.bat           # Windows one-click launcher
```

---

## 🧪 Testing

Backend tests use asynchronous Pytest and an in-memory SQLite database. Keep the suite aligned with the rubric evaluation and cookie-backed frontend session flow as those contracts evolve.

```bash
cd backend
pytest -c pytest.ini
```

Frontend checks, from `frontend-app/`:

```bash
npm test
npm run lint
npm run build
```

---

## 📝 Changelog

### v0.3.0 (Unreleased)
- 🎚️ Added level-aware formative rubric scoring for Internship through Managerial.
- 🔐 Moved browser authentication to HttpOnly cookies through the Next.js API layer.
- 💾 Made PostgreSQL authoritative for interview answers and added retry-safe evaluation results.
- 🛡️ Added server-side request bounds and required `SECRET_KEY` at backend startup.
- 🧹 Removed Redis from the active stack until background processing is justified by measured load.

### v0.2.0
- ♻️ Refactored scoring to use OpenRouter API (removed PyTorch / sentence-transformers — saves ~1.5 GB)
- 🗄️ Migrated session storage from JSON file to PostgreSQL
- 📊 Added analytics dashboard (score trends, KPI cards)
- 🔐 Added JWT authentication (register / login)
- 🧪 Added full pytest test suite (7 tests)
- 🐳 Updated Docker Compose with PostgreSQL & Redis services
- 🔄 Frontend migrated from JavaScript to TypeScript

### v0.1.0
- Initial release: FastAPI backend + Next.js frontend
- Local sentence-transformers model for similarity scoring

---

## 🤝 Contributing

Contributions, issues, and feature requests are welcome!
1. Fork the Project
2. Create your Feature Branch (`git checkout -b feature/AmazingFeature`)
3. Commit your Changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the Branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

---

<div align="center">
  <p>Architected and Developed by <strong>Arfiadi</strong></p>
  <a href="https://github.com/Arfiadi">
    <img src="https://img.shields.io/github/followers/Arfiadi?label=Follow&style=social" alt="GitHub" />
  </a>
</div>
