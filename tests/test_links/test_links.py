from datetime import timedelta

import pytest
from cryptography.fernet import Fernet
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.utils import timezone

from apps.documents.models import Document
from apps.links.models import SecureLink
from apps.lockers.models import Locker

User = get_user_model()


@pytest.fixture
def fernet_key(settings):
    settings.FILE_ENCRYPTION_KEY = Fernet.generate_key().decode()


def make_owner():
    return User.objects.create_user(username='owner', email='owner@example.com', password='StrongPass123!', email_verified=True)


def upload_doc(client, owner, content=b'secret data'):
    locker = Locker.objects.create(owner=owner, name='IDs')
    client.force_login(owner)
    res = client.post(reverse('documents:upload'), {
        'locker': locker.pk,
        'file': SimpleUploadedFile('doc.txt', content, content_type='text/plain'),
    })
    assert res.status_code == 302
    return Document.objects.get(owner=owner)


def future(minutes=60):
    return timezone.localtime(timezone.now() + timedelta(minutes=minutes)).strftime('%Y-%m-%dT%H:%M')


@pytest.mark.django_db
def test_create_and_use_secure_link(client, fernet_key):
    owner = make_owner()
    doc = upload_doc(client, owner)
    res = client.post(reverse('links:create'), {
        'document': doc.pk, 'expires_at': future(), 'max_uses': 2,
    })
    assert res.status_code == 302
    link = SecureLink.objects.get(owner=owner)
    assert link.is_active
    assert len(link.token) >= 32
    # anonymous visitor can download once
    client.logout()
    res = client.get(reverse('public_links:public_link', args=[link.token]))
    assert res.status_code == 200
    res = client.get(reverse('public_links:public_download', args=[link.token]))
    assert res.status_code == 200
    assert res.content == b'secret data'
    link.refresh_from_db()
    assert link.used_count == 1


@pytest.mark.django_db
def test_link_max_uses_enforced(client, fernet_key):
    owner = make_owner()
    doc = upload_doc(client, owner)
    client.post(reverse('links:create'), {'document': doc.pk, 'expires_at': future(), 'max_uses': 1})
    link = SecureLink.objects.get(owner=owner)
    client.logout()
    assert client.get(reverse('public_links:public_download', args=[link.token])).status_code == 200
    res = client.get(reverse('public_links:public_download', args=[link.token]))
    assert res.status_code == 404
    res = client.get(reverse('public_links:public_link', args=[link.token]))
    assert res.status_code == 404


@pytest.mark.django_db
def test_revoked_and_expired_links_denied(client, fernet_key):
    owner = make_owner()
    doc = upload_doc(client, owner)
    client.post(reverse('links:create'), {'document': doc.pk, 'expires_at': future(), 'max_uses': 5})
    link = SecureLink.objects.get(owner=owner)
    client.post(reverse('links:revoke', args=[link.pk]))
    client.logout()
    assert client.get(reverse('public_links:public_download', args=[link.token])).status_code == 404
    # expired link
    owner2 = User.objects.create_user(username='owner2', email='o2@example.com', password='StrongPass123!', email_verified=True)
    doc2 = upload_doc(client, owner2, b'other')
    expired = SecureLink.objects.create(owner=owner2, document=doc2, expires_at=timezone.now() - timedelta(minutes=1))
    client.logout()
    assert client.get(reverse('public_links:public_download', args=[expired.token])).status_code == 404


@pytest.mark.django_db
def test_password_protected_link(client, fernet_key):
    owner = make_owner()
    doc = upload_doc(client, owner)
    client.post(reverse('links:create'), {
        'document': doc.pk, 'expires_at': future(), 'max_uses': 3, 'password': 'LinkPass123!',
    })
    link = SecureLink.objects.get(owner=owner)
    assert link.has_password
    client.logout()
    res = client.get(reverse('public_links:public_download', args=[link.token]))
    assert res.status_code == 302  # redirected to password prompt
    res = client.post(reverse('public_links:public_link', args=[link.token]), {'password': 'wrong'})
    assert res.status_code == 200
    assert b'Incorrect password' in res.content
    res = client.post(reverse('public_links:public_link', args=[link.token]), {'password': 'LinkPass123!'})
    assert res.status_code == 302
    res = client.get(reverse('public_links:public_download', args=[link.token]))
    assert res.status_code == 200
    assert res.content == b'secret data'


@pytest.mark.django_db
def test_stranger_cannot_manage_link(client, fernet_key):
    owner = make_owner()
    doc = upload_doc(client, owner)
    client.post(reverse('links:create'), {'document': doc.pk, 'expires_at': future(), 'max_uses': 2})
    link = SecureLink.objects.get(owner=owner)
    stranger = User.objects.create_user(username='stranger', email='s@example.com', password='StrongPass123!', email_verified=True)
    client.force_login(stranger)
    res = client.post(reverse('links:revoke', args=[link.pk]))
    assert res.status_code == 404
    assert client.get(reverse('links:index')).status_code == 200
    assert link.token.encode() not in client.get(reverse('links:index')).content
    link.refresh_from_db()
    assert link.revoked_at is None


@pytest.mark.django_db
def test_cannot_create_link_for_others_document(client, fernet_key):
    owner = make_owner()
    doc = upload_doc(client, owner)
    stranger = User.objects.create_user(username='stranger', email='s@example.com', password='StrongPass123!', email_verified=True)
    client.force_login(stranger)
    res = client.post(reverse('links:create'), {'document': doc.pk, 'expires_at': future(), 'max_uses': 2})
    assert res.status_code == 200
    assert not SecureLink.objects.exists()


@pytest.mark.django_db
def test_password_link_rate_limited_after_failed_attempts(client, fernet_key):
    from django.core.cache import cache
    from apps.audit.models import AuditEvent
    cache.clear()
    owner = make_owner()
    doc = upload_doc(client, owner)
    client.post(reverse('links:create'), {
        'document': doc.pk, 'expires_at': future(), 'max_uses': 5, 'password': 'LinkPass123!',
    })
    link = SecureLink.objects.get(owner=owner)
    client.logout()
    for i in range(5):
        res = client.post(reverse('public_links:public_link', args=[link.token]), {'password': f'wrong{i}'})
        assert res.status_code == 200
        assert cache.get(f'link_pw_fail:{link.token}:127.0.0.1') == i + 1
    # even the correct password is blocked during the throttle window
    res = client.post(reverse('public_links:public_link', args=[link.token]), {'password': 'LinkPass123!'})
    assert res.status_code == 429
    assert b'Too many failed attempts' in res.content
    assert AuditEvent.objects.filter(action='link.password_throttled').exists()
    # download still denied
    res = client.get(reverse('public_links:public_download', args=[link.token]))
    assert res.status_code == 302


@pytest.mark.django_db
def test_link_download_detects_tampered_stored_document(client, fernet_key):
    from apps.audit.models import AuditEvent
    from apps.documents.services import encrypt_bytes
    owner = make_owner()
    doc = upload_doc(client, owner)
    client.post(reverse('links:create'), {'document': doc.pk, 'expires_at': future(), 'max_uses': 3})
    link = SecureLink.objects.get(owner=owner)
    # Replace encrypted content with valid ciphertext of different plaintext.
    with doc.stored_file.open('wb') as fh:
        fh.write(encrypt_bytes(b'tampered content'))
    client.logout()
    res = client.get(reverse('public_links:public_download', args=[link.token]))
    assert res.status_code == 404
    assert AuditEvent.objects.filter(action='document.integrity_failed').exists()
