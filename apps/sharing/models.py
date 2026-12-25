from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone

from apps.documents.models import Document
from apps.lockers.models import Locker


class Share(models.Model):
    PERM_VIEW = 'view'
    PERM_DOWNLOAD = 'download'
    PERMISSION_CHOICES = [
        (PERM_VIEW, 'View only'),
        (PERM_DOWNLOAD, 'View & download'),
    ]

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='shares_given')
    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='shares_received')
    document = models.ForeignKey(Document, null=True, blank=True, on_delete=models.CASCADE, related_name='shares')
    locker = models.ForeignKey(Locker, null=True, blank=True, on_delete=models.CASCADE, related_name='shares')
    permission = models.CharField(max_length=10, choices=PERMISSION_CHOICES, default=PERM_VIEW)
    expires_at = models.DateTimeField(null=True, blank=True)
    revoked_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.CheckConstraint(
                condition=(
                    (Q(document__isnull=False) & Q(locker__isnull=True))
                    | (Q(document__isnull=True) & Q(locker__isnull=False))
                ),
                name='share_exactly_one_target',
            ),
        ]

    def __str__(self):
        target = self.document or self.locker
        return f'{target} -> {self.recipient} ({self.permission})'

    @property
    def is_active(self) -> bool:
        if self.revoked_at is not None:
            return False
        if self.expires_at is not None and self.expires_at <= timezone.now():
            return False
        return True

    @property
    def target(self):
        return self.document or self.locker

    @property
    def target_type(self) -> str:
        return 'document' if self.document_id else 'locker'


def active_shares():
    now = timezone.now()
    return Share.objects.filter(revoked_at__isnull=True).filter(
        Q(expires_at__isnull=True) | Q(expires_at__gt=now)
    )


def user_can_access_document(user, document, need='view') -> bool:
    """Object-level authorization helper for documents."""
    if not user or not user.is_authenticated:
        return False
    if getattr(document, 'deleted_at', None) is not None:
        return False
    if getattr(getattr(document, 'locker', None), 'deleted_at', None) is not None:
        return False
    if document.owner_id == user.id:
        return True
    from apps.temporary_access.models import active_temporary_accesses, TemporaryAccess

    target_filter = Q(document=document)
    if document.locker_id:
        target_filter |= Q(locker_id=document.locker_id)
    shares = active_shares().filter(recipient=user).filter(target_filter)
    grants = active_temporary_accesses().filter(recipient=user).filter(target_filter)
    if need == 'download':
        return shares.filter(permission=Share.PERM_DOWNLOAD).exists() or grants.filter(
            permission=TemporaryAccess.PERM_DOWNLOAD
        ).exists()
    return shares.exists() or grants.exists()


def user_can_access_locker(user, locker) -> bool:
    if not user or not user.is_authenticated:
        return False
    if getattr(locker, 'deleted_at', None) is not None:
        return False
    if locker.owner_id == user.id:
        return True
    from apps.temporary_access.models import active_temporary_accesses

    if active_shares().filter(recipient=user, locker=locker).exists():
        return True
    return active_temporary_accesses().filter(recipient=user, locker=locker).exists()
