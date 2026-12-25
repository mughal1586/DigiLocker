from django.conf import settings
from django.db import models
from django.utils import timezone


class ActiveManager(models.Manager):
    """Default manager that hides soft-deleted records."""

    def get_queryset(self):
        return super().get_queryset().filter(deleted_at__isnull=True)


class Locker(models.Model):
    CATEGORY_PERSONAL = 'personal'
    CATEGORY_EDUCATION = 'education'
    CATEGORY_WORK = 'work'
    CATEGORY_FAMILY = 'family'
    CATEGORY_CHOICES = [
        (CATEGORY_PERSONAL, 'Personal'),
        (CATEGORY_EDUCATION, 'Education'),
        (CATEGORY_WORK, 'Work'),
        (CATEGORY_FAMILY, 'Family'),
    ]

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='lockers')
    name = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default=CATEGORY_PERSONAL)
    deleted_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = ActiveManager()
    all_objects = models.Manager()

    class Meta:
        ordering = ['-updated_at', '-created_at']
        base_manager_name = 'all_objects'
        constraints = [
            models.UniqueConstraint(fields=['owner', 'name'], name='unique_locker_name_per_owner')
        ]

    def __str__(self):
        return self.name

    @property
    def is_deleted(self) -> bool:
        return self.deleted_at is not None
