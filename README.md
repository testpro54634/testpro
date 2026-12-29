# BOOKESH

A modular online examination platform. This repository contains the student-facing Next.js UI and an initial FastAPI development foundation.

## Current status

The frontend includes a public landing page, exam catalogue and details, demo login/registration screens, student dashboard preview, CBT interface preview, and admin workspace previews for tests, questions, students, payments and reports.

**Important:** frontend forms, sample records, demo timer and CBT answers are not connected to a production backend. Authentication, email verification, database persistence, server-authoritative exam timing, scoring, admin RBAC, payment verification and deployment remain implementation and verification work. Do not use this repository as a live exam service yet.

## Structure

- `apps/web`: Next.js student and admin preview interface
- `apps/api`: FastAPI development foundation
- `infra`: local PostgreSQL development configuration
- `docs`: architecture and operational notes

## Frontend development

From `apps/web`:

```bash
npm install
npm run dev
npm run build
```

## Admin preview routes

- `/admin`
- `/admin/tests`
- `/admin/questions`
- `/admin/students`
- `/admin/payments`
- `/admin/reports`

See `docs/architecture.md` and `docs/development.md` for architecture and next steps.
