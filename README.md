# StackPulse

**Application health and performance monitoring**

StackPulse is a Django application for monitoring multiple publicly accessible websites and HTTP API endpoints from one dashboard. A separate background worker performs periodic checks, stores response times, detects incidents and generates alerts. The REST API makes monitoring data accessible to authorized software.

## Features

- User accounts and ownership-based monitor access
- Configurable HTTP(S) checks, expected status, intervals, and pause/resume
- Response history, incident tracking, estimated downtime, and CSV export
- Rule-based troubleshooting suggestions and a custom health score
- Application/component grouping and before/after deployment comparisons
- In-app alerts, email and Telegram delivery configuration
- REST API with session authentication, pagination and OpenAPI/Swagger UI
- Responsive dashboard, light/dark themes and search/status filters
- Shared URL policy, public-IP validation, destination pinning and redirect blocking

## Technology

Python 3.12/3.13, Django 5.2 LTS, PostgreSQL, Django REST Framework, drf-spectacular, HTML/CSS/JavaScript, Gunicorn and WhiteNoise for deployment. SQLite is supported for local development and automated tests.

## Architecture

```mermaid
flowchart LR
    Browser["Browser / API client"] --> Web["Django web service"]
    Web --> DB[("PostgreSQL")]
    Worker["Monitoring worker"] --> DB
    Worker --> Targets["Approved public HTTP(S) endpoints"]
    Worker --> Alerts["Email / Telegram / in-app notifications"]
```

The endpoint being monitored does not need to integrate with the StackPulse API. For component-level monitoring, the target application must expose suitable health endpoints. The StackPulse API allows external software to retrieve and manage the monitoring data.

## Local setup (Windows / Git Bash)

```bash
python -m venv venv
source venv/Scripts/activate
pip install -r requirements.txt
cp .env.example .env
```

Create a PostgreSQL database named `stackpulse_db` (using pgAdmin if preferred), then configure the database variables in your private `.env`. Do not commit `.env`. Generate a unique secret key with `python -c "import secrets; print(secrets.token_urlsafe(50))"`.

```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py check
python manage.py runserver
```

Open http://127.0.0.1:8000/ and sign in. In a separate Git Bash terminal:

```bash
source venv/Scripts/activate
export SSL_CERT_FILE="$(python -m certifi)"
python -u manage.py monitor_worker
```

Add a public endpoint you are authorized to check, such as a website you own. Keep the separate worker running. A healthy status means the last check matched the expected HTTP code; it does not prove every feature works.

## API

Swagger: http://127.0.0.1:8000/api/docs/ (login required).

| Method | Endpoint | Purpose |
|---|---|---|
| GET / POST | /api/monitors/ | List or create monitors |
| GET / PUT / PATCH / DELETE | /api/monitors/{id}/ | Manage owned monitor |
| GET | /api/monitors/{id}/checks/ | Retrieve recent checks |
| GET | /api/applications/ | List applications |
| GET | /api/incidents/ | List incidents |
| GET | /api/notifications/ | List notifications |
| GET | /api/schema/ | OpenAPI schema |

The API uses authenticated Django sessions; state-changing browser requests require CSRF protection. Other users' records are not accessible through the ordinary API.

## Tests

```bash
python manage.py check
python manage.py test monitors
python manage.py makemigrations --check --dry-run
```

The automated suite covers analytics, alert transitions, API access/CRUD, UI rendering, URL security, access isolation, CSRF, deployment readiness and operator bootstrap. Network checks are mocked in tests. After installing production requirements, run `python -m unittest deployment.test_launch` to check mocked startup and worker-lock handling. Local tests can run on SQLite; verify PostgreSQL and real delivery separately.

## Deployment

See [DEPLOYMENT.md](DEPLOYMENT.md) for an HTTPS demo on Render, PostgreSQL, build and startup commands, an optional separate always-on worker, and operational limitations. Do not expose development settings to the public internet.

## Project structure

```text
config/                   Django settings, URL routing and WSGI
config/production.py      Production-only settings and static assets
monitors/models.py        Database tables
monitors/engine.py        HTTP checks and incident updates
monitors/security.py      Public target validation and socket pinning
monitors/analytics.py     Diagnostics and health score
monitors/alerts.py        In-app, email and Telegram alert delivery
monitors/api_views.py     REST serializers and viewsets
monitors/application_views.py  Application and deployment tracking
monitors/notification_views.py Alert preferences and history
monitors/management/commands/  Monitoring and operator bootstrap commands
monitors/static/stackpulse/    Frontend styling and JavaScript
templates/                Dashboard, forms, login and application views
deployment/               Gunicorn/worker startup and lifecycle helpers
```

## Scope and limitations

StackPulse is a portfolio-scale project. The health score is a custom heuristic, successful-check percentage is not exact time-based uptime, and deployment comparisons demonstrate association rather than causation. Monitoring currently uses public HTTP(S) GET requests without custom authentication headers or redirect following. Continuous alerts require a running worker. Email and Telegram require valid configured credentials and recipients. This is not an independently audited production monitoring service.

Production defaults disable public registration, require an administrator-controlled destination allowlist and require HTTPS. Before exposing the service to untrusted users, add outbound network egress enforcement, verified notification recipients, login/registration and resource quotas, worker deadlines, retention rules, and a security review. Keep secrets and private database exports out of GitHub.
