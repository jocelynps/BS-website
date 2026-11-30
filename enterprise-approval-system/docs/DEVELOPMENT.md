# Development guide

Primary specification: `docs/DesignDocument.pdf`. This file records how the code is organized, the
technical decisions that the design document leaves open, and the progress of each stage.

## Conventions

- Business logic lives in each app's `services/` package. Views stay thin and call services inside
  database transactions.
- Settings are split into `config/settings/{base,dev,prod}.py`. `manage.py` uses `dev`; Gunicorn
  (`wsgi.py`) uses `prod`. All secrets come from environment variables (see `.env.example`).
- Money is always `Decimal` (`DecimalField(max_digits=12, decimal_places=2)`), never `float`.
- Every stage ships with automated tests. Tests are run against PostgreSQL, never SQLite.

## Running commands (Docker)

```bash
docker compose up --build -d                       # start db + web
docker compose exec web python manage.py migrate   # create/upgrade tables
docker compose exec web python manage.py seed      # departments + roles (idempotent)
docker compose exec web python manage.py createsuperuser
docker compose exec web python manage.py test      # run the test suite
```

Until Stage 10 the container does **not** run migrations or seeding automatically; run the commands
above after the first start. All of them are safe to repeat.

## Seeding

`python manage.py seed` creates the three departments (R&D, Marketing, Finance) and five roles
(employee, dept_head, finance, enterprise_head, admin). It only creates what is missing.

`python manage.py seed --demo` additionally creates development-only demo accounts
(`demo_admin`, `demo_employee`, `demo_head_rd`, `demo_head_mkt`, `demo_finance`, `demo_ceo`).

- No password is stored in the repository. Set `DEMO_ACCOUNT_PASSWORD` in your local `.env`
  (min. 8 characters), or leave it empty and a random password is generated and printed once.
- Refused when `DJANGO_DEBUG` is off unless `ALLOW_DEMO_SEED=true` is set. Docker uses
  `config.settings.prod` (DEBUG off), so set `ALLOW_DEMO_SEED=true` in `.env` for local demos only.
- Never use demo accounts in a real deployment.
- **Restart safety:** existing users, passwords, role assignments and department heads are never
  modified, reset or deleted by seeding. A demo username or e-mail that already exists is skipped.

## Technical decisions (not specified in the design document)

| Topic | Decision | Reason |
|---|---|---|
| `user_role` key | Auto `id` + unique constraint on `(user, role)` | Django 5.0/5.1 has no composite primary keys; same integrity. |
| User names | `first_name`/`last_name` removed; `real_name` used; `get_full_name()` returns it | Design has a single real name. |
| E-mail | Unique, stored lower-case in `save()` | Case-insensitive uniqueness. Forms must also normalize (Stage 2). |
| `status` vs `is_active` | `is_active` is derived: `status != disabled` | One source of truth; disabled users cannot log in. Change status with `save()`, not `QuerySet.update()`. |
| Pending users | Can authenticate; only see an "awaiting approval" page (Stage 2) | Matches "pending or ordinary-employee state" in the design. |
| Superusers | `createsuperuser` sets `status=active` | Command-line admin must work at once. Django admin access (`is_staff`) is separate from the `admin` role. |
| `admin_audit_log` location | `accounts` app, written only via `services/audit.log_admin_action()` | Admin actions on users/roles/departments are the main source; flows will reuse the same function. |
| `AdminAuditLog.operator` | Nullable, `PROTECT` | NULL = system action (seeding); users with audit history cannot be deleted. |
| `Department.head_user` | Nullable, `SET_NULL` | A head can leave without deleting the department. |
| `User.department` | Nullable, `PROTECT` | The enterprise head may have no department; departments with members cannot be deleted. |

## Stage progress

- [x] **Stage 0** — project skeleton
- [x] **Stage 1** — accounts data foundation: `User`, `Department`, `Role`, `UserRole`,
  `AdminAuditLog`, migration `0001_initial`, idempotent `seed` command, read-only audit log in admin
- [ ] Stage 2 — authentication, base layout, admin user management
- [ ] Stage 3 — flow templates and approver resolution
- [ ] Stage 4 — request core and purchase requests (draft)
- [ ] Stage 5 — approval engine, first end-to-end flow
- [ ] Stage 6 — business trip and reimbursement
- [ ] Stage 7 — notifications
- [ ] Stage 8 — statistics
- [ ] Stage 9 — custom request types and visual builder
- [ ] Stage 10 — polish, bonus features, automatic start-up, final docs
