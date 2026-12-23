from datetime import timedelta
from django import forms
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.db.models import Avg, Count, Q
from django.utils import timezone
from .models import Application, Component, Deployment, Monitor, Check

class ApplicationForm(forms.ModelForm):
    class Meta:
        model = Application
        fields = ['name']

class ComponentForm(forms.Form):
    monitor = forms.ModelChoiceField(queryset=Monitor.objects.none())
    def __init__(self, *args, owner, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['monitor'].queryset = Monitor.objects.filter(owner=owner, component__isnull=True)

class DeploymentForm(forms.ModelForm):
    class Meta:
        model = Deployment
        fields = ['version', 'deployed_at']
        widgets = {'deployed_at': forms.DateTimeInput(attrs={'type':'datetime-local'}, format='%Y-%m-%dT%H:%M')}
    def clean_deployed_at(self):
        value = self.cleaned_data['deployed_at']
        if value > timezone.now(): raise forms.ValidationError('Deployment must not be in the future.')
        return value

@login_required
def applications(request):
    form = ApplicationForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        app = form.save(commit=False); app.owner = request.user; app.save()
        return redirect('application_detail', pk=app.pk)
    return render(request, 'applications.html', {'form':form,'apps':Application.objects.filter(owner=request.user)})

@login_required
def application_detail(request, pk):
    app = get_object_or_404(Application, pk=pk, owner=request.user)
    cf = ComponentForm(request.POST if request.method=='POST' and 'attach' in request.POST else None, owner=request.user)
    df = DeploymentForm(request.POST if request.method=='POST' and 'deploy' in request.POST else None)
    if request.method=='POST':
        if 'attach' in request.POST and cf.is_valid():
            Component.objects.get_or_create(monitor=cf.cleaned_data['monitor'], defaults={'application':app})
            return redirect('application_detail', pk=pk)
        if 'deploy' in request.POST and df.is_valid():
            d=df.save(commit=False); d.application=app; d.save()
            return redirect('application_detail', pk=pk)
    monitors=Monitor.objects.filter(owner=request.user, component__application=app)
    rows=[(m,m.checks.first()) for m in monitors]
    comparisons=[]
    for d in app.deployments.order_by('-deployed_at')[:20]:
        t=d.deployed_at; window=timedelta(hours=24)
        def stats(start,end):
            return Check.objects.filter(monitor__in=monitors, checked_at__gte=start, checked_at__lt=end).aggregate(total=Count('id'), passed=Count('id',filter=Q(success=True)), avg=Avg('response_ms',filter=Q(success=True)))
        comparisons.append((d,stats(t-window,t),stats(t,t+window)))
    return render(request,'application_detail.html',{'app':app,'rows':rows,'cf':cf,'df':df,'comparisons':comparisons})
