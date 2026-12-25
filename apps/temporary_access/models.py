from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone

from apps.documents.models import Document
from apps.lockers.models import Locker


class TemporaryAccess(models.Model):
    PERM_VIEW = 'view'
    PERM_DOWNLOAD = 'download'
    PERMISSION_CHOICES = [
        (PERM_VIEW, 'View only'),
        (PERM_DOWNLOAD, 'View & download'),
    ]

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='temp_access_given')
    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='temp_access_received')
    document = models.ForeignKey(Document, null=True, blank=True, on_delete=models.CASCADE, related_name='temporary_access')
    locker = models.ForeignKey(Locker, null=True, blank=True, on_delete=models.CASCADE, related_name='temporary_access')
    permission = models.CharField(max_length=10, choices=PERMISSION_CHOICES, default=PERM_VIEW)
    expires_at = models.DateTimeField()
    one_time = models.BooleanField(default=False)
    used_at = models.DateTimeField(null=True, blank=True)
    revoked_at = models.DateTimeField(null=True, blank=True)
    reminder_sent_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.CheckConstraint(
                condition=(
                    (Q(document__isnull=False) & Q(locker__isnull=True))
                    | (Q(document__isnull=True) & Q(locker__isnull=False))
                ),
                name='temp_access_exactly_one_target',
            ),
        ]

    def __str__(self):
        return f'{self.target} -> {self.recipient} until {self.expires_at:%Y-%m-%d %H:%M}'

    @property
    def target(self):
        return self.document or self.locker

    @property
    def target_type(self) -> str:
        return 'document' if self.document_id else 'locker'

    @property
    def is_expired(self) -> bool:
        return self.expires_at <= timezone.now()

    @property
    def is_used(self) -> bool:
        return self.used_at is not None

    @property
    def is_active(self) -> bool:
        if self.revoked_at is not None or self.is_expired:
            return False
        if self.one_time and self.is_used:
            return False
        return True

    @property
    def status(self) -> str:
        if self.revoked_at is not None:
            return 'revoked'
        if self.is_used:
            return 'used'
        if self.is_expired:
            return 'expired'
        return 'active'

    @property
    def status_label(self) -> str:
        return {
            'revoked': 'Revoked',
            'used': 'Used',
            'expired': 'Expired',
            'active': 'Active',
        }[self.status]


def active_temporary_accesses():
    now = timezone.now()
    return TemporaryAccess.objects.filter(
        revoked_at__isnull=True,
        expires_at__gt=now,
    ).filter(Q(one_time=False) | Q(used_at__isnull=True))


def consume_temporary_access(user, document):
    """Consume a one-time temporary grant for this document after a successful access."""
    if not user or not user.is_authenticated:
        return None
    if document.owner_id == user.id:
        return None
    target_filter = Q(document=document)
    if document.locker_id:
        target_filter |= Q(locker_id=document.locker_id)
    grant = active_temporary_accesses().filter(
        recipient=user, one_time=True, used_at__isnull=True,
    ).filter(target_filter).first()
    if grant is None:
        return None
    now = timezone.now()
    updated = TemporaryAccess.objects.filter(pk=grant.pk, used_at__isnull=True).update(used_at=now)
    if updated:
        grant.used_at = now
        return grant
    return None


def temporary_access_denial_reason(user, target) -> str | None:
    """Explain an inactive temporary grant to its intended recipient without leaking to others."""
    if not user or not user.is_authenticated:
        return None
    if isinstance(target, Document):
        target_filter = Q(document=target)
        if target.locker_id:
            target_filter |= Q(locker_id=target.locker_id)
    else:
        target_filter = Q(locker=target)
    grant = TemporaryAccess.objects.filter(recipient=user).filter(target_filter).order_by('-created_at').first()
    if grant is None or grant.is_active:
        return None
    if grant.revoked_at is not None:
        return 'Your temporary access was revoked by the owner.'
    if grant.is_used:
        return 'This one-time access has already been used.'
    if grant.is_expired:
        return 'Your temporary access has expired.'
    return None
