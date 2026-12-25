from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone

from apps.documents.models import Document
from apps.lockers.models import Locker


class Share(models.Model):
    PERM_VIEW = 'view'
    PERM_DOWNLOAD = 'download'
    PERM_EDIT = 'edit'
    PERM_RESHARE = 'reshare'
    PERMISSION_CHOICES = [
        (PERM_VIEW, 'View only'),
        (PERM_DOWNLOAD, 'View & download'),
        (PERM_EDIT, 'View, download & edit'),
        (PERM_RESHARE, 'Full access incl. re-share'),
    ]
    PERMISSION_RANK = {
        PERM_VIEW: 1,
        PERM_DOWNLOAD: 2,
        PERM_EDIT: 3,
        PERM_RESHARE: 4,
    }
    NEED_RANK = {
        'view': 1,
        'download': 2,
        'edit': 3,
        'reshare': 4,
    }
    RESHARE_GRANTABLE = [PERM_VIEW, PERM_DOWNLOAD, PERM_EDIT]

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

    @property
    def target_owner_id(self):
        if self.document_id:
            return self.document.owner_id
        return self.locker.owner_id

    @property
    def is_direct(self) -> bool:
        return self.owner_id == self.target_owner_id

    @property
    def is_expired(self) -> bool:
        return self.expires_at is not None and self.expires_at <= timezone.now()


def active_shares():
    now = timezone.now()
    return Share.objects.filter(revoked_at__isnull=True).filter(
        Q(expires_at__isnull=True) | Q(expires_at__gt=now)
    )


def permission_rank(permission) -> int:
    return Share.PERMISSION_RANK.get(permission, 0)


def _resharer_has_document_reshare(resharer_id, document) -> bool:
    target_filter = Q(document=document)
    if document.locker_id:
        target_filter |= Q(locker_id=document.locker_id)
    return active_shares().filter(
        owner_id=document.owner_id, recipient_id=resharer_id,
        permission=Share.PERM_RESHARE,
    ).filter(target_filter).exists()


def _resharer_has_locker_reshare(resharer_id, locker) -> bool:
    return active_shares().filter(
        owner_id=locker.owner_id, recipient_id=resharer_id,
        locker=locker, permission=Share.PERM_RESHARE,
    ).exists()


def effective_document_permission(user, document):
    """Return the highest effective permission for a document, or None."""
    if not user or not user.is_authenticated:
        return None
    if getattr(document, 'deleted_at', None) is not None:
        return None
    locker = getattr(document, 'locker', None)
    if getattr(locker, 'deleted_at', None) is not None:
        return None
    if document.owner_id == user.id:
        return 'owner'

    best = None
    best_rank = 0
    target_filter = Q(document=document)
    if document.locker_id:
        target_filter |= Q(locker_id=document.locker_id)
    for share in active_shares().filter(recipient=user).filter(target_filter):
        if share.owner_id == document.owner_id:
            candidate = share.permission
        elif _resharer_has_document_reshare(share.owner_id, document):
            # Re-shares cannot propagate re-share permission further.
            candidate = share.permission if share.permission in Share.RESHARE_GRANTABLE else Share.PERM_EDIT
        else:
            continue
        rank = permission_rank(candidate)
        if rank > best_rank:
            best, best_rank = candidate, rank

    from apps.temporary_access.models import active_temporary_accesses
    for grant in active_temporary_accesses().filter(recipient=user).filter(target_filter):
        candidate = grant.permission
        if candidate not in (Share.PERM_VIEW, Share.PERM_DOWNLOAD):
            candidate = Share.PERM_VIEW
        rank = permission_rank(candidate)
        if rank > best_rank:
            best, best_rank = candidate, rank
    return best


def effective_locker_permission(user, locker):
    """Return the highest effective permission for a locker, or None."""
    if not user or not user.is_authenticated:
        return None
    if getattr(locker, 'deleted_at', None) is not None:
        return None
    if locker.owner_id == user.id:
        return 'owner'

    best = None
    best_rank = 0
    for share in active_shares().filter(recipient=user, locker=locker):
        if share.owner_id == locker.owner_id:
            candidate = share.permission
        elif _resharer_has_locker_reshare(share.owner_id, locker):
            candidate = share.permission if share.permission in Share.RESHARE_GRANTABLE else Share.PERM_EDIT
        else:
            continue
        rank = permission_rank(candidate)
        if rank > best_rank:
            best, best_rank = candidate, rank

    from apps.temporary_access.models import active_temporary_accesses
    for grant in active_temporary_accesses().filter(recipient=user, locker=locker):
        candidate = grant.permission
        if candidate not in (Share.PERM_VIEW, Share.PERM_DOWNLOAD):
            candidate = Share.PERM_VIEW
        rank = permission_rank(candidate)
        if rank > best_rank:
            best, best_rank = candidate, rank
    return best


def permission_satisfies(permission, need: str) -> bool:
    if permission is None:
        return False
    if permission == 'owner':
        return True
    return permission_rank(permission) >= Share.NEED_RANK.get(need, 1)


def user_can_access_document(user, document, need='view') -> bool:
    """Object-level authorization helper for documents."""
    return permission_satisfies(effective_document_permission(user, document), need)


def user_can_access_locker(user, locker, need='view') -> bool:
    return permission_satisfies(effective_locker_permission(user, locker), need)
