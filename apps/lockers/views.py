from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from .forms import LockerForm
from .models import Locker
from apps.audit.services import log_event


@login_required
def index(request):
    lockers = Locker.objects.filter(owner=request.user)
    return render(request, 'lockers/index.html', {'lockers': lockers})


@login_required
def detail(request, pk):
    locker = get_object_or_404(Locker, pk=pk, owner=request.user)
    documents = locker.documents.all()
    return render(request, 'lockers/detail.html', {'locker': locker, 'documents': documents})


@login_required
def create(request):
    if request.method == 'POST':
        form = LockerForm(request.POST)
        if form.is_valid():
            locker = form.save(commit=False)
            locker.owner = request.user
            try:
                locker.save()
            except Exception:
                form.add_error('name', 'You already have a locker with this name.')
            else:
                log_event(request, 'locker.create', actor=request.user, target=locker, metadata={'name': locker.name})
                messages.success(request, 'Locker created.')
                return redirect('lockers:detail', pk=locker.pk)
    else:
        form = LockerForm()
    return render(request, 'lockers/form.html', {'form': form, 'title': 'Create locker'})


@login_required
def edit(request, pk):
    locker = get_object_or_404(Locker, pk=pk, owner=request.user)
    if request.method == 'POST':
        form = LockerForm(request.POST, instance=locker)
        if form.is_valid():
            try:
                form.save()
            except Exception:
                form.add_error('name', 'You already have a locker with this name.')
            else:
                log_event(request, 'locker.update', actor=request.user, target=locker, metadata={'name': locker.name})
                messages.success(request, 'Locker updated.')
                return redirect('lockers:detail', pk=locker.pk)
    else:
        form = LockerForm(instance=locker)
    return render(request, 'lockers/form.html', {'form': form, 'title': 'Edit locker', 'locker': locker})


@login_required
def delete(request, pk):
    locker = get_object_or_404(Locker, pk=pk, owner=request.user)
    if request.method == 'POST':
        name = locker.name
        lid = locker.pk
        locker.delete()
        log_event(request, 'locker.delete', actor=request.user, metadata={'locker_id': lid, 'name': name})
        messages.success(request, 'Locker deleted.')
        return redirect('lockers:index')
    return render(request, 'lockers/delete.html', {'locker': locker})
