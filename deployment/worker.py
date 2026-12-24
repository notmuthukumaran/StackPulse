"""Run a single deployed monitoring worker using a PostgreSQL advisory lock."""
import os
import subprocess
import sys
import time

import psycopg
from psycopg.conninfo import conninfo_to_dict

from .processes import StopFlag, stop_processes

# Session-level lock on the shared database prevents overlapping workers on redeploy.
LOCK_KEY = 592143601


def main():
    os.environ["DJANGO_SETTINGS_MODULE"] = "config.production"
    from django import setup
    setup()
    from django.conf import settings

    stop = StopFlag()
    stop.install()
    child = None
    params = conninfo_to_dict(os.environ["DATABASE_URL"])
    # Preserve the validated production connection mode.
    params["sslmode"] = settings.DATABASES["default"]["OPTIONS"]["sslmode"]
    params["connect_timeout"] = 10
    try:
        with psycopg.connect(**params, autocommit=True) as lock_connection:
            print("Waiting for the StackPulse worker lock...", flush=True)
            while not stop.requested:
                acquired = lock_connection.execute(
                    "SELECT pg_try_advisory_lock(%s)", (LOCK_KEY,)
                ).fetchone()[0]
                if acquired:
                    break
                time.sleep(3)
            if stop.requested:
                return 0
            print("Worker lock acquired. Starting monitoring.", flush=True)
            child = subprocess.Popen([sys.executable, "manage.py", "monitor_worker"])
            try:
                while not stop.requested and child.poll() is None:
                    # Ensure the lock session has not silently disconnected.
                    lock_connection.execute("SELECT 1")
                    time.sleep(3)
                return 0 if stop.requested else 1
            finally:
                stop_processes([child])
    except psycopg.Error:
        print("Worker database lock or connection failed; stopping worker.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
