# System architecture

This document records the implemented architecture of AI Interview Coach. It describes current behavior, not a target-state design. Check the relevant source and tests when changing an interface or operational assumption.

## Components and trust boundaries

```mermaid
flowchart LR
    Candidate --> Browser[Next.js UI]
    Browser --> BFF[Next.js API routes / BFF]
    BFF -->|Bearer token from HttpOnly cookie| API[FastAPI]
    API -->|sessions, answers, evaluations, quotas| DB[(PostgreSQL)]
    API -->|question and evaluation prompts; answer text| AI[OpenRouter]
    Migration[One-shot Alembic job] --> DB
```

- The browser sends application requests to the Next.js BFF. The BFF reads the `interview_session` HttpOnly cookie and attaches the JWT for authenticated FastAPI requests. Browser JavaScript does not receive the JWT.
- FastAPI owns validation, authorization, quotas, interview-session state, and persistence. PostgreSQL is the source of truth.
- OpenRouter is an external processor. Evaluation requests include the interview question and the user's answer; question generation also sends role, level, and industry context. The configured provider/model and data-processing disclosure must match the deployed environment.
- The Alembic migration service is a one-shot deployment step. API replicas must not independently upgrade the schema.

## Main request flows

### Create an interview

1. The BFF forwards the request and session JWT to `POST /interview/generate`.
2. The API atomically consumes per-user and service-wide daily generation quota in PostgreSQL.
3. FastAPI requests questions from OpenRouter, then stores the new session and returns its ID and questions.

The quota is consumed before the provider call, including when generation fails. This prevents retries from bypassing the cost guardrail.

### Submit answers and evaluate

1. Each answer is authorized against its session and stored in PostgreSQL before evaluation.
2. `POST /scoring/evaluate` checks ownership and completeness, then atomically claims an `active` session by changing it to `evaluating` and recording a lease timestamp.
3. The API consumes evaluation quota before calling the provider. Questions in one evaluation request are processed with a maximum of three concurrent tasks.
4. On success, per-question results and the overall score are stored, and the session becomes `completed`. A unique evaluation per session prevents duplicate persisted results. A retry after completion returns the stored result.
5. On provider or processing failure, the claim is cleared and the session returns to `active`; submitted answers remain stored. A stale `evaluating` lease can be reclaimed after `EVALUATION_CLAIM_TTL_MINUTES`.

```mermaid
stateDiagram-v2
    [*] --> active
    active --> evaluating: complete answers and claim
    evaluating --> completed: evaluation saved
    evaluating --> active: provider/error or quota rejection
    evaluating --> evaluating: lease expires and retry reclaims claim
    completed --> completed: retry returns stored result
```

The semaphore is created per request. It limits question-level fan-out within one session, not total provider concurrency across simultaneous requests or API replicas. Daily quotas are cost ceilings, not concurrency controls.

## Persistent data

- `users` stores account identity and password hashes.
- `sessions` stores owner, role, experience level, industry, generated questions, lifecycle status, and evaluation lease timestamps.
- `answers` stores each submitted answer by session and question index.
- `evaluations` stores the completed score and per-question feedback; `session_id` is unique.
- `usage_counters` stores atomic fixed-window counters for per-user and service-wide limits. Login subjects are HMACed before storage.

All application timestamps use timezone-aware UTC. Schema changes are versioned with Alembic.

## Runtime and deployment

Docker Compose defines PostgreSQL, a migration job, FastAPI, and the Next.js UI/BFF. The migration job waits for PostgreSQL, the API waits for migration completion, and the frontend waits for API readiness. The API serves on port `8000` in Compose; the frontend serves on `3001` inside its container and is exposed on host port `3005` by default.

At backend startup, the FastAPI lifespan calls `init_db()`. Today this cleans old quota counters and attempts to import `backend/data/users.json` and `backend/data/history.json` into PostgreSQL. Compose mounts `backend/data/` into the API container. This legacy import is application-startup behavior, separate from Alembic; inspect the mounted files before deploying and do not mount unconsented answer data. Moving legacy import to an explicit one-shot migration is a follow-up before multi-replica production rollout.

## Failure handling and observability

- `/health` reports process liveness; `/health/ready` checks database connectivity.
- Requests carry an `X-Request-ID`; logs include route, status, request/provider duration, model, rubric version, and provider usage/cost when returned. Prompts, answers, provider response bodies, and credentials must not be logged.
- Provider calls have a 45-second timeout and retry selected HTTP failures. Evaluation remains a synchronous HTTP request; there is no durable background worker or job-status API.
- Request/provider latency is logged but not aggregated to p95 by the application. Use deployment observability and representative traffic before setting latency targets or adding a worker.

## Current release constraints

- Human-reviewed calibration data is not yet available; model scores are practice feedback and the rubric must not be described as calibrated.
- Data retention policy, staging/production secret management, observed provider costs, and p95 targets are operational decisions tracked in [`project_recommendations.md`](../project_recommendations.md).
- See [`production-operations.md`](production-operations.md) for release, secret, backup/restore, and rollback procedures, and [`rubric-calibration.md`](rubric-calibration.md) for the human-review protocol.
