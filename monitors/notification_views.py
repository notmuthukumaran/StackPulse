from django import forms
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.views.decorators.http import require_POST
from .models import AlertPreference, Notification

class PreferenceForm(forms.ModelForm):
    class Meta:
        model = AlertPreference
        fields = ['email','email_enabled','telegram_chat_id','telegram_enabled','slow_ms']
    def clean(self):
        data = super().clean()
        if data.get('email_enabled') and not data.get('email'): self.add_error('email','Enter an email address.')
        if data.get('telegram_enabled') and not data.get('telegram_chat_id'): self.add_error('telegram_chat_id','Enter a chat ID.')
        if data.get('slow_ms') is not None and data['slow_ms'] < 1: self.add_error('slow_ms','Enter a positive threshold.')
        return data

@login_required
def notifications(request):
    return render(request,'notifications.html',{'notifications':Notification.objects.filter(monitor__owner=request.user)[:100]})

@login_required
@require_POST
def mark_read(request):
    Notification.objects.filter(monitor__owner=request.user,read=False).update(read=True)
    return redirect('notifications')

@login_required
def preferences(request):
    pref,_ = AlertPreference.objects.get_or_create(owner=request.user)
    form = PreferenceForm(request.POST if request.method=='POST' else None,instance=pref)
    if request.method=='POST' and form.is_valid():
        form.save(); return redirect('notifications')
    return render(request,'form.html',{'form':form,'heading':'Alert preferences'})

def unread(request):
    return {'unread_alerts':Notification.objects.filter(monitor__owner=request.user,read=False).count() if request.user.is_authenticated else 0}
