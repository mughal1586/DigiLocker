from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from datetime import timedelta
from django.views.decorators.http import require_POST

from .forms import LockerForm
from .models import Locker
from apps.audit.services import log_event


def _recovery_cutoff():
    days = int(getattr(settings, 'RECOVERY_WINDOW_DAYS', 30))
    return timezone.now() - timedelta(days=days)


@login_required
def index(request):
    lockers = Locker.objects.filter(owner=request.user)
    q = (request.GET.get('q') or '').strip()
    category = (request.GET.get('category') or '').strip()
    if q:
        lockers = lockers.filter(name__icontains=q)
    if category in dict(Locker.CATEGORY_CHOICES):
        lockers = lockers.filter(category=category)
    return render(request, 'lockers/index.html', {
        'lockers': lockers,
        'q': q,
        'selected_category': category,
        'categories': Locker.CATEGORY_CHOICES,
    })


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
                log_event(request, 'locker.create', actor=request.user, target=locker, metadata={'name': locker.name, 'category': locker.category})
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
                log_event(request, 'locker.update', actor=request.user, target=locker, metadata={'name': locker.name, 'category': locker.category})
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
        locker.deleted_at = timezone.now()
        locker.save(update_fields=['deleted_at'])
        log_event(request, 'locker.delete', actor=request.user, metadata={'locker_id': lid, 'name': name, 'soft_delete': True})
        days = int(getattr(settings, 'RECOVERY_WINDOW_DAYS', 30))
        messages.success(request, f'Locker moved to trash. You can restore it within {days} days.')
        return redirect('lockers:index')
    return render(request, 'lockers/delete.html', {'locker': locker})


@login_required
def trash(request):
    cutoff = _recovery_cutoff()
    lockers = Locker.all_objects.filter(
        owner=request.user, deleted_at__isnull=False, deleted_at__gte=cutoff,
    ).order_by('-deleted_at')
    days = int(getattr(settings, 'RECOVERY_WINDOW_DAYS', 30))
    return render(request, 'lockers/trash.html', {'lockers': lockers, 'recovery_days': days})


@login_required
@require_POST
def restore(request, pk):
    cutoff = _recovery_cutoff()
    locker = get_object_or_404(
        Locker.all_objects, pk=pk, owner=request.user, deleted_at__isnull=False, deleted_at__gte=cutoff,
    )
    locker.deleted_at = None
    locker.save(update_fields=['deleted_at', 'updated_at'])
    log_event(request, 'locker.restore', actor=request.user, target=locker, metadata={'locker_id': locker.pk, 'name': locker.name})
    messages.success(request, 'Locker restored.')
    return redirect('lockers:detail', pk=locker.pk)
