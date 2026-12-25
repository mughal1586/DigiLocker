from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.audit.services import log_event
from apps.notifications.models import Notification
from apps.notifications.services import notify
from .forms import ShareForm
from .models import Share, active_shares


@login_required
def index(request):
    given = Share.objects.filter(owner=request.user).select_related('recipient', 'document', 'locker')
    received = active_shares().filter(recipient=request.user).select_related('owner', 'document', 'locker')
    return render(request, 'sharing/index.html', {'given': given, 'received': received})


@login_required
def create(request):
    if request.method == 'POST':
        form = ShareForm(request.POST, user=request.user)
        if form.is_valid():
            share = form.save()
            log_event(request, 'share.create', actor=request.user, metadata={
                'share_id': share.pk, 'recipient_id': share.recipient_id,
                'target': share.target_type, 'permission': share.permission,
            })
            notify(
                share.recipient,
                Notification.KIND_SHARE,
                'New item shared with you',
                'A document or locker was shared with you on DigiLocker. Sign in to view it.',
                link=reverse('sharing:index'),
            )
            messages.success(request, 'Share created.')
            return redirect('sharing:index')
    else:
        initial = {}
        if request.GET.get('document'):
            initial['document'] = request.GET['document']
        if request.GET.get('locker'):
            initial['locker'] = request.GET['locker']
        form = ShareForm(user=request.user, initial=initial)
    return render(request, 'sharing/create.html', {'form': form})


@login_required
@require_POST
def revoke(request, pk):
    share = get_object_or_404(Share, pk=pk, owner=request.user)
    if share.revoked_at is None:
        share.revoked_at = timezone.now()
        share.save(update_fields=['revoked_at'])
        log_event(request, 'share.revoke', actor=request.user, metadata={'share_id': share.pk})
        messages.success(request, 'Access revoked immediately.')
    return redirect('sharing:index')
