from datetime import timedelta

from django.conf import settings
from django.db.models import Q
from django.utils import timezone

from .models import LoginThrottle


def _max_attempts() -> int:
    return int(getattr(settings, 'LOGIN_MAX_FAILED_ATTEMPTS', 3))


def _lockout_minutes() -> int:
    return int(getattr(settings, 'LOGIN_LOCKOUT_MINUTES', 15))


def canonical_key(identifier: str) -> str:
    identifier = (identifier or '').strip().lower()
    if not identifier:
        return ''
    from django.contrib.auth import get_user_model
    User = get_user_model()
    user = User.objects.filter(Q(username__iexact=identifier) | Q(email__iexact=identifier)).only('pk').first()
    if user is not None:
        return f'user:{user.pk}'
    return f'id:{identifier}'


def lockout_remaining(identifier: str):
    key = canonical_key(identifier)
    if not key:
        return None
    record = LoginThrottle.objects.filter(identifier=key).first()
    if record and record.locked_until and record.locked_until > timezone.now():
        return record.locked_until - timezone.now()
    return None


def is_locked(identifier: str) -> bool:
    return lockout_remaining(identifier) is not None


def record_failure(identifier: str) -> bool:
    """Record a failed sign-in. Returns True when the identifier is locked out."""
    key = canonical_key(identifier)
    if not key:
        return False
    now = timezone.now()
    record, _ = LoginThrottle.objects.get_or_create(identifier=key)
    if record.locked_until and record.locked_until <= now:
        record.failed_count = 0
        record.locked_until = None
    if record.locked_until and record.locked_until > now:
        return True
    record.failed_count += 1
    record.last_failed_at = now
    if record.failed_count >= _max_attempts():
        record.locked_until = now + timedelta(minutes=_lockout_minutes())
    record.save()
    return bool(record.locked_until and record.locked_until > now)


def clear_failures(identifier: str) -> None:
    key = canonical_key(identifier)
    if key:
        LoginThrottle.objects.filter(identifier=key).delete()
