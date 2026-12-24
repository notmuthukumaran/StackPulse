from django import forms
from .models import Monitor
from .security import validate_monitor_url


class MonitorForm(forms.ModelForm):
    class Meta:
        model = Monitor
        fields = ["name", "url", "interval", "expected_status", "active"]

    def clean_url(self):
        url = self.cleaned_data["url"]
        validate_monitor_url(url)
        return url
