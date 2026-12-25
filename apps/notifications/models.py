from django.conf import settings
from django.db import models


class Notification(models.Model):
    KIND_SHARE = 'share_received'
    KIND_TEMP_ACCESS = 'temp_access_received'
    KIND_DOCUMENT_ACTIVITY = 'document_activity'
    KIND_EXPIRY_REMINDER = 'expiry_reminder'
    KIND_NEW_LOGIN = 'new_login'
    KIND_SECURITY = 'security'
    KIND_SUSPICIOUS = 'suspicious_activity'
    KIND_CHOICES = [
        (KIND_SHARE, 'Share received'),
        (KIND_TEMP_ACCESS, 'Temporary access received'),
        (KIND_DOCUMENT_ACTIVITY, 'Document activity'),
        (KIND_EXPIRY_REMINDER, 'Expiry reminder'),
        (KIND_NEW_LOGIN, 'New sign-in'),
        (KIND_SECURITY, 'Security alert'),
        (KIND_SUSPICIOUS, 'Suspicious activity'),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notifications')
    kind = models.CharField(max_length=32, choices=KIND_CHOICES)
    title = models.CharField(max_length=120)
    message = models.TextField()
    link = models.CharField(max_length=255, blank=True)
    is_security = models.BooleanField(default=False)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [models.Index(fields=['user', 'is_read'])]

    def __str__(self):
        return f'{self.kind} for {self.user} ({self.created_at:%Y-%m-%d %H:%M})'


class NotificationPreference(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notification_preferences')
    shares_enabled = models.BooleanField(default=True)
    document_activity_enabled = models.BooleanField(default=True)
    expiry_reminders_enabled = models.BooleanField(default=True)
    login_alerts_enabled = models.BooleanField(default=True)

    def __str__(self):
        return f'Notification preferences for {self.user}'


class KnownDevice(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='known_devices')
    digest = models.CharField(max_length=64)
    first_seen = models.DateTimeField(auto_now_add=True)
    last_seen = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['user', 'digest'], name='unique_known_device'),
        ]

    def __str__(self):
        return f'{self.user} device {self.digest[:12]}'
