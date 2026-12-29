# BOOKESH architecture

- Existing Odoo remains the public catalogue and marketing website.
- Next.js is the separate student-facing application.
- FastAPI owns student identity, attempts, answers, scoring and entitlements.
- PostgreSQL is the authoritative transactional store.

## Security invariants

1. Never trust client-side marks, prices, payment success, attempt status or time.
2. Store attempt start and deadline on the server; browser countdown is display only.
3. Persist an answer before acknowledging it as saved.
4. Use idempotency keys and unique constraints for submissions and payment events.
5. Keep answer keys server-side until the configured release time.
6. Never commit secrets or expose them to the browser.
7. Preserve immutable published-test snapshots.

Odoo Standard external API access must not be assumed. Do not directly access the Odoo database or copy Odoo passwords. SSO is out of scope until separately designed.

## Production gates

Implement database migrations, real readiness checks, email verification, sessions, admin MFA/RBAC, audit logs, payment verification/webhooks, backups and restore drills, privacy controls, security review and load tests before launch.
