# Development

## API

From `apps/api`, create and activate a Python 3.11+ virtual environment, then run:

    pip install -e ".[dev]"
    uvicorn app.main:app --reload
    pytest

The local PostgreSQL service can be started from the repository root with:

    docker compose -f infra/compose.yaml up -d

Apply database migrations from `apps/api`:

    alembic upgrade head

Create a new migration after changing SQLAlchemy models:

    alembic revision --autogenerate -m "describe schema change"

The API exposes `/health/live` for process liveness and `/health/ready` for a real database connectivity check. The readiness endpoint returns HTTP 503 when PostgreSQL cannot be reached.

## Web

From `apps/web`, run:

    npm install
    npm run dev
    npm run build

Copy `.env.example` to an untracked `.env` and replace development values. Never use example secrets in staging or production.

## Current implementation boundary

The API now has environment validation, PostgreSQL connectivity, initial SQLAlchemy models for users, sessions and audit logs, an Alembic initial migration, password hashing utilities and CI tests.

The following are still required before production: registration/login endpoints, email verification delivery, password reset, session lifecycle and CSRF controls, admin MFA and server-side RBAC, question bank and test lifecycle APIs, server-authoritative CBT attempts/answer persistence/scoring, Razorpay verification/webhooks, operational monitoring, backup/restore drills, privacy review and load testing. Do not use this scaffold as a live exam service yet.
