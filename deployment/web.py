"""Start the web service, optionally with a guarded worker for a small demo."""
import os
import subprocess
import sys
import time

from .processes import StopFlag, stop_processes


def main():
    os.environ["DJANGO_SETTINGS_MODULE"] = "config.production"
    # A single web service owns schema changes. The separate worker never migrates.
    subprocess.run([sys.executable, "manage.py", "migrate", "--noinput"], check=True)
    subprocess.run([sys.executable, "manage.py", "bootstrap_operator"], check=True)
    # Don't pass temporary operator credentials further into child processes.
    os.environ.pop("STACKPULSE_OPERATOR_USERNAME", None)
    os.environ.pop("STACKPULSE_OPERATOR_PASSWORD", None)
    stop = StopFlag()
    stop.install()
    processes = []
    try:
        processes.append(subprocess.Popen([
            sys.executable, "-m", "gunicorn", "config.wsgi:application",
            "--bind", "0.0.0.0:" + os.getenv("PORT", "10000"),
            "--workers", "1", "--threads", "2", "--timeout", "60",
            "--access-logfile", "-", "--error-logfile", "-",
        ]))
        if os.getenv("RUN_MONITOR_WORKER", "false").lower() == "true":
            processes.append(subprocess.Popen([sys.executable, "-m", "deployment.worker"]))
        while not stop.requested:
            if any(proc.poll() is not None for proc in processes):
                print("A managed process stopped unexpectedly.", file=sys.stderr, flush=True)
                return 1
            time.sleep(1)
        return 0
    finally:
        stop_processes(processes, timeout=25)


if __name__ == "__main__":
    raise SystemExit(main())
