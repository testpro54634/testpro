# Development

## API

From apps/api, create a Python 3.11+ virtual environment, activate it, then run:

    pip install -e ".[dev]"
    uvicorn app.main:app --reload
    pytest

## Web

From apps/web, run:

    npm install
    npm run dev
    npm run build

Copy .env.example to an untracked .env and replace development values. Never use example secrets in staging or production.

This is a foundation scaffold, not a complete CBT product. Authentication routes, email verification, migrations, question bank, exam lifecycle, autosave, scoring, payment integration, admin UI and production deployment are not implemented yet.
