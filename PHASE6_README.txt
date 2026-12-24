STACKPULSE PHASE 6 — UI UPGRADE

1. Stop the development server and monitoring worker.
2. Back up/commit your Phase 5 source changes.
3. Merge these files into the existing StackPulse project. Do not replace the entire project folder.
4. In Git Bash:
   source venv/Scripts/activate
   python manage.py check
   python manage.py test monitors
5. Restart your server with python manage.py runserver and your separate monitor worker as before.
6. Refresh the website (Ctrl+F5). Try the dashboard filters, theme switch, mobile navigation,
   monitor details, application pages and notification preferences.
   
No new packages or migrations. Backend models, engine, worker, notification delivery, API,
.env, database and Git history are intentionally unchanged. The dashboard view now builds
summary metrics; successful checks are a percentage of requests, not exact time-based uptime.
The chart uses local canvas JavaScript, and the theme uses local CSS; no CDN is required.
Dashboard data auto-refreshes every 30 seconds while visible. This doesn't run monitoring
checks itself; the separate worker must still run. Other pages refresh when reloaded.
For deployment, collect these static assets using your usual Django static-file setup.
