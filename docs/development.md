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

The API currently includes environment validation, PostgreSQL connectivity, SQLAlchemy models for users, sessions, audit logs and expiring single-use tokens, an initial schema plus one-time-token migration, Argon2 password hashing and opaque-token digest helpers. The token utilities and models are foundations only; the actual email verification, password reset and session endpoints/flows have not yet been implemented.

The web preview includes responsive navigation, search and category filters for the exam catalogue, accessible focus/skip navigation, sample CBT question states and the admin workspace. Preview records and authentication remain local/static and are not connected to the API.

The following are still required before production: registration/login endpoints, email delivery and verification, password reset, session lifecycle and CSRF controls, admin MFA and server-side RBAC, question bank and test lifecycle APIs, server-authoritative CBT attempts/answer persistence/scoring, Razorpay verification/webhooks, operational monitoring, backup/restore drills, privacy review and load testing. Do not use this scaffold as a live exam service yet.
