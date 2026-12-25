from datetime import timedelta

import pytest
from cryptography.fernet import Fernet
from django.contrib.auth import get_user_model
from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.utils import timezone

from apps.audit.models import AuditEvent
from apps.documents.models import Document
from apps.lockers.models import Locker
from apps.notifications.models import KnownDevice, Notification, NotificationPreference
from apps.sharing.models import Share
from apps.temporary_access.models import TemporaryAccess

User = get_user_model()


@pytest.fixture
def fernet_key(settings):
    settings.FILE_ENCRYPTION_KEY = Fernet.generate_key().decode()


@pytest.fixture
def locmem(settings):
    settings.EMAIL_BACKEND = 'django.core.mail.backends.locmem.EmailBackend'


def make_user(name, verified=True, **extra):
    return User.objects.create_user(
        username=name, email=f'{name}@example.com', password='StrongPass123!',
        email_verified=verified, **extra,
    )


def upload_doc(client, owner, content=b'private content'):
    locker = Locker.objects.create(owner=owner, name='Docs')
    client.force_login(owner)
    res = client.post(reverse('documents:upload'), {
        'locker': locker.pk,
        'file': SimpleUploadedFile('secret.txt', content, content_type='text/plain'),
    })
    assert res.status_code == 302
    return locker, Document.objects.get(owner=owner)


@pytest.mark.django_db
def test_share_creates_immediate_recipient_notification(client):
    owner, recipient = make_user('owner'), make_user('recipient')
    _locker, doc = upload_doc(client, owner)
    client.post(reverse('sharing:create'), {
        'document': doc.pk, 'recipient_email': recipient.email, 'permission': 'download',
    })
    n = Notification.objects.get(user=recipient, kind=Notification.KIND_SHARE)
    assert n.is_read is False
    assert n.is_security is False
    assert 'shared with you' in n.message.lower()
    assert 'private content' not in n.message
    assert n.link == reverse('sharing:index')


@pytest.mark.django_db
def test_download_notifies_owner_but_not_for_own_download(client, fernet_key):
    owner, recipient = make_user('owner'), make_user('recipient')
    _locker, doc = upload_doc(client, owner)
    client.post(reverse('sharing:create'), {
        'document': doc.pk, 'recipient_email': recipient.email, 'permission': 'download',
    })
    # owner downloads own file -> no activity notification
    assert client.get(reverse('documents:download', args=[doc.pk])).status_code == 200
    assert not Notification.objects.filter(user=owner, kind=Notification.KIND_DOCUMENT_ACTIVITY).exists()
    # recipient downloads -> owner notified immediately
    client.force_login(recipient)
    assert client.get(reverse('documents:download', args=[doc.pk])).status_code == 200
    n = Notification.objects.get(user=owner, kind=Notification.KIND_DOCUMENT_ACTIVITY)
    assert 'downloaded' in n.title.lower()


@pytest.mark.django_db
def test_temporary_access_notifications_and_expiry_reminder(client):
    owner, recipient = make_user('owner'), make_user('recipient')
    _locker, doc = upload_doc(client, owner)
    client.post(reverse('temporary_access:create'), {
        'document': doc.pk, 'recipient_email': recipient.email, 'permission': 'download', 'duration': '1h',
    })
    grant = TemporaryAccess.objects.get(owner=owner)
    assert Notification.objects.filter(user=recipient, kind=Notification.KIND_TEMP_ACCESS).exists()
    # notification list triggers the pre-expiry reminder once
    client.force_login(recipient)
    res = client.get(reverse('notifications:index'))
    assert res.status_code == 200
    reminders = Notification.objects.filter(user=recipient, kind=Notification.KIND_EXPIRY_REMINDER)
    assert reminders.count() == 1
    grant.refresh_from_db()
    assert grant.reminder_sent_at is not None
    client.get(reverse('notifications:index'))
    assert reminders.count() == 1
    # revoking notifies the recipient
    client.force_login(owner)
    client.post(reverse('temporary_access:revoke', args=[grant.pk]))
    revoke_note = Notification.objects.filter(user=recipient, kind=Notification.KIND_TEMP_ACCESS).order_by('-created_at').first()
    assert 'revoked' in revoke_note.title.lower()


