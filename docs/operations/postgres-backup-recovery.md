# PostgreSQL staging, backup and recovery runbook

This runbook is for an isolated staging PostgreSQL instance. It is not authorization to run migrations or load tests against production.

## Preconditions

- Obtain a dedicated staging database URL and credentials from the project owner.
- Confirm the target hostname, database name, PostgreSQL major version, storage limits and maintenance window with the owner.
- Use synthetic student accounts and synthetic test content only.
- Confirm that staging is isolated from production services and email/payment providers.
- Never put database URLs, passwords, tokens or backup credentials in Git.

## Migration rehearsal

Record the current revision before changing anything:

```sh
cd apps/api
DATABASE_URL="$STAGING_DATABASE_URL" python -m alembic current
DATABASE_URL="$STAGING_DATABASE_URL" python -m alembic heads
```

Take a backup first (see below), then run the upgrade:

```sh
DATABASE_URL="$STAGING_DATABASE_URL" python -m alembic upgrade head
DATABASE_URL="$STAGING_DATABASE_URL" python -m alembic current
```

Check application startup, admin test listing, creation of a test draft, attempt start, answer save, submit and result release. Record the revision, UTC timestamps and outcome.

## Rollback rehearsal

Only do this on a disposable staging database or a restored staging clone. Downgrade one revision, verify the expected prior revision, then re-upgrade:

```sh
DATABASE_URL="$STAGING_DATABASE_URL" python -m alembic downgrade -1
DATABASE_URL="$STAGING_DATABASE_URL" python -m alembic current
DATABASE_URL="$STAGING_DATABASE_URL" python -m alembic upgrade head
DATABASE_URL="$STAGING_DATABASE_URL" python -m alembic current
```

Migration 0008 removes result-release columns and the one-active-attempt partial index on downgrade. Downgrade can therefore discard result-release configuration values. Never use rollback as a production recovery strategy without an approved data-loss assessment. Prefer restoring a verified backup to a separate database and switching only after validation.

## Backup

Use a private, encrypted destination with access limited to the database operators. Do not commit backup files.

```sh
umask 077
pg_dump --format=custom --no-owner --no-acl \
  --file="bookesh-staging-$(date -u +%Y%m%dT%H%M%SZ).dump" \
  "$STAGING_DATABASE_URL"
pg_restore --list "bookesh-staging-YYYYMMDDTHHMMSSZ.dump" >/dev/null
sha256sum "bookesh-staging-YYYYMMDDTHHMMSSZ.dump"
```

Store the checksum and backup timestamp alongside the protected backup metadata. Confirm the backup file is non-empty and that `pg_restore --list` can read its catalogue. A successful dump command alone is not proof of recoverability.

## Recovery drill

Restore into a new, empty staging database, not over the source:

```sh
createdb "$RECOVERY_DATABASE_NAME"
pg_restore --exit-on-error --no-owner --no-acl \
  --dbname="$RECOVERY_DATABASE_URL" \
  "bookesh-staging-YYYYMMDDTHHMMSSZ.dump"
```

Then verify:

- `alembic_version` matches the expected revision.
- Core table row counts are plausible (users, exams, questions, tests, attempts and answers).
- Application can connect and authenticate a staging admin/student.
- A synthetic CBT attempt can start, save an answer and submit.
- Result-release settings and audit logs are present.
- No production hostname, credential or integration is used.

Record recovery start/end UTC timestamps, backup age, restore duration, checks performed and any errors. This repository does not define an approved RPO/RTO; the service owner must set those targets.

## Current evidence boundary

GitHub Actions runs migrations against ephemeral SQLite and PostgreSQL 16 service databases. Those checks are CI evidence, not a staging rehearsal, a backup recovery drill, or a production approval. No external staging database is configured in this repository.
