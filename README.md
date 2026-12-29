# BOOKESH

A modular online examination platform. This repository contains the student-facing Next.js UI and a FastAPI backend foundation.

## Current status

The frontend includes a responsive public landing page, searchable/filterable exam catalogue, exam details, demo login/registration screens, student dashboard preview, bilingual CBT interface preview, and admin workspace previews for tests, questions, students, payments and reports. Navigation, focus states, keyboard skip link and responsive layouts are included.

The API foundation includes PostgreSQL connectivity, SQLAlchemy identity/session/audit and one-time-token models, Alembic migrations, environment validation, Argon2 password hashing, opaque token utilities and API CI tests.

**Important:** frontend forms, sample records, demo timer and CBT answers are not connected to a production backend. Registration/login endpoints, email delivery and verification flows, session lifecycle, admin MFA/RBAC, question/test APIs, server-authoritative CBT timing and scoring, payment verification, operational hardening and deployment remain to be implemented and verified. Do not use this repository as a live exam service yet.

## Structure

- `apps/web`: Next.js student and admin preview interface
- `apps/api`: FastAPI backend foundation
- `infra`: local PostgreSQL development configuration
- `docs`: architecture and development notes

## Frontend

From `apps/web`:

    npm install
    npm run dev
    npm run build

## API

From `apps/api`:

    pip install -e ".[dev]"
    uvicorn app.main:app --reload
    pytest

Start local PostgreSQL from the repository root with `docker compose -f infra/compose.yaml up -d`, then apply migrations from `apps/api` with `alembic upgrade head`.

Admin preview routes: `/admin`, `/admin/tests`, `/admin/questions`, `/admin/students`, `/admin/payments`, `/admin/reports`.

See `docs/architecture.md` and `docs/development.md` for architecture, setup and production gates.