@pytest.mark.django_db
def test_new_device_login_alert_and_email(client, locmem):
    user = make_user('alice')
    res = client.post(reverse('accounts:login'), {'username': 'alice', 'password': 'StrongPass123!'}, HTTP_USER_AGENT='BrowserA')
    assert res.status_code == 302
    assert KnownDevice.objects.filter(user=user).count() == 1
    notes = Notification.objects.filter(user=user, kind=Notification.KIND_NEW_LOGIN)
    assert notes.count() == 1
    assert notes.first().is_security is True
    assert any('security alert' in m.subject.lower() for m in mail.outbox)
    # logout and sign in again from the same browser -> no new alert
    client.post(reverse('accounts:logout'))
    res = client.post(reverse('accounts:login'), {'username': 'alice', 'password': 'StrongPass123!'}, HTTP_USER_AGENT='BrowserA')
    assert res.status_code == 302
    assert notes.count() == 1
    # login from a new browser -> new alert
    client.post(reverse('accounts:logout'))
    res = client.post(reverse('accounts:login'), {'username': 'alice', 'password': 'StrongPass123!'}, HTTP_USER_AGENT='BrowserB')
    assert res.status_code == 302
    assert notes.count() == 2
    assert KnownDevice.objects.filter(user=user).count() == 2


@pytest.mark.django_db
def test_password_change_and_mfa_disable_are_security_alerts(client, locmem):
    user = make_user('alice')
    client.force_login(user)
    res = client.post(reverse('accounts:password_change'), {
        'old_password': 'StrongPass123!', 'new_password1': 'NewStrongPass456!', 'new_password2': 'NewStrongPass456!',
    })
    assert res.status_code == 302
    n = Notification.objects.get(user=user, kind=Notification.KIND_SECURITY, title='Password changed')
    assert n.is_security is True
    assert any('security alert' in m.subject.lower() for m in mail.outbox)
    # MFA disable also alerts
    user.mfa_enabled = True
    user.mfa_secret = 'SECRET'
    user.save(update_fields=['mfa_enabled', 'mfa_secret'])
    res = client.post(reverse('accounts:mfa_disable'), {'password': 'NewStrongPass456!'})
    assert res.status_code == 302
    assert Notification.objects.filter(user=user, title='Two-factor authentication disabled').exists()


@pytest.mark.django_db
def test_repeated_failed_logins_trigger_suspicious_alert_and_admin(client, locmem):
    target = make_user('alice')
    admin = make_user('admin', is_staff=True)
    for _ in range(5):
        res = client.post(reverse('accounts:login'), {'username': 'alice', 'password': 'wrong-password'})
        assert res.status_code == 200
    assert AuditEvent.objects.filter(action='auth.login.failed').count() == 5
    user_note = Notification.objects.get(user=target, kind=Notification.KIND_SUSPICIOUS)
    assert user_note.is_security is True
    assert Notification.objects.filter(user=admin, kind=Notification.KIND_SUSPICIOUS).exists()
    # further failures in the same window do not spam alerts
    client.post(reverse('accounts:login'), {'username': 'alice', 'password': 'wrong-password'})
    assert Notification.objects.filter(user=target, kind=Notification.KIND_SUSPICIOUS).count() == 1


@pytest.mark.django_db
def test_notification_isolation_and_mark_read(client):
    alice, bob = make_user('alice'), make_user('bob')
    note_a = Notification.objects.create(user=alice, kind='security', title='A note', message='For Alice')
    note_b = Notification.objects.create(user=bob, kind='security', title='B note', message='For Bob')
    client.force_login(alice)
    res = client.get(reverse('notifications:index'))
    assert b'A note' in res.content
    assert b'B note' not in res.content
    # bob's notification cannot be opened by alice
    res = client.post(reverse('notifications:open', args=[note_b.pk]))
    assert res.status_code == 404
    note_b.refresh_from_db()
    assert note_b.is_read is False
    # alice's notification opens, marks read, and redirects to its safe link
    note_a.link = reverse('dashboard:index')
    note_a.save(update_fields=['link'])
    res = client.post(reverse('notifications:open', args=[note_a.pk]))
    assert res.status_code == 302
    assert res.url == reverse('dashboard:index')
    note_a.refresh_from_db()
    assert note_a.is_read is True
    # mark all read only affects alice
    Notification.objects.create(user=alice, kind='security', title='Second', message='x')
    assert client.post(reverse('notifications:mark_all_read')).status_code == 302
    assert not Notification.objects.filter(user=alice, is_read=False).exists()
    assert Notification.objects.filter(user=bob, is_read=False).exists()


