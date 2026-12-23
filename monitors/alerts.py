import json
import urllib.request
from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from .models import AlertPreference, Notification
import ssl
import certifi
import urllib.error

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

    n = Notification.objects.select_related(
        'monitor__owner'
    ).get(pk=pk)

    pref = AlertPreference.objects.get(
        owner=n.monitor.owner
    )

    # Email notification
    if n.email_status == 'pending':

        try:
            if not pref.email_enabled or not pref.email:
                n.email_status = 'disabled'

            else:
                sent = send_mail(
                    'StackPulse: ' + n.kind,
                    n.message,
                    settings.DEFAULT_FROM_EMAIL,
                    [pref.email]
                )

                n.email_status = (
                    'console'
                    if settings.EMAIL_BACKEND.endswith(
                        'console.EmailBackend'
                    )
                    else 'sent'
                ) if sent else 'failed'

        except Exception as exc:
            n.email_status = 'failed'
            print(f"Email delivery failed: {type(exc).__name__}")

    # Telegram notification
    if n.telegram_status == 'pending':

        try:
            if not pref.telegram_enabled or not pref.telegram_chat_id:
                n.telegram_status = 'disabled'

            elif not settings.TELEGRAM_BOT_TOKEN:
                n.telegram_status = 'failed'
                print("Telegram bot token is missing.")

            else:
                token = settings.TELEGRAM_BOT_TOKEN.strip()

                url = (
                    f"https://api.telegram.org/bot"
                    f"{token}/sendMessage"
                )

                data = json.dumps({
                    'chat_id': str(pref.telegram_chat_id).strip(),
                    'text': n.message
                }).encode('utf-8')

                req = urllib.request.Request(
                    url,
                    data=data,
                    headers={
                        'Content-Type': 'application/json'
                    },
                    method='POST'
                )

                context = ssl.create_default_context(
                    cafile=certifi.where()
                )

                with urllib.request.urlopen(
                    req,
                    timeout=20,
                    context=context
                ) as response:

                    result = json.load(response)

                    if result.get('ok'):
                        n.telegram_status = 'sent'
                        print("Telegram notification sent successfully.")
                    else:
                        n.telegram_status = 'failed'
                        print("Telegram API rejected the message.")

        except urllib.error.HTTPError as exc:
            n.telegram_status = 'failed'
            print(f"Telegram HTTP error: {exc.code}")

        except urllib.error.URLError as exc:
            n.telegram_status = 'failed'
            print(f"Telegram connection error: {type(exc.reason).__name__}")

        except Exception as exc:
            n.telegram_status = 'failed'
            print(f"Telegram error: {type(exc).__name__}")

    n.save(update_fields=[
        'email_status',
        'telegram_status'
    ])