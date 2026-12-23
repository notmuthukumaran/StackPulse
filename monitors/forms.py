from django import forms
from urllib.parse import urlsplit
from .models import Monitor
class MonitorForm(forms.ModelForm):
    class Meta:
        model=Monitor
        fields=['name','url','interval','expected_status','active']
    def clean_url(self):
        url=self.cleaned_data['url']; u=urlsplit(url)
        if u.scheme not in ('http','https') or u.username or u.password or u.fragment: raise forms.ValidationError('Enter a public HTTP(S) URL without credentials or fragments.')
        return url
