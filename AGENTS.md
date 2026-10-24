# Repository guidance

AI Interview Coach is a multi-level interview-practice application. The frontend is Next.js and includes the browser-facing BFF; the API is FastAPI; PostgreSQL is the persistent source of truth; OpenRouter provides AI responses.

## Working rules

- Inspect `git status` and relevant callers, tests, and configuration before editing. Preserve unrelated user changes and keep the diff focused.
- Follow existing module boundaries and API contracts. Make the smallest coherent change; add regression coverage when behavior changes.
- Keep access tokens server-side behind the Next.js BFF and its HttpOnly cookie helpers. Never place tokens in browser storage.
- Validate inputs at API boundaries. Do not log or send secrets, access tokens, prompts, or interview answers to logs or unrelated external services.
- Treat interview data and legacy JSON files under `backend/data/` as potentially sensitive. Do not copy them to another environment or include them in calibration data without verifying consent and anonymization.
- Use Alembic for schema changes. Review migrations and test upgrade/downgrade behavior only against disposable databases; never run production migrations from API replicas.
- Do not deploy, publish, or run destructive data operations unless the task explicitly authorizes them.
- Stage only files related to the task. Do not reset, clean, or overwrite existing user changes.

## Repository map

- `backend/api/`, `backend/services/`, `backend/models/`, `backend/core/`: API routes, business logic, data models, and infrastructure.
- `backend/tests/`: backend unit, API, migration, and opt-in PostgreSQL integration tests.
- `backend/migrations/`: Alembic schema history.
- `frontend-app/src/pages/api/`: Next.js BFF routes; `frontend-app/src/`: UI and client logic.
- `docs/`: operational and rubric-calibration guidance.

## Read references when relevant

- `README.md`: setup, architecture, API, and environment configuration.
- `frontend-app/README.md`: frontend-specific setup and commands.
- `docs/architecture.md`: read when changing component boundaries, request flows, session lifecycle, or runtime responsibilities.
- `docs/rubric-calibration.md`: read when changing scoring dimensions, prompts, calibration data, or evaluation metrics.
- `docs/production-operations.md`: read when changing deployment, secrets, migrations, backup/restore, or observability procedures.
- `project_recommendations.md`: read when changing release priorities or readiness status.

Read only the references relevant to the task and verify that referenced files exist. Do not treat linked documents as automatically loaded.

## Verification

Run checks from the indicated directory after installing the project dependencies:

```bash
# backend/ — TEST_DATABASE_URL is optional for the ordinary suite
python -m pytest -c pytest.ini

# backend/ — schema change rehearsal on the configured disposable database
python -m alembic -c alembic.ini upgrade head

# frontend-app/
npm test
npm run lint
npm run build
```

The PostgreSQL integration test runs only when `TEST_DATABASE_URL` points to a disposable PostgreSQL database whose name ends in `_test`. Never point it at staging or production data.

Run the Alembic command only after confirming `DATABASE_URL` points to a disposable database. Staging/production migrations are release operations described in `docs/production-operations.md` and require explicit task authorization.

Run focused checks first, then broader checks proportionate to the change. Before finishing, inspect the diff and report actual commands/results, failures, and checks that remain unverified. Do not claim a check passed unless it ran successfully.
