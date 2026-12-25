import hashlib
from datetime import timedelta

from django.conf import settings
from django.core.cache import cache
from django.core.mail import send_mail
from django.db.models import Q
from django.urls import reverse
from django.utils import timezone

from .models import KnownDevice, Notification, NotificationPreference

CATEGORY_BY_KIND = {
    Notification.KIND_SHARE: 'shares_enabled',
    Notification.KIND_TEMP_ACCESS: 'shares_enabled',
    Notification.KIND_DOCUMENT_ACTIVITY: 'document_activity_enabled',
    Notification.KIND_EXPIRY_REMINDER: 'expiry_reminders_enabled',
    Notification.KIND_NEW_LOGIN: 'login_alerts_enabled',
    # Security-critical alerts are always delivered.
    Notification.KIND_SECURITY: None,
    Notification.KIND_SUSPICIOUS: None,
}


def get_preferences(user) -> NotificationPreference:
    prefs, _ = NotificationPreference.objects.get_or_create(user=user)
    return prefs


def notify(user, kind: str, title: str, message: str, *, link: str = '', is_security: bool = False):
    """Create an in-app notification immediately (synchronous delivery)."""
    if user is None:
        return None
    preference_field = CATEGORY_BY_KIND.get(kind)
    if preference_field is not None:
        prefs = get_preferences(user)
        if not getattr(prefs, preference_field, True):
            return None
    notification = Notification.objects.create(
        user=user,
        kind=kind,
        title=title,
        message=message,
        link=link,
        is_security=is_security,
    )
    if is_security and getattr(user, 'email_verified', False) and user.email:
        # Security notifications also go to the verified email channel.
        try:
            send_mail(
                f'DigiLocker security alert: {title}',
                message,
                getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@digilocker.local'),
                [user.email],
                fail_silently=True,
            )
        except Exception:
            pass
    return notification


def device_digest(request) -> str:
    ua = request.META.get('HTTP_USER_AGENT', '') if request else ''
    lang = request.META.get('HTTP_ACCEPT_LANGUAGE', '') if request else ''
    raw = f'{ua}|{lang}'.strip('|') or 'unknown-device'
    return hashlib.sha256(raw.encode()).hexdigest()


def handle_successful_login(request, user):
    """Alert the user when signing in from a new or unrecognized device."""
    digest = device_digest(request)
    device, created = KnownDevice.objects.get_or_create(user=user, digest=digest)
    if not created:
        device.save(update_fields=['last_seen'])
    else:
        notify(
            user,
            Notification.KIND_NEW_LOGIN,
            'New sign-in detected',
            'Your account was accessed from a new device or browser. If this was not you, change your password immediately.',
            link=reverse('accounts:profile'),
            is_security=True,
        )
    return device, created


def handle_failed_login(request, identifier: str, threshold: int = 5, window_minutes: int = 15):
    """Detect repeated failed sign-in attempts and alert the relevant account and admins."""
    if not identifier:
        return False
    normalized = identifier.strip().lower()
    if not normalized:
        return False
    cache_key = f'suspicious-login-alert:{normalized}'
    now = timezone.now()
    window_start = now - timedelta(minutes=window_minutes)
    from apps.audit.models import AuditEvent

    recent = AuditEvent.objects.filter(action='auth.login.failed', created_at__gte=window_start)
    count = 0
    for event in recent.only('metadata'):
        attempted = str(event.metadata.get('username', '')).strip().lower()
        if attempted == normalized:
            count += 1
    if count < threshold:
        return False
    # Alert at most once per window per identifier.
    if not cache.add(cache_key, 1, window_minutes * 60):
        return False

    from django.contrib.auth import get_user_model
    User = get_user_model()
    target = User.objects.filter(Q(username__iexact=identifier.strip()) | Q(email__iexact=identifier.strip())).first()
    notified = []
    if target is not None:
        notify(
            target,
            Notification.KIND_SUSPICIOUS,
            'Suspicious sign-in activity',
            'Multiple failed sign-in attempts were detected for your account. If this was not you, change your password and review recent activity.',
            link=reverse('accounts:password_change'),
            is_security=True,
        )
        notified.append(target.pk)
    for admin in User.objects.filter(is_staff=True, is_active=True).exclude(pk__in=notified):
        notify(
            admin,
            Notification.KIND_SUSPICIOUS,
            'Suspicious sign-in activity',
            'Multiple failed sign-in attempts were detected for a DigiLocker account. Review the audit log for details.',
            link=reverse('audit:index'),
            is_security=True,
        )
    return True


def send_due_expiry_reminders(user) -> int:
    """Create expiry reminders for active temporary grants due within 24 hours."""
    if not user or not user.is_authenticated:
        return 0
    from apps.temporary_access.models import TemporaryAccess

    now = timezone.now()
    horizon = now + timedelta(hours=24)
    grants = TemporaryAccess.objects.filter(
        recipient=user,
        revoked_at__isnull=True,
        reminder_sent_at__isnull=True,
        expires_at__gt=now,
        expires_at__lte=horizon,
    ).filter(Q(one_time=False) | Q(used_at__isnull=True))
    count = 0
    for grant in grants:
        target_label = 'a document' if grant.document_id else 'a locker'
        notification = notify(
            user,
            Notification.KIND_EXPIRY_REMINDER,
            'Temporary access expiring soon',
            f'Your temporary access to {target_label} expires at {timezone.localtime(grant.expires_at):%Y-%m-%d %H:%M}.',
            link=reverse('notifications:index'),
        )
        TemporaryAccess.objects.filter(pk=grant.pk, reminder_sent_at__isnull=True).update(reminder_sent_at=now)
        if notification is not None:
            count += 1
    return count
