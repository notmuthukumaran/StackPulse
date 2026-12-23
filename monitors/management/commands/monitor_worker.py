import time
from datetime import timedelta
from django.core.management.base import BaseCommand
from django.utils import timezone
from django.db import close_old_connections
from monitors.models import Monitor
from monitors.engine import run_check
class Command(BaseCommand):
    help='Run one monitoring worker in a separate terminal.'
    def add_arguments(self,parser): parser.add_argument('--once',action='store_true')
    def handle(self,*args,**options):
        while True:
            close_old_connections()
            for m in Monitor.objects.filter(active=True).iterator():
                if not m.last_checked or m.last_checked+timedelta(minutes=m.interval)<=timezone.now():
                    try: run_check(m)
                    except Exception as exc: self.stderr.write(f'Monitor {m.pk}: {exc}')
            if options['once']: return
            time.sleep(10)
