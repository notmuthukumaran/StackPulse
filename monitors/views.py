from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.shortcuts import render,redirect,get_object_or_404
from django.views.decorators.http import require_POST
from django.db.models import Avg,Count,Q
from rest_framework.decorators import api_view,permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from .models import Monitor
from .forms import MonitorForm
from .analytics import explain, health_score
from django.http import HttpResponse
import csv

def signup(request):
    form=UserCreationForm(request.POST or None)
    if request.method=='POST' and form.is_valid(): form.save(); return redirect('login')
    return render(request,'form.html',{'form':form,'heading':'Create account'})
@login_required
def dashboard(request):
    monitors=Monitor.objects.filter(owner=request.user).annotate(total=Count('checks'),passed=Count('checks',filter=Q(checks__success=True)),avg=Avg('checks__response_ms',filter=Q(checks__success=True)))
    rows=[]
    for m in monitors: rows.append({'monitor':m,'latest':m.checks.first(),'score':health_score(list(m.checks.all()[:100])),'uptime':round(100*m.passed/m.total,2) if m.total else None})
    return render(request,'dashboard.html',{'rows':rows})
@login_required
def edit(request,pk=None):
    m=get_object_or_404(Monitor,pk=pk,owner=request.user) if pk else Monitor(owner=request.user)
    form=MonitorForm(request.POST or None,instance=m)
    if request.method=='POST' and form.is_valid(): form.save(); return redirect('dashboard')
    return render(request,'form.html',{'form':form,'heading':'Edit monitor' if pk else 'Add monitor'})
@login_required
def detail(request,pk):
    m=get_object_or_404(Monitor,pk=pk,owner=request.user)
    checks=list(m.checks.all()[:100])
    for c in checks: c.suggestion=explain(c.error) if not c.success else ''
    incidents=list(m.incidents.order_by('-started')[:50])
    for i in incidents: i.duration=(i.recovered-i.started).total_seconds()/60 if i.recovered else None
    chart=[{'time':c.checked_at.isoformat(),'ms':c.response_ms if c.success else None} for c in reversed(checks)]
    return render(request,'detail.html',{'m':m,'checks':checks,'incidents':incidents,'score':health_score(checks),'chart':chart})
@login_required
@require_POST
def delete(request,pk):
    get_object_or_404(Monitor,pk=pk,owner=request.user).delete(); return redirect('dashboard')
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def api(request):
    return Response(list(Monitor.objects.filter(owner=request.user).values('id','name','url','active','last_checked')))

@login_required
def report(request,pk):
    m=get_object_or_404(Monitor,pk=pk,owner=request.user)
    response=HttpResponse(content_type='text/csv')
    response['Content-Disposition']='attachment; filename="incidents.csv"'
    writer=csv.writer(response)
    writer.writerow(['Started','Recovered','Estimated minutes','Reason'])
    for i in m.incidents.order_by('-started').iterator():
        reason=i.reason
        if reason.startswith(('=','+','-','@','\t','\r','\n')): reason="'"+reason
        writer.writerow([i.started.isoformat(),i.recovered.isoformat() if i.recovered else '',round((i.recovered-i.started).total_seconds()/60,2) if i.recovered else '',reason])
    return response
