from datetime import timedelta

from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import render
from django.urls import reverse
from django.utils import timezone

from apps.audit.views import visible_events
from apps.documents.models import Document
from apps.lockers.models import Locker
from apps.links.models import SecureLink
from apps.notifications.models import Notification
from apps.notifications.services import send_due_expiry_reminders
from apps.sharing.models import Share, active_shares, user_can_access_document, user_can_access_locker
from apps.temporary_access.models import TemporaryAccess, active_temporary_accesses


@login_required
def index(request):
    user = request.user
    send_due_expiry_reminders(user)
    now = timezone.now()
    soon_7d = now + timedelta(days=7)
    soon_24h = now + timedelta(hours=24)

    lockers_count = Locker.objects.filter(owner=user).count()
    documents_count = Document.objects.filter(owner=user, locker__deleted_at__isnull=True).count()

    given = list(
        Share.objects.filter(Q(owner=user) | Q(document__owner=user) | Q(locker__owner=user))
        .distinct().select_related('owner', 'recipient', 'document', 'locker')
        .order_by('-created_at')
    )
    given_active = [s for s in given if s.is_active][:5]

    received = []
    for share in active_shares().filter(recipient=user).select_related('owner', 'document', 'locker'):
        if share.document_id:
            if not user_can_access_document(user, share.document):
                continue
            share.open_url = reverse('documents:detail', args=[share.document_id])
        else:
            if not user_can_access_locker(user, share.locker):
                continue
            share.open_url = reverse('lockers:shared_detail', args=[share.locker_id])
        received.append(share)
    received_active = received[:5]

    received_temp = list(
        TemporaryAccess.objects.filter(recipient=user).select_related('owner', 'document', 'locker')
    )
    received_temp_active = [g for g in received_temp if g.is_active][:5]

    unread = list(Notification.objects.filter(user=user, is_read=False)[:5])
    security_alerts = list(Notification.objects.filter(user=user, is_security=True)[:4])
    recent_activity = list(visible_events(user).select_related('actor')[:8])

    expiring = []
    for s in Share.objects.filter(
        Q(owner=user) | Q(document__owner=user) | Q(locker__owner=user),
        revoked_at__isnull=True, expires_at__gt=now, expires_at__lte=soon_7d,
    ).distinct().select_related('recipient', 'document', 'locker'):
        target = s.document.original_name if s.document_id else f'{s.locker.name} (locker)'
        expiring.append({'label': f'Share with {s.recipient.get_full_name() or s.recipient.username}: {target}', 'expires_at': s.expires_at, 'url': reverse('sharing:index')})
    for g in TemporaryAccess.objects.filter(
        Q(owner=user) | Q(recipient=user), revoked_at__isnull=True,
        expires_at__gt=now, expires_at__lte=soon_24h,
    ).filter(Q(one_time=False) | Q(used_at__isnull=True)).select_related('recipient', 'document', 'locker'):
        target = g.document.original_name if g.document_id else f'{g.locker.name} (locker)'
        expiring.append({
            'label': f'Temporary access for {g.recipient.get_full_name() or g.recipient.username}: {target}',
            'expires_at': g.expires_at,
            'url': reverse('temporary_access:index') if g.owner_id == user.id else reverse('sharing:index'),
        })
    for link in SecureLink.objects.filter(
        owner=user, revoked_at__isnull=True, expires_at__gt=now, expires_at__lte=soon_7d,
    ).select_related('document'):
        if link.is_active:
            expiring.append({
                'label': f'Secure link for {link.document.original_name}',
                'expires_at': link.expires_at,
                'url': reverse('links:index'),
            })
    expiring.sort(key=lambda item: item['expires_at'])
    expiring = expiring[:8]

    return render(request, 'dashboard/index.html', {
        'lockers_count': lockers_count,
        'documents_count': documents_count,
        'shared_by_me_count': len([s for s in given if s.is_active]),
        'shared_with_me_count': len(received) + len([g for g in received_temp if g.is_active]),
        'given_active': given_active,
        'received_active': received_active,
        'received_temp_active': received_temp_active,
        'unread_notifications': unread,
        'unread_notifications_count': Notification.objects.filter(user=user, is_read=False).count(),
        'security_alerts': security_alerts,
        'recent_activity': recent_activity,
        'expiring_items': expiring,
        'now': now,
    })
