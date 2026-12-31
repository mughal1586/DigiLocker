from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.audit.services import log_event
from apps.notifications.models import Notification
from apps.notifications.services import notify
from apps.temporary_access.models import active_temporary_accesses
from .forms import ShareForm, SharePermissionForm
from .models import Share, active_shares, user_can_access_document, user_can_access_locker


@login_required
def index(request):
    given = Share.objects.filter(
        Q(owner=request.user) | Q(document__owner=request.user) | Q(locker__owner=request.user)
    ).distinct().select_related('owner', 'recipient', 'document', 'locker')
    received = []
    for share in active_shares().filter(recipient=request.user).select_related('owner', 'document', 'locker'):
        if share.document_id:
            if not user_can_access_document(request.user, share.document, need='view'):
                continue
            share.can_download = user_can_access_document(request.user, share.document, need='download')
            share.open_url = reverse('documents:detail', args=[share.document_id])
        else:
            if not user_can_access_locker(request.user, share.locker):
                continue
            share.can_download = False
            share.open_url = reverse('lockers:shared_detail', args=[share.locker_id])
        received.append(share)
    received_temp = active_temporary_accesses().filter(recipient=request.user).select_related('owner', 'document', 'locker')
    return render(request, 'sharing/index.html', {
        'given': given, 'received': received, 'received_temp': received_temp,
        'permission_choices': Share.PERMISSION_CHOICES,
    })


@login_required
def create(request):
    if request.method == 'POST':
        form = ShareForm(request.POST, user=request.user)
        if form.is_valid():
            share = form.save()
            log_event(request, 'share.create', actor=request.user, target=share.target, metadata={
                'share_id': share.pk, 'recipient_id': share.recipient_id,
                'target': share.target_type, 'permission': share.permission,
                'reshare': not share.is_direct,
            })
            notify(
                share.recipient,
                Notification.KIND_SHARE,
                'New item shared with you',
                'A document or locker was shared with you on DigiLocker. Sign in to view it.',
                link=reverse('sharing:index'),
            )
            if not share.is_direct:
                notify(
                    share.target_owner_id and (share.document.owner if share.document_id else share.locker.owner),
                    Notification.KIND_DOCUMENT_ACTIVITY,
                    'Shared item re-shared',
                    'A recipient with re-share permission shared one of your items with another user.',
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
    share = get_object_or_404(Share, pk=pk)
    if share.owner_id != request.user.id and share.target_owner_id != request.user.id:
        from django.http import Http404
        raise Http404()
    if share.revoked_at is None:
        share.revoked_at = timezone.now()
        share.save(update_fields=['revoked_at'])
        log_event(request, 'share.revoke', actor=request.user, target=share.target, metadata={'share_id': share.pk})
        notify(
            share.recipient,
            Notification.KIND_SHARE,
            'Shared access revoked',
            'Access to a document or locker shared with you was revoked by its owner.',
            link=reverse('sharing:index'),
        )
        messages.success(request, 'Access revoked immediately.')
    return redirect('sharing:index')


@login_required
@require_POST
def update_permission(request, pk):
    share = get_object_or_404(Share, pk=pk)
    is_target_owner = share.target_owner_id == request.user.id
    is_grantor = share.owner_id == request.user.id
    if not (is_target_owner or is_grantor):
        from django.http import Http404
        raise Http404()
    allow_reshare = share.is_direct
    form = SharePermissionForm(request.POST, share=share, allow_reshare=allow_reshare)
    if form.is_valid():
        new_permission = form.cleaned_data['permission']
        old_permission = share.permission
        if new_permission != old_permission:
            share.permission = new_permission
            share.save(update_fields=['permission'])
            log_event(request, 'share.permission.update', actor=request.user, target=share.target, metadata={
                'share_id': share.pk, 'old': old_permission, 'new': new_permission,
            })
            notify(
                share.recipient,
                Notification.KIND_SHARE,
                'Share permission updated',
                'The permission on an item shared with you was changed. Open your shared items to see the current access.',
                link=reverse('sharing:index'),
            )
            messages.success(request, 'Share permission updated.')
        else:
            messages.info(request, 'Permission unchanged.')
    else:
        messages.error(request, 'Could not update permission. Choose a valid permission.')
    return redirect('sharing:index')