@pytest.mark.django_db
def test_external_notification_link_not_redirected(client):
    user = make_user('alice')
    note = Notification.objects.create(user=user, kind='security', title='X', message='Y', link='https://evil.example/phish')
    client.force_login(user)
    res = client.post(reverse('notifications:open', args=[note.pk]))
    assert res.status_code == 302
    assert res.url == reverse('notifications:index')


@pytest.mark.django_db
def test_preferences_suppress_non_essential_but_not_security_alerts(client):
    owner, recipient = make_user('owner'), make_user('recipient')
    _locker, doc = upload_doc(client, owner)
    prefs = NotificationPreference.objects.create(
        user=recipient, shares_enabled=False, document_activity_enabled=False,
        expiry_reminders_enabled=False, login_alerts_enabled=False,
    )
    # share notification suppressed
    client.post(reverse('sharing:create'), {
        'document': doc.pk, 'recipient_email': recipient.email, 'permission': 'download',
    })
    assert not Notification.objects.filter(user=recipient, kind=Notification.KIND_SHARE).exists()
    # expired-soon temp grant: no reminder created, but marked as processed
    grant = TemporaryAccess.objects.create(
        owner=owner, recipient=recipient, document=doc, permission='view',
        expires_at=timezone.now() + timedelta(hours=2),
    )
    client.force_login(recipient)
    client.get(reverse('notifications:index'))
    grant.refresh_from_db()
    assert grant.reminder_sent_at is not None
    assert not Notification.objects.filter(user=recipient, kind=Notification.KIND_EXPIRY_REMINDER).exists()
    # new login alert suppressed by preference
    client.post(reverse('accounts:logout'))
    client.post(reverse('accounts:login'), {'username': 'recipient', 'password': 'StrongPass123!'}, HTTP_USER_AGENT='PrefBrowser')
    assert not Notification.objects.filter(user=recipient, kind=Notification.KIND_NEW_LOGIN).exists()
    # security-critical alert still delivered regardless of preferences
    client.post(reverse('accounts:password_change'), {
        'old_password': 'StrongPass123!', 'new_password1': 'NewStrongPass456!', 'new_password2': 'NewStrongPass456!',
    })
    assert Notification.objects.filter(user=recipient, kind=Notification.KIND_SECURITY).exists()


@pytest.mark.django_db
def test_document_activity_preference_suppresses_owner_download_alert(client, fernet_key):
    owner, recipient = make_user('owner'), make_user('recipient')
    _locker, doc = upload_doc(client, owner)
    NotificationPreference.objects.create(user=owner, document_activity_enabled=False)
    client.post(reverse('sharing:create'), {
        'document': doc.pk, 'recipient_email': recipient.email, 'permission': 'download',
    })
    client.force_login(recipient)
    assert client.get(reverse('documents:download', args=[doc.pk])).status_code == 200
    assert not Notification.objects.filter(user=owner, kind=Notification.KIND_DOCUMENT_ACTIVITY).exists()


@pytest.mark.django_db
def test_notification_pages_require_login_and_preferences_save(client):
    res = client.get(reverse('notifications:index'))
    assert res.status_code == 302
    user = make_user('alice')
    client.force_login(user)
    res = client.post(reverse('notifications:preferences'), {})
    assert res.status_code == 302
    prefs = NotificationPreference.objects.get(user=user)
    assert prefs.shares_enabled is False
    assert prefs.document_activity_enabled is False
    assert prefs.expiry_reminders_enabled is False
    assert prefs.login_alerts_enabled is False
