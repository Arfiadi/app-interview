# Repository guidance

AI Interview Coach uses Next.js for the UI and browser-facing BFF, FastAPI for the API, and PostgreSQL as the source of truth for application data.

## Project conventions

- Keep browser authentication behind the Next.js API layer. Use the existing HttpOnly cookie helpers; do not expose access tokens to browser JavaScript or store them in local storage.
- Validate input at API boundaries. Do not log secrets, access tokens, or interview answer text.
- Persist application data through the backend database layer. Version schema changes with Alembic; review generated migrations and do not run production migrations concurrently from API replicas.
- For behavior changes, run the targeted checks for the affected layer and add regression coverage when it meaningfully protects the behavior.

## Common commands

Backend, from `backend/` with dependencies installed and `DATABASE_URL` configured:

```bash
pytest -c pytest.ini
alembic -c alembic.ini upgrade head
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Frontend, from `frontend-app/` after `npm install`:

```bash
npm test
npm run lint
npm run build
npm run dev
```

The PostgreSQL integration test is opt-in: set `TEST_DATABASE_URL` to a disposable PostgreSQL database whose name ends in `_test` before running the backend tests.

## Documentation

- `README.md`: setup, architecture, commands, API reference, and test basics.
- `docs/rubric-calibration.md`: human-review protocol and rubric agreement report.
- `docs/production-operations.md`: staging, secret handling, migration, backup, restore, and release checks.
- `project_recommendations.md`: release readiness and remaining operational work.
