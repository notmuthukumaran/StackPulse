StackPulse Phase 8: deployment + documentation upgrade

Merge this ZIP into the existing Phase 7 project. It adds production
configuration without changing local config/settings.py, monitoring
engine, alert delivery, database models or existing migrations.

Install:
  source venv/Scripts/activate
  python manage.py check
  python manage.py test monitors
  python manage.py makemigrations --check --dry-run

Production packages are separate (requirements-production.txt); Render's
bash build.sh installs them. Do not run production settings locally without
the required environment variables. Continue local runserver and monitor_worker
as usual. No new migrations.

Follow DEPLOYMENT.md after committing and pushing reviewed files.
Do not upload your local .env or DB data. Cloud DB starts empty.
