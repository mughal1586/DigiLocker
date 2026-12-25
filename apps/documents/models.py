import uuid
from django.conf import settings
from django.db import models
from apps.lockers.models import Locker


def document_upload_to(instance, filename):
    return f'documents/{instance.owner_id}/{uuid.uuid4().hex}.bin'


class Document(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='documents')
    locker = models.ForeignKey(Locker, on_delete=models.CASCADE, related_name='documents')
    original_name = models.CharField(max_length=255)
    stored_file = models.FileField(upload_to=document_upload_to)
    content_type = models.CharField(max_length=120)
    size_bytes = models.PositiveBigIntegerField()
    sha256 = models.CharField(max_length=64)
    is_encrypted = models.BooleanField(default=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-uploaded_at']

    def __str__(self):
        return self.original_name
