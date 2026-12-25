import uuid
from django.conf import settings
from django.db import models
from django.utils import timezone
from apps.lockers.models import Locker


def document_upload_to(instance, filename):
    return f'documents/{instance.owner_id}/{uuid.uuid4().hex}.bin'


class ActiveDocumentManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset().filter(deleted_at__isnull=True)


class Document(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='documents')
    locker = models.ForeignKey(Locker, on_delete=models.CASCADE, related_name='documents')
    original_name = models.CharField(max_length=255)
    stored_file = models.FileField(upload_to=document_upload_to)
    content_type = models.CharField(max_length=120)
    size_bytes = models.PositiveBigIntegerField()
    sha256 = models.CharField(max_length=64)
    is_encrypted = models.BooleanField(default=True)
    deleted_at = models.DateTimeField(null=True, blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    objects = ActiveDocumentManager()
    all_objects = models.Manager()

    class Meta:
        ordering = ['-uploaded_at']
        base_manager_name = 'all_objects'

    def __str__(self):
        return self.original_name

    @property
    def is_deleted(self) -> bool:
        return self.deleted_at is not None

    @property
    def extension(self) -> str:
        name = (self.original_name or '').lower()
        return name.rsplit('.', 1)[-1] if '.' in name else ''

    @property
    def can_preview(self) -> bool:
        return (self.content_type or '').lower() in {
            'text/plain', 'image/png', 'image/jpeg', 'application/pdf',
        }
