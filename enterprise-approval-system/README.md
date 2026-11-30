# Enterprise Approval System

A web-based enterprise approval system (purchase, business-trip and reimbursement requests, plus
administrator-defined custom requests) routed through configurable, sequential approval flows with a
permanent audit trail. Course project for *B/S 体系软件设计*.

> **Status: Stage 1 of 10 complete (accounts data foundation).** The database models for users,
> departments, roles and the admin audit log, plus an idempotent seed command, are implemented.
> Login/registration pages, requests, approval workflows and other frontend pages are implemented in
> later stages, following `docs/DesignDocument.pdf`. See `docs/DEVELOPMENT.md` for the stage checklist.

## Technology stack

Python 3.12 · Django 5 · PostgreSQL 16 · Django Templates · Bootstrap 5 · Vanilla JavaScript ·
Chart.js · SortableJS · Gunicorn · Docker Compose · Git

## Project structure

```
enterprise-approval-system/
├── config/            # Django project: settings (base/dev/prod), urls, wsgi, asgi
├── apps/
│   ├── accounts/      # registration, auth, profiles, departments, roles, user management
│   ├── flows/         # flow templates, nodes, custom forms, flow configuration
│   ├── requests/      # purchase, business trip, reimbursement, custom requests
│   ├── approvals/     # approval instances, tasks, history, transitions
│   ├── notifications/ # in-site notifications, read/unread
│   └── stats/         # statistics dashboard and chart data
├── templates/         # project-level Django templates
├── static/            # css / js / images
├── media/             # uploaded files (git-ignored, Docker volume)
├── docs/              # documentation (design document, test report)
├── scripts/           # helper scripts (seed data etc., later)
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── .env.example
└── manage.py
```

Each app contains `models.py`, `views.py`, `urls.py`, `admin.py`, `apps.py`, `migrations/`, `tests/`
and a `services/` package. **Business logic goes into `services/`**; views stay thin and call services
inside database transactions.

## Run with Docker (recommended)

1. Install Docker and Docker Compose.
2. Create your environment file and edit the values (set a real secret key and DB password):
   ```bash
   cp .env.example .env
   ```
3. Build and start:
   ```bash
   docker compose up --build
   ```
4. In a second terminal, create the tables and seed the departments and roles. Until Stage 10 this
   is a manual step; every command is safe to repeat and never resets existing data:
   ```bash
   docker compose exec web python manage.py migrate
   docker compose exec web python manage.py seed
   docker compose exec web python manage.py createsuperuser
   ```
5. Open <http://localhost:8000> (placeholder page) or <http://localhost:8000/admin/> (Django admin,
   log in with the superuser you created).

Stop with `Ctrl+C`, or `docker compose down`. **Do not add `-v` unless you want to delete the
database**: `-v` removes the PostgreSQL volume and all your data.

### Optional: demo accounts (local development only)

Demo accounts are never created automatically. To create them for local testing, set in your local
`.env` (never commit it):

```
ALLOW_DEMO_SEED=true
DEMO_ACCOUNT_PASSWORD=<choose-your-own-password-min-8-chars>
```

then run `docker compose up -d` again and:

```bash
docker compose exec web python manage.py seed --demo
```

If `DEMO_ACCOUNT_PASSWORD` is empty, a random password is generated and printed once. No password
is stored in the repository. See `docs/DEVELOPMENT.md` for details.

### Run the tests

```bash
docker compose exec web python manage.py test
```

## Run locally without Docker (optional)

Requires Python 3.12 and a running PostgreSQL 16.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # then export these variables, set POSTGRES_HOST=localhost
export DJANGO_SETTINGS_MODULE=config.settings.dev
python manage.py migrate
python manage.py seed
python manage.py runserver
```

## Git initialization

```bash
cd enterprise-approval-system
git init            # skip if the repository already exists
git add .
git commit -m "chore: initial project skeleton"
git branch -M main
git remote add origin https://github.com/<your-username>/<your-repo>.git
git push -u origin main
```

`.env` is git-ignored; only `.env.example` is committed. When replacing an existing local project
with a newer ZIP, keep your own `.env` and `.git/` folder and replace everything else.

## Documentation

- `docs/DesignDocument.pdf` — primary specification
- `docs/DEVELOPMENT.md` — conventions, seeding rules, technical decisions, stage checklist
- `docs/DATABASE.md` — tables implemented so far

## Roadmap

1. Skeleton — done
2. Stage 1: accounts data foundation — **done**
3. Stage 2: authentication, base layout, admin user management
4. Stage 3: flow templates and approver resolution
5. Stage 4: request core and purchase requests (draft)
6. Stage 5: approval engine and first end-to-end flow
7. Stage 6: business trip and reimbursement
8. Stage 7: notifications
9. Stage 8: statistics
10. Stage 9: custom request types and visual builder
11. Stage 10: polish, bonus features, automatic start-up, final docs
