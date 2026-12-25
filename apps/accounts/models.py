from django.contrib.auth.models import AbstractUser, UserManager as DjangoUserManager
from django.db import models


class UserManager(DjangoUserManager):
    """Custom manager: superusers are treated as verified; regular users must verify email."""

    def create_superuser(self, username, email=None, password=None, **extra_fields):
        extra_fields.setdefault('email_verified', True)
        return super().create_superuser(username, email, password, **extra_fields)


class User(AbstractUser):
    """Custom user model. Extend here (do NOT switch after first migration)."""

    email = models.EmailField(unique=True)
    phone_number = models.CharField(max_length=30, blank=True)
    mfa_enabled = models.BooleanField(default=False)
    mfa_secret = models.CharField(max_length=64, blank=True)
    email_verified = models.BooleanField(default=False)
    theme_preference = models.CharField(
        max_length=10,
        choices=[('dark', 'Dark'), ('light', 'Light')],
        default='dark',
    )

    objects = UserManager()

    def __str__(self) -> str:
        return self.get_username()
