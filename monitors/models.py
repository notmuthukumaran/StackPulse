from django.conf import settings
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
class Monitor(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    url = models.URLField(max_length=500)
    interval = models.PositiveIntegerField(default=5,validators=[MinValueValidator(1),MaxValueValidator(60)])
    expected_status = models.PositiveIntegerField(default=200,validators=[MinValueValidator(100),MaxValueValidator(599)])
    active = models.BooleanField(default=True)
    last_checked = models.DateTimeField(null=True,blank=True)
    def __str__(self): return self.name
class Check(models.Model):
    monitor = models.ForeignKey(Monitor,on_delete=models.CASCADE,related_name='checks')
    checked_at = models.DateTimeField(auto_now_add=True)
    status_code = models.PositiveIntegerField(null=True)
    response_ms = models.FloatField()
    success = models.BooleanField()
    error = models.CharField(max_length=250,blank=True)
    class Meta:
        ordering = ['-checked_at']
class Incident(models.Model):
    monitor = models.ForeignKey(Monitor,on_delete=models.CASCADE,related_name='incidents')
    started = models.DateTimeField()
    recovered = models.DateTimeField(null=True,blank=True)
    reason = models.CharField(max_length=250)

class Application(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    def __str__(self): return self.name

class Component(models.Model):
    application = models.ForeignKey(Application, on_delete=models.CASCADE, related_name='components')
    monitor = models.OneToOneField(Monitor, on_delete=models.CASCADE, related_name='component')

class Deployment(models.Model):
    application = models.ForeignKey(Application, on_delete=models.CASCADE, related_name='deployments')
    version = models.CharField(max_length=100)
    deployed_at = models.DateTimeField()


class AlertPreference(models.Model):
    owner = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    email = models.EmailField(blank=True)
    email_enabled = models.BooleanField(default=False)
    telegram_chat_id = models.CharField(max_length=40, blank=True)
    telegram_enabled = models.BooleanField(default=False)
    slow_ms = models.PositiveIntegerField(default=2000)

class Notification(models.Model):
    monitor = models.ForeignKey(Monitor, on_delete=models.CASCADE, related_name='notifications')
    kind = models.CharField(max_length=20)
    message = models.CharField(max_length=500)
    created = models.DateTimeField(auto_now_add=True)
    read = models.BooleanField(default=False)
    email_status = models.CharField(max_length=20, default='disabled')
    telegram_status = models.CharField(max_length=20, default='disabled')
    class Meta:
        ordering = ['-id']
