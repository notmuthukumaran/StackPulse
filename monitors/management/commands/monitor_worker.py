import time
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone
from django.db import close_old_connections

from monitors.models import Monitor
from monitors.engine import run_check


class Command(BaseCommand):

    help = "Run one monitoring worker in a separate terminal."

    def add_arguments(self, parser):
        parser.add_argument("--once", action="store_true")

    def handle(self, *args, **options):

        self.stdout.write(
            self.style.SUCCESS("StackPulse Monitoring Worker Started")
        )

        self.stdout.write("Press Ctrl+C to stop the worker.")

        try:
            while True:

                close_old_connections()

                monitors = Monitor.objects.filter(active=True)

                self.stdout.write(
                    f"\nActive monitors: {monitors.count()}"
                )

                for m in monitors.iterator():

                    if (
                        not m.last_checked
                        or m.last_checked + timedelta(minutes=m.interval)
                        <= timezone.now()
                    ):

                        timestamp = timezone.localtime().strftime(
                            "%H:%M:%S"
                        )

                        self.stdout.write(
                            f"[{timestamp}] Checking: {m}"
                        )

                        try:
                            run_check(m)

                            self.stdout.write(
                                self.style.SUCCESS(
                                    f"Check completed: {m}"
                                )
                            )

                        except Exception as exc:

                            self.stderr.write(
                                self.style.ERROR(
                                    f"Monitor {m.pk}: {exc}"
                                )
                            )

                if options["once"]:
                    return

                self.stdout.write(
                    "Waiting 10 seconds for next cycle..."
                )

                time.sleep(10)

        except KeyboardInterrupt:

            self.stdout.write(
                self.style.WARNING(
                    "\nStackPulse Monitoring Worker Stopped"
                )
            )