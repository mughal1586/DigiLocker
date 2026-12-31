from datetime import timedelta

import pyotp
import pytest
from cryptography.fernet import Fernet
from django.contrib.auth import get_user_model
from django.core.cache import cache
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
    return User.objects.create_user(
        username='owner', email='owner@example.com', password='StrongPass123!', email_verified=True,
    )


def upload_doc(client, owner, content=b'secret data', name='batch1-doc.txt'):
    locker = Locker.objects.create(owner=owner, name='IDs')
    client.force_login(owner)
    res = client.post(reverse('documents:upload'), {
        'locker': locker.pk,
        'file': SimpleUploadedFile(name, content, content_type='text/plain'),
    })
    assert res.status_code == 302
    return Document.objects.get(owner=owner, original_name=name)


def future(minutes=60):
    return timezone.localtime(timezone.now() + timedelta(minutes=minutes)).strftime('%Y-%m-%dT%H:%M')


@pytest.mark.django_db
def test_mfa_verify_page_renders_form_and_reports_invalid_code(client):
    cache.clear()
    secret = pyotp.random_base32()
    user = User.objects.create_user(
        username='mfauser', email='mfa@example.com', password='StrongPass123!', email_verified=True,
        mfa_enabled=True, mfa_secret=secret,
    )
    res = client.post(reverse('accounts:login'), {'username': 'mfauser', 'password': 'StrongPass123!'})
    assert res.url == reverse('accounts:mfa_verify')
    page = client.get(reverse('accounts:mfa_verify'))
    assert page.status_code == 200
    assert b'id="id_code"' in page.content
    assert b'Verify &amp; sign in' in page.content
    wrong = next(c for c in ('000000', '111111', '222222', '333333') if not pyotp.TOTP(secret).verify(c, valid_window=1))
    bad = client.post(reverse('accounts:mfa_verify'), {'code': wrong})
    assert bad.status_code == 200
    assert b'Invalid authentication code' in bad.content
    good = client.post(reverse('accounts:mfa_verify'), {'code': pyotp.TOTP(secret).now()})
    assert good.status_code == 302
    assert client.get(reverse('dashboard:index')).status_code == 200
    cache.clear()


@pytest.mark.django_db
def test_public_link_page_renders_document_and_download_action(client, fernet_key):
    owner = make_owner()
    doc = upload_doc(client, owner)
    client.post(reverse('links:create'), {
        'document': doc.pk, 'expires_at': future(), 'max_uses': 2,
    })
    link = SecureLink.objects.get(owner=owner)
    client.logout()
    res = client.get(reverse('public_links:public_link', args=[link.token]))
    assert res.status_code == 200
    html = res.content.decode()
    assert doc.original_name in html
    assert f'href="{reverse("public_links:public_download", args=[link.token])}"' in html
    assert client.get(reverse('public_links:public_download', args=[link.token])).content == b'secret data'


@pytest.mark.django_db
def test_password_protected_public_link_renders_prompt_and_document(client, fernet_key):
    owner = make_owner()
    doc = upload_doc(client, owner)
    client.post(reverse('links:create'), {
        'document': doc.pk, 'expires_at': future(), 'max_uses': 3, 'password': 'LinkPass123!',
    })
    link = SecureLink.objects.get(owner=owner)
    client.logout()
    prompt = client.get(reverse('public_links:public_link', args=[link.token]))
    assert prompt.status_code == 200
    assert b'name="password"' in prompt.content
    assert doc.original_name.encode() not in prompt.content
    wrong = client.post(reverse('public_links:public_link', args=[link.token]), {'password': 'wrong'})
    assert wrong.status_code == 200
    assert b'Incorrect password' in wrong.content
    assert doc.original_name.encode() not in wrong.content
    ok = client.post(reverse('public_links:public_link', args=[link.token]), {'password': 'LinkPass123!'})
    assert ok.status_code == 302
    page = client.get(reverse('public_links:public_link', args=[link.token]))
    assert page.status_code == 200
    assert doc.original_name.encode() in page.content
    assert client.get(reverse('public_links:public_download', args=[link.token])).content == b'secret data'


@pytest.mark.django_db
def test_public_denial_page_renders_contextual_reasons(client, fernet_key):
    owner = make_owner()
    doc = upload_doc(client, owner)
    client.post(reverse('links:create'), {
        'document': doc.pk, 'expires_at': future(), 'max_uses': 1,
    })
    link = SecureLink.objects.get(owner=owner)
    client.logout()

    invalid_url = reverse('public_links:public_link', args=['no-such-token-value'])
    res = client.get(invalid_url)
    assert res.status_code == 404
    assert b'This link is invalid or no longer exists.' in res.content
    assert b'Link unavailable' in res.content

    # Revoked link
    revoked = SecureLink.objects.create(owner=owner, document=doc, expires_at=timezone.now() + timedelta(hours=1), revoked_at=timezone.now())
    res = client.get(reverse('public_links:public_link', args=[revoked.token]))
    assert res.status_code == 404
    assert b'This link has been revoked.' in res.content
    assert client.get(reverse('public_links:public_download', args=[revoked.token])).status_code == 404

    # Expired link
    expired = SecureLink.objects.create(owner=owner, document=doc, expires_at=timezone.now() - timedelta(minutes=5))
    res = client.get(reverse('public_links:public_link', args=[expired.token]))
    assert res.status_code == 404
    assert b'This link has expired.' in res.content
    assert client.get(reverse('public_links:public_download', args=[expired.token])).status_code == 404

    # Exhausted link (max uses reached)
    assert client.get(reverse('public_links:public_download', args=[link.token])).status_code == 200
    res = client.get(reverse('public_links:public_link', args=[link.token]))
    assert res.status_code == 404
    assert b'This link has reached its maximum number of uses.' in res.content

    # Unavailable document (soft-deleted)
    doc.deleted_at = timezone.now()
    doc.save(update_fields=['deleted_at'])
    unavailable = SecureLink.objects.create(owner=owner, document=doc, expires_at=timezone.now() + timedelta(hours=1))
    res = client.get(reverse('public_links:public_link', args=[unavailable.token]))
    assert res.status_code == 404
    assert b'The document is no longer available.' in res.content
    assert client.get(reverse('public_links:public_download', args=[unavailable.token])).status_code == 404
    assert doc.original_name.encode() not in res.content
