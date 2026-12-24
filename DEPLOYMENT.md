# Deploy StackPulse on Render

The configuration is intended for a **trusted-user portfolio demo**, not a public monitoring SaaS. The underlying website and worker run independently of a browser. An asleep web service cannot run its bundled worker.

## 1. Select a deployment mode

- **Free demo**: one free web service with RUN_MONITOR_WORKER=True. The worker runs only while that service is running. Render free web services sleep after inactivity, may be restarted, and have usage limits. Free Render PostgreSQL expires after 30 days. Free services block SMTP submission ports; start with in-app notifications and configure Telegram if desired. Check the provider's current limits before creating a service.
- **Continuous monitoring**: paid web service plus one paid background worker, both connected to a durable managed PostgreSQL database. Set RUN_MONITOR_WORKER=False on the web service and run the separate worker command below. This is the preferred operational architecture. Costs depend on service and database plans.

Render reference: https://render.com/docs/free
Render pricing: https://render.com/pricing
Django deployment: https://render.com/docs/deploy-django
Database connection: https://render.com/docs/postgresql-creating-connecting

## 2. Push to GitHub (after installing the Phase 8 upgrade)

In the existing StackPulse project in Git Bash:

```bash
git status
git ls-files .env
git check-ignore .env venv/ staticfiles/
git add .
git diff --cached --stat
git status --short
```

Do not continue if .env, credentials, API tokens, private data or generated files are staged. Review the actual staged file list. If secrets were previously committed, remove them from history as appropriate and rotate them before any public push.

```bash
git commit -m "Prepare StackPulse for deployment and document project"
git push origin main
```

## 3. Create PostgreSQL

Open https://dashboard.render.com/ and choose New > Postgres.
Choose a region and a plan you agree to. Create a dedicated database for StackPulse. Copy its **internal database URL** using the database's Connect menu. Keep the database external access restricted/disabled where possible. The deployment creates a new database; it does not transfer data from your laptop.

## 4. Create a web service

Choose New > Web Service, connect the StackPulse GitHub repository and branch main, use the same region as PostgreSQL, and set:

| Setting | Value |
|---|---|
| Runtime | Python |
| Build command | bash build.sh |
| Start command | python -m deployment.web |
| Health check path | /healthz/ |
| Instance count | 1 |
| Plan | Free for demo or paid for continuous operation |

The build installs requirements-production.txt and collects versioned static assets. The web startup applies migrations, optionally bootstraps a trusted administrator, then starts Gunicorn. The health check verifies database connectivity without returning sensitive details.

## 5. Configure environment variables

Enter them in the Render service Environment tab, not in GitHub. Use a strong unique value for each secret.

| Variable | Value |
|---|---|
| DEBUG | False |
| SECRET_KEY | Generate with python -c "import secrets; print(secrets.token_urlsafe(50))" |
| DATABASE_URL | The internal PostgreSQL connection URL |
| MONITOR_ALLOWED_HOSTS | Comma-separated exact approved public hostnames (e.g., example.com plus your own deployed app's hostname; no scheme, paths or wildcard) |
| TRUST_PROXY_SSL_HEADER | True for Render's managed HTTPS frontend; do not enable with an untrusted proxy |
| RUN_MONITOR_WORKER | True for bundled demo; False if using separate worker |
| STACKPULSE_OPERATOR_USERNAME | Your admin username |
| STACKPULSE_OPERATOR_PASSWORD | Strong unique password, set temporarily |
| EMAIL_BACKEND | django.core.mail.backends.console.EmailBackend (initially) |
| HSTS_SECONDS | 0 until HTTPS and domain routing are verified |

Render sets RENDER_EXTERNAL_HOSTNAME for web services; production settings use it automatically. Add exact custom hostnames using ALLOWED_HOSTS if needed. Public signup is disabled in production. Only provision trusted users. The production database requires TLS; Render's internal database uses a self-signed certificate, so the default sslmode=require encrypts transport but is not full host verification. Use stricter verified TLS where the database provider supports it.

Deploy. Wait for logs indicating the operator was created (or already exists) and Gunicorn is listening. Remove the temporary operator username/password variables after verifying login. Do not share the credentials with recruiters; use screenshots/videos or a supervised demo. Existing usernames are never promoted or passwords reset by the bootstrap command.

## 6. Smoke test the generated HTTPS URL

1. Open the site's /healthz/ — expect {"status":"ok"}.
2. Open the main URL and sign in.
3. Check CSS, navigation and Swagger.
4. Add an approved public URL and verify new monitoring records while the worker runs.
5. Test downtime/recovery with an explicitly authorized public test endpoint if desired.
6. Confirm in-app alerts. Validate Telegram/email delivery separately. The free Render plan cannot deliver through Gmail SMTP port 587; use console/in-app, Telegram, or a suitable HTTPS mail service integration if implemented.
7. Verify the app rejects a local/private destination and unauthorized users cannot sign up.

Check actual Render logs for errors. If you see redirect loops, verify the HTTPS proxy header setting and the platform's proxy configuration. Never disable secure cookie or TLS verification to fix a production connection.

After HTTPS is verified, set HSTS_SECONDS=3600 as a conservative first setting and increase only after confirming domain/HTTPS stability. Run Django's production checks on your configured environment:

```bash
DJANGO_SETTINGS_MODULE=config.production python manage.py check --deploy
```

Some checks may still warn about HSTS subdomains/preload. Do not enable them unless you control all relevant subdomains and understand the consequences.

## 7. Optional paid, continuously running background worker

Use a paid Background Worker service in the same region. Build command: python -m pip install -r requirements-production.txt
Start command: python -m deployment.worker

Set the same DATABASE_URL, DEBUG=False, SECRET_KEY, MONITOR_ALLOWED_HOSTS and exact ALLOWED_HOSTS (the web service hostname; workers do not receive RENDER_EXTERNAL_HOSTNAME). Configure notification credentials separately in the worker environment if you enable real delivery. Do not set bootstrap credentials on the worker.

Start it only after the web startup has migrated the database. Set RUN_MONITOR_WORKER=False on the web service and maintain exactly one configured worker. The worker wrapper uses a PostgreSQL advisory lock to reduce overlap during restarts/redeploys. The managed worker still needs uptime, resource and outbound network controls; no cloud tool can guarantee uninterrupted availability.

## 8. Remaining security and operational work before internet-scale use

- Keep public registration disabled; verify recipients and add abuse protection before onboarding untrusted users.
- Configure the cloud's network egress controls to block private/metadata destinations independently of application checks. Use approved public destinations only.
- Add stronger request deadlines, resource quotas, login rate limits, DB backups/retention and monitoring of the monitoring service.
- Review actual PostgreSQL permissions and connection settings.
- Inspect real notification delivery; don't log or commit bot tokens or app passwords.
- Free-hosting limits make this a time-limited/demo-only option, not continuous production monitoring.

Validation during package generation: 38 Django tests on SQLite, 2 mocked startup/worker-lock tests, production settings check, static asset collection, local Swagger assets and Gunicorn configuration validation. Rerun the mocked startup tests after installing production dependencies with python -m unittest deployment.test_launch. Real hosted PostgreSQL, provider routing, worker advisory locking across deployed instances, and external notifications require on-host testing.
