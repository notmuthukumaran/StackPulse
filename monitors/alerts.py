import json
import urllib.request
from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from .models import AlertPreference, Notification


def evaluate(m, result):
    # Called under the monitor row lock. Two consecutive failures trigger an alert.
    pref, _ = AlertPreference.objects.get_or_create(owner=m.owner)
    recent = list(m.checks.order_by('-id')[:2])
    last = m.notifications.filter(kind__in=['down','recovery']).first()
    down = last is not None and last.kind == 'down'
    kind = None
    if not result.success and not down and len(recent)==2 and all(not c.success for c in recent):
        kind = 'down'
    elif result.success and down:
        kind = 'recovery'
    if kind:
        create_alert(m, pref, kind, f'{m.name}: {"back online" if kind == "recovery" else result.error}')
    last_speed = m.notifications.filter(kind__in=['slow','speed_recovery']).first()
    slow = last_speed is not None and last_speed.kind == 'slow'
    if result.success and result.response_ms > pref.slow_ms and not slow:
        create_alert(m, pref, 'slow', f'{m.name}: slow response ({result.response_ms} ms)')
    elif result.success and result.response_ms <= pref.slow_ms and slow:
        create_alert(m, pref, 'speed_recovery', f'{m.name}: response speed recovered')


def create_alert(m, pref, kind, message):
    n = Notification.objects.create(monitor=m, kind=kind, message=message,
        email_status='pending' if pref.email_enabled and pref.email else 'disabled',
        telegram_status='pending' if pref.telegram_enabled and pref.telegram_chat_id else 'disabled')
    transaction.on_commit(lambda: deliver(n.pk))


def deliver(pk):
    n = Notification.objects.select_related('monitor__owner').get(pk=pk)
    pref = AlertPreference.objects.get(owner=n.monitor.owner)
    if n.email_status == 'pending':
        try:
            if not pref.email_enabled or not pref.email: n.email_status = 'disabled'
            else:
                sent = send_mail('StackPulse: '+n.kind, n.message, settings.DEFAULT_FROM_EMAIL, [pref.email])
                n.email_status = ('console' if settings.EMAIL_BACKEND.endswith('console.EmailBackend') else 'sent') if sent else 'failed'
        except Exception: n.email_status = 'failed'
    if n.telegram_status == 'pending':
        try:
            if not pref.telegram_enabled or not pref.telegram_chat_id: n.telegram_status = 'disabled'
            elif not settings.TELEGRAM_BOT_TOKEN: n.telegram_status = 'failed'
            else:
                data = json.dumps({'chat_id':pref.telegram_chat_id,'text':n.message}).encode()
                req = urllib.request.Request('https://api.telegram.org/bot'+settings.TELEGRAM_BOT_TOKEN+'/sendMessage', data=data, headers={'Content-Type':'application/json'})
                with urllib.request.urlopen(req, timeout=10) as response:
                    n.telegram_status = 'sent' if json.load(response).get('ok') else 'failed'
        except Exception: n.telegram_status = 'failed'
    n.save(update_fields=['email_status','telegram_status'])
