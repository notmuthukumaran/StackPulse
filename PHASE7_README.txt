STACKPULSE PHASE 7 — SECURITY AND FINAL TESTING

Install this incremental upgrade after Phase 6. Stop both Django processes, commit
or back up your existing changes, then merge these files into the project folder.
Do not delete .env, Git history, PostgreSQL data or venv.

Git Bash:
  source venv/Scripts/activate
  python manage.py check
  python manage.py test monitors
  python manage.py makemigrations --check --dry-run

No new migrations or dependencies. With DEBUG=True your local registration,
HTTP dashboard and monitoring workflow continue to work. Restart runserver
and a single monitor_worker (keep the existing SSL_CERT_FILE setting).

Security changes
----------------
- Shared monitor URL validation in HTML forms, REST API and worker.
- Public HTTP(S) only, default standard ports; obvious local hosts, non-public
  addresses, credentials and fragments are rejected. DNS lookup at check time
  checks IPv4/IPv6 candidates; direct validated socket connection prevents
  unchecked DNS lookup between validation and connection. Redirects are not
  followed; TLS certificate validation remains on. Invalid or blocked DNS targets
  are recorded as failed checks, but no HTTP connection is attempted.
- Stale monitoring results are discarded if the monitor's target or last check
  changed during the request. Only one worker should be run.
- API requests use authenticated ownership-based access and a 120/minute
  per-user DRF throttle (the default local cache is not a global distributed limit).
- Signup and OpenAPI schema authorization, CSRF and object isolation tests.
- When DEBUG=False, public signup is disabled by default, a strong secret is
  required, secure cookies and HTTPS redirect are enabled, and only explicitly
  allowlisted monitor hostnames are accepted. An empty allowlist denies all probes.
- Local debug mode is for localhost only, not Internet exposure.

Deployment decisions (Phase 8, do not change DEBUG for local setup)
-----------------------------------------------------------------
Set a unique long random SECRET_KEY, DEBUG=False, exact ALLOWED_HOSTS,
MONITOR_ALLOWED_HOSTS (comma-separated hostnames; do not use URLs or wildcards),
MONITOR_RESTRICT_HOSTS=True and ALLOW_PUBLIC_SIGNUP=False. Keep .env ignored.
For instance MONITOR_ALLOWED_HOSTS=example.com,api.example.com. Only owner-approved
destination domains and trusted accounts should be permitted in the demo.
Before deploying, configure HTTPS/reverse proxy and verify HTTPS detection,
run manage.py check --deploy using production settings, configure static files,
use a production WSGI server, a least-privilege database user, and a supervised
worker. Enable HSTS only after validating HTTPS. Production settings need to
match the hosting platform. Never use runserver publicly.

This is a limited application-level hardening pass, not a security audit.
Before accepting untrusted users, enforce outbound network egress rules (including
metadata/private ranges), quotas, login/registration rate limits, worker hard
deadlines and monitoring data retention, and verify notification recipients.
DNS resolution and socket reads do not provide a strict total request deadline.
DRF throttling is not a DDoS defense. Existing email/Telegram delivery code is
unchanged. Do not enable public signup with arbitrary notification recipients
until verification and abuse controls are implemented. Only monitor authorized
public endpoints; avoid credentials or private information in URL query strings.

Tests in this delivery use SQLite and mock outbound DNS/HTTP. They do not
contact private networks or send actual alerts. Test with PostgreSQL and your
owned public endpoints on your computer. All 32 tests passed in the build
environment, including 20 added security tests.

Manual test checklist:
  - Login and open dashboard, monitor details, Swagger and notifications.
  - Add https://example.com (or an owned authorized public endpoint).
  - Attempt to add http://127.0.0.1/; form must reject it.
  - Wait for a worker check and confirm successful history updates.
  - Pause/resume a monitor and confirm worker behavior.
  - Check email/Telegram preferences and confirm actual alert delivery separately.
