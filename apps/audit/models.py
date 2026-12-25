import hashlib
from django.conf import settings
from django.db import models


class AuditEvent(models.Model):
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='audit_events')
    action = models.CharField(max_length=80)
    target_type = models.CharField(max_length=80, blank=True)
    target_id = models.CharField(max_length=80, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    prev_hash = models.CharField(max_length=64, blank=True)
    entry_hash = models.CharField(max_length=64, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.action} ({self.created_at:%Y-%m-%d %H:%M})'

    def compute_hash(self) -> str:
        payload = '|'.join([
            self.prev_hash or '',
            str(self.actor_id or ''),
            self.action,
            self.target_type,
            self.target_id,
            str(self.ip_address or ''),
            self.user_agent or '',
            self.created_at.isoformat() if self.created_at else '',
            str(self.metadata),
        ])
        return hashlib.sha256(payload.encode()).hexdigest()
