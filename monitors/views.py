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

def signup(request):
    form=UserCreationForm(request.POST or None)
    if request.method=='POST' and form.is_valid(): form.save(); return redirect('login')
    return render(request,'form.html',{'form':form,'heading':'Create account'})
@login_required
def dashboard(request):
    monitors=Monitor.objects.filter(owner=request.user).annotate(total=Count('checks'),passed=Count('checks',filter=Q(checks__success=True)),avg=Avg('checks__response_ms',filter=Q(checks__success=True)))
    rows=[]
    for m in monitors: rows.append({'monitor':m,'latest':m.checks.first(),'uptime':round(100*m.passed/m.total,2) if m.total else None})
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
    return render(request,'detail.html',{'m':m,'checks':m.checks.all()[:100],'incidents':m.incidents.order_by('-started')[:50]})
@login_required
@require_POST
def delete(request,pk):
    get_object_or_404(Monitor,pk=pk,owner=request.user).delete(); return redirect('dashboard')
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def api(request):
    return Response(list(Monitor.objects.filter(owner=request.user).values('id','name','url','active','last_checked')))
