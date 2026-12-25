import secrets
from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.documents.models import Document


def generate_token() -> str:
    return secrets.token_urlsafe(32)


class SecureLink(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='secure_links')
    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name='secure_links')
    token = models.CharField(max_length=64, unique=True, default=generate_token, db_index=True)
    password_hash = models.CharField(max_length=255, blank=True)
    expires_at = models.DateTimeField()
    max_uses = models.PositiveIntegerField(default=1)
    used_count = models.PositiveIntegerField(default=0)
    revoked_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.document.original_name} ({self.status})'

    @property
    def has_password(self) -> bool:
        return bool(self.password_hash)

    @property
    def is_expired(self) -> bool:
        return self.expires_at <= timezone.now()

    @property
    def is_exhausted(self) -> bool:
        return self.used_count >= self.max_uses

    @property
    def is_active(self) -> bool:
        return self.revoked_at is None and not self.is_expired and not self.is_exhausted

    @property
    def status(self) -> str:
        if self.revoked_at is not None:
            return 'revoked'
        if self.is_expired:
            return 'expired'
        if self.is_exhausted:
            return 'used'
        return 'active'

    @property
    def status_label(self) -> str:
        return {
            'revoked': 'Revoked',
            'expired': 'Expired',
            'used': 'Used',
            'active': 'Active',
        }[self.status]
