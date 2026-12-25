from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.audit.services import log_event
from apps.notifications.models import Notification
from apps.notifications.services import notify
from .forms import TemporaryAccessForm
from .models import TemporaryAccess


@login_required
def index(request):
    grants = TemporaryAccess.objects.filter(owner=request.user).select_related('recipient', 'document', 'locker')
    return render(request, 'temporary_access/index.html', {'grants': grants})


@login_required
def create(request):
    if request.method == 'POST':
        form = TemporaryAccessForm(request.POST, user=request.user)
        if form.is_valid():
            grant = form.save()
            log_event(request, 'temp_access.create', actor=request.user, target=grant.target, metadata={
                'grant_id': grant.pk,
                'recipient_id': grant.recipient_id,
                'target': grant.target_type,
                'permission': grant.permission,
                'one_time': grant.one_time,
                'expires_at': grant.expires_at.isoformat(),
            })
            notify(
                grant.recipient,
                Notification.KIND_TEMP_ACCESS,
                'Temporary access granted',
                'Temporary access to a document or locker was granted to you. Check its expiry time in your shared items.',
                link=reverse('sharing:index'),
            )
            messages.success(request, 'Temporary access granted.')
            return redirect('temporary_access:index')
    else:
        initial = {}
        if request.GET.get('document'):
            initial['document'] = request.GET['document']
        if request.GET.get('locker'):
            initial['locker'] = request.GET['locker']
        form = TemporaryAccessForm(user=request.user, initial=initial)
    return render(request, 'temporary_access/create.html', {'form': form})


@login_required
@require_POST
def revoke(request, pk):
    grant = get_object_or_404(TemporaryAccess, pk=pk, owner=request.user)
    if grant.revoked_at is None:
        grant.revoked_at = timezone.now()
        grant.save(update_fields=['revoked_at'])
        log_event(request, 'temp_access.revoke', actor=request.user, target=grant.target, metadata={'grant_id': grant.pk})
        notify(
            grant.recipient,
            Notification.KIND_TEMP_ACCESS,
            'Temporary access revoked',
            'The owner revoked your temporary access. Access is denied immediately.',
            link=reverse('notifications:index'),
        )
        messages.success(request, 'Temporary access revoked immediately.')
    return redirect('temporary_access:index')
