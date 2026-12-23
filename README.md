# StackPulse — Phase 1
Local development starter. Python 3.12/3.13, Django 5.2 LTS. SQLite by default; PostgreSQL optional via .env. Windows PowerShell:

    python -m venv venv
    .\venv\Scripts\Activate.ps1
    pip install -r requirements.txt
    Copy-Item .env.example .env
    python manage.py makemigrations monitors
    python manage.py migrate
    python manage.py runserver

In a second terminal activate the environment and run `python manage.py monitor_worker`. Run only one worker. Register at http://127.0.0.1:8000/signup/ and add https://example.com. The worker checks due monitors every 10 seconds. Redirects are not followed. Latency measures time to response headers including DNS and connection setup. Successful-check percentage is not exact time-based uptime.

Phase 1 includes user-owned monitors, HTTP checks, incident tracking, dashboard and read-only API. Email alerts, health scoring, deployment comparisons, charts, Swagger, tests and production deployment are pending. Public deployment requires additional security review, network egress restrictions, quotas, worker supervision and production settings. Never commit .env. This starter has been syntax checked only, not run with Django in the generation environment.
