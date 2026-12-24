import os

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction


class Command(BaseCommand):
    help = "Create a trusted operator from temporary environment variables; never resets existing accounts."

    def handle(self, *args, **options):
        username = os.getenv("STACKPULSE_OPERATOR_USERNAME", "").strip()
        password = os.getenv("STACKPULSE_OPERATOR_PASSWORD", "")
        if not username and not password:
            self.stdout.write("Operator bootstrap skipped (no bootstrap credentials).")
            return
        if not username or not password:
            raise CommandError("Set both operator bootstrap environment variables.")
        User = get_user_model()
        with transaction.atomic():
            existing = User.objects.filter(username=username).first()
            if existing:
                if not existing.is_superuser or not existing.is_active:
                    raise CommandError("Operator username already exists but is not an active administrator.")
                self.stdout.write("Operator exists; password unchanged.")
                return
            user = User(username=username, is_staff=True, is_superuser=True)
            try:
                user.full_clean(exclude=["password"])
                validate_password(password, user=user)
            except ValidationError:
                raise CommandError("Use a valid username and a strong, unique operator password.") from None
            user.set_password(password)
            user.save()
        self.stdout.write(self.style.SUCCESS("Operator account created. Remove bootstrap credentials from the host."))
