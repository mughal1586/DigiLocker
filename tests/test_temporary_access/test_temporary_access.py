from datetime import timedelta

import pytest
from cryptography.fernet import Fernet
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.utils import timezone

from apps.audit.models import AuditEvent
from apps.documents.models import Document
from apps.lockers.models import Locker
from apps.sharing.models import user_can_access_document, user_can_access_locker
from apps.temporary_access.models import TemporaryAccess

User = get_user_model()


@pytest.fixture
def fernet_key(settings):
    settings.FILE_ENCRYPTION_KEY = Fernet.generate_key().decode()


def make_users():
    owner = User.objects.create_user(username='owner', email='owner@example.com', password='StrongPass123!', email_verified=True)
    recipient = User.objects.create_user(username='rec', email='rec@example.com', password='StrongPass123!', email_verified=True)
    stranger = User.objects.create_user(username='stranger', email='stranger@example.com', password='StrongPass123!', email_verified=True)
    return owner, recipient, stranger


def upload_doc(client, owner, content=b'top secret'):
    locker = Locker.objects.create(owner=owner, name='IDs')
    client.force_login(owner)
    res = client.post(reverse('documents:upload'), {
        'locker': locker.pk,
        'file': SimpleUploadedFile('doc.txt', content, content_type='text/plain'),
    })
    assert res.status_code == 302
    return locker, Document.objects.get(owner=owner)


@pytest.mark.django_db
def test_grant_duration_and_recipient_download(client, fernet_key):
    owner, recipient, _ = make_users()
    locker, doc = upload_doc(client, owner)
    res = client.post(reverse('temporary_access:create'), {
        'document': doc.pk, 'recipient_email': recipient.email,
        'permission': 'download', 'duration': '1h',
    })
    assert res.status_code == 302
    grant = TemporaryAccess.objects.get(owner=owner)
    assert grant.is_active
    delta = grant.expires_at - timezone.now()
    assert timedelta(minutes=55) < delta <= timedelta(hours=1)
    assert user_can_access_document(recipient, doc, need='download')
    client.force_login(recipient)
    res = client.get(reverse('documents:download', args=[doc.pk]))
    assert res.status_code == 200
    assert res.content == b'top secret'
    # still active after a regular (non-one-time) download
    grant.refresh_from_db()
    assert grant.is_active


@pytest.mark.django_db
def test_view_only_grant_cannot_download(client, fernet_key):
    owner, recipient, _ = make_users()
    locker, doc = upload_doc(client, owner)
    client.post(reverse('temporary_access:create'), {
        'document': doc.pk, 'recipient_email': recipient.email,
        'permission': 'view', 'duration': '24h',
    })
    client.force_login(recipient)
    res = client.get(reverse('documents:download', args=[doc.pk]))
    assert res.status_code == 404


@pytest.mark.django_db
def test_expired_grant_denied_with_clear_message(client, fernet_key):
    owner, recipient, _ = make_users()
    locker, doc = upload_doc(client, owner)
    TemporaryAccess.objects.create(
        owner=owner, recipient=recipient, document=doc,
        permission='download', expires_at=timezone.now() - timedelta(minutes=1),
    )
    client.force_login(recipient)
    res = client.get(reverse('documents:download', args=[doc.pk]))
    assert res.status_code == 403
    assert b'expired' in res.content.lower()
    # owner sees expiry status
    client.force_login(owner)
    res = client.get(reverse('temporary_access:index'))
    assert res.status_code == 200
    assert b'Expired' in res.content


@pytest.mark.django_db
def test_revoked_grant_denied_immediately(client, fernet_key):
    owner, recipient, stranger = make_users()
    locker, doc = upload_doc(client, owner)
    client.post(reverse('temporary_access:create'), {
        'document': doc.pk, 'recipient_email': recipient.email,
        'permission': 'download', 'duration': '7d',
    })
    grant = TemporaryAccess.objects.get(owner=owner)
    # stranger cannot revoke
    client.force_login(stranger)
    res = client.post(reverse('temporary_access:revoke', args=[grant.pk]))
    assert res.status_code == 404
    grant.refresh_from_db()
    assert grant.revoked_at is None
    # owner revokes
    client.force_login(owner)
    res = client.post(reverse('temporary_access:revoke', args=[grant.pk]))
    assert res.status_code == 302
    grant.refresh_from_db()
    assert grant.revoked_at is not None
    client.force_login(recipient)
    res = client.get(reverse('documents:download', args=[doc.pk]))
    assert res.status_code == 403
    assert b'revoked' in res.content.lower()


@pytest.mark.django_db
def test_one_time_grant_invalidated_after_use(client, fernet_key):
    owner, recipient, _ = make_users()
    locker, doc = upload_doc(client, owner)
    client.post(reverse('temporary_access:create'), {
        'document': doc.pk, 'recipient_email': recipient.email,
        'permission': 'download', 'duration': '24h', 'one_time': 'on',
    })
    grant = TemporaryAccess.objects.get(owner=owner)
    assert grant.one_time is True
    client.force_login(recipient)
    assert client.get(reverse('documents:download', args=[doc.pk])).status_code == 200
    grant.refresh_from_db()
    assert grant.used_at is not None
    assert grant.status == 'used'
    res = client.get(reverse('documents:download', args=[doc.pk]))
    assert res.status_code == 403
    assert b'already been used' in res.content.lower()
    assert AuditEvent.objects.filter(action='temp_access.use').count() == 1
    assert AuditEvent.objects.filter(action='temp_access.create').count() == 1


@pytest.mark.django_db
def test_create_validation_unverified_self_and_past(client, fernet_key):
    owner, recipient, _ = make_users()
    locker, doc = upload_doc(client, owner)
    User.objects.create_user(username='unv', email='unv@example.com', password='StrongPass123!')
    client.force_login(owner)
    # unverified recipient
    res = client.post(reverse('temporary_access:create'), {
        'document': doc.pk, 'recipient_email': 'unv@example.com', 'permission': 'view', 'duration': '1h',
    })
    assert res.status_code == 200
    assert not TemporaryAccess.objects.exists()
    # self
    res = client.post(reverse('temporary_access:create'), {
        'document': doc.pk, 'recipient_email': owner.email, 'permission': 'view', 'duration': '1h',
    })
    assert res.status_code == 200
    assert not TemporaryAccess.objects.exists()
    # past custom expiry (local time for datetime-local field)
    past = timezone.localtime(timezone.now() - timedelta(hours=1)).strftime('%Y-%m-%dT%H:%M')
    res = client.post(reverse('temporary_access:create'), {
        'document': doc.pk, 'recipient_email': recipient.email, 'permission': 'view',
        'duration': 'custom', 'custom_expires_at': past,
    })
    assert res.status_code == 200
    assert not TemporaryAccess.objects.exists()


@pytest.mark.django_db
def test_locker_grant_allows_locker_access(client):
    owner, recipient, stranger = make_users()
    locker = Locker.objects.create(owner=owner, name='Property')
    grant = TemporaryAccess.objects.create(
        owner=owner, recipient=recipient, locker=locker,
        permission='view', expires_at=timezone.now() + timedelta(hours=2),
    )
    assert user_can_access_locker(recipient, locker) is True
    assert user_can_access_locker(stranger, locker) is False
    assert user_can_access_locker(owner, locker) is True
    grant.used_at = timezone.now()
    grant.one_time = True
    grant.save()
    assert user_can_access_locker(recipient, locker) is False


@pytest.mark.django_db
def test_temp_access_requires_login(client):
    res = client.get(reverse('temporary_access:index'))
    assert res.status_code == 302
    assert reverse('accounts:login') in res.url
