# Production operations

This runbook describes the release checks for an operator with access to the target environment. The repository does not contain production credentials or a staging database.

## Environment and secrets

- Keep staging and production databases, provider keys, and `SECRET_KEY` separate. Inject secrets from the deployment platform's secret manager; never commit `.env` or print secret values in CI logs. Set `COMPOSE_DATABASE_URL` when deploying with Docker Compose, or `DATABASE_URL` for a direct backend deployment.
- Do not use the development credentials in `docker-compose.yaml` for a public deployment. Set database credentials and provider keys through the platform's protected environment or secret integration.
- Configure the login, session, and evaluation quotas from observed provider usage. Provider token and cost fields are logged only when OpenRouter returns them; missing cost data is reported as unavailable, not estimated.

## Release and schema changes

1. Deploy the candidate to staging backed by an isolated database. Do not copy production answer text into staging unless it has been consented for that use and anonymized.
2. Take a database backup and verify that the backup can be listed before changing the schema.
3. Run the Alembic upgrade once as a deployment job, then roll out the application. Do not run migrations independently from each API replica.
4. Smoke-test login, session generation, answer submission, evaluation, history retrieval, and history deletion. Check `/health` for process liveness and `/health/ready` for database readiness.
5. Keep the previous application image available. Prefer a forward fix if the new schema is already in use; only downgrade a revision after reviewing its data impact and testing it against a restored copy. The initial baseline downgrade is intentionally a no-op and must not be treated as a schema reset.

### Legacy JSON import

FastAPI startup currently calls `init_db()`, which attempts to import `backend/data/users.json` and `backend/data/history.json` into PostgreSQL. Docker Compose mounts that directory into the API container, and the same data is included in the backend image. Inspect these files before deployment; do not ship or mount unconsented answer data. This import is separate from Alembic and runs during API startup, so replace it with an explicit one-shot migration before scaling production to multiple API replicas while legacy files are present.

## Backup and restore drill

Provide `PGHOST`, `PGPORT`, `PGDATABASE`, `PGUSER`, and `PGPASSWORD` from the secret manager or a protected operator environment. Do not put passwords in command arguments or this document.

```bash
export BACKUP_FILE="ai-interview-$(date -u +%Y%m%dT%H%M%SZ).dump"
pg_dump --format=custom --no-owner --file="$BACKUP_FILE" "$PGDATABASE"
pg_restore --list "$BACKUP_FILE"
```

For a restore drill, create a new disposable database and restore into it. Never restore over production as a test:

```bash
createdb "$RESTORE_DATABASE"
pg_restore --no-owner --dbname="$RESTORE_DATABASE" "$BACKUP_FILE"
```

Run the application smoke checks against the restored database, record the backup timestamp and restore duration, then remove the disposable database using the database provider's controlled cleanup procedure. Set backup retention and recovery objectives according to the organization's policy before public launch; neither is defined by this repository.

## Observability

Use the `X-Request-ID` response header to correlate application request logs with provider calls. Logs include route, status, duration, model, rubric version, token usage, and provider cost when returned. They must not include prompts, answers, provider response bodies, access tokens, or secret values. Aggregate request and provider duration logs in the deployment platform to monitor p95 latency and error rates.
