import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.core.files.uploadedfile import SimpleUploadedFile
from cryptography.fernet import Fernet

from apps.lockers.models import Locker
from apps.documents.models import Document
from apps.sharing.models import Share

User = get_user_model()


@pytest.fixture
def fernet_key(settings):
    settings.FILE_ENCRYPTION_KEY = Fernet.generate_key().decode()


def make_users():
    owner = User.objects.create_user(username='owner', email='owner@example.com', password='StrongPass123!', email_verified=True)
    recipient = User.objects.create_user(username='rec', email='rec@example.com', password='StrongPass123!', email_verified=True)
    stranger = User.objects.create_user(username='stranger', email='stranger@example.com', password='StrongPass123!', email_verified=True)
    return owner, recipient, stranger


@pytest.mark.django_db
def test_create_share_and_recipient_can_download(client, fernet_key):
    owner, recipient, _ = make_users()
    locker = Locker.objects.create(owner=owner, name='IDs')
    upload = SimpleUploadedFile('doc.txt', b'secret', content_type='text/plain')
    client.force_login(owner)
    client.post(reverse('documents:upload'), {'locker': locker.pk, 'file': upload})
    doc = Document.objects.get(owner=owner)
    res = client.post(reverse('sharing:create'), {
        'document': doc.pk,
        'recipient_email': recipient.email,
        'permission': 'download',
    })
    assert res.status_code == 302
    assert Share.objects.filter(document=doc, recipient=recipient, permission='download').exists()
    # recipient can download
    client.force_login(recipient)
    res = client.get(reverse('documents:download', args=[doc.pk]))
    assert res.status_code == 200
    assert res.content == b'secret'


@pytest.mark.django_db
def test_view_only_cannot_download(client, fernet_key):
    owner, recipient, _ = make_users()
    locker = Locker.objects.create(owner=owner, name='IDs')
    upload = SimpleUploadedFile('doc.txt', b'secret', content_type='text/plain')
    client.force_login(owner)
    client.post(reverse('documents:upload'), {'locker': locker.pk, 'file': upload})
    doc = Document.objects.get(owner=owner)
    client.post(reverse('sharing:create'), {
        'document': doc.pk, 'recipient_email': recipient.email, 'permission': 'view',
    })
    client.force_login(recipient)
    res = client.get(reverse('documents:download', args=[doc.pk]))
    assert res.status_code == 404


@pytest.mark.django_db
def test_revoke_immediately_blocks_access(client, fernet_key):
    owner, recipient, _ = make_users()
    locker = Locker.objects.create(owner=owner, name='IDs')
    upload = SimpleUploadedFile('doc.txt', b'secret', content_type='text/plain')
    client.force_login(owner)
    client.post(reverse('documents:upload'), {'locker': locker.pk, 'file': upload})
    doc = Document.objects.get(owner=owner)
    client.post(reverse('sharing:create'), {
        'document': doc.pk, 'recipient_email': recipient.email, 'permission': 'download',
    })
    share = Share.objects.get()
    client.post(reverse('sharing:revoke', args=[share.pk]))
    client.force_login(recipient)
    res = client.get(reverse('documents:download', args=[doc.pk]))
    assert res.status_code == 404


@pytest.mark.django_db
def test_stranger_cannot_share_or_revoke(client):
    owner, recipient, stranger = make_users()
    locker = Locker.objects.create(owner=owner, name='IDs')
    client.force_login(owner)
    share = Share.objects.create(owner=owner, recipient=recipient, locker=locker)
    client.force_login(stranger)
    res = client.post(reverse('sharing:revoke', args=[share.pk]))
    assert res.status_code == 404
    share.refresh_from_db()
    assert share.revoked_at is None


@pytest.mark.django_db
def test_unverified_recipient_rejected(client):
    owner, _, _ = make_users()
    User.objects.create_user(username='unv', email='unverified@example.com', password='StrongPass123!')
    locker = Locker.objects.create(owner=owner, name='IDs')
    client.force_login(owner)
    res = client.post(reverse('sharing:create'), {
        'locker': locker.pk, 'recipient_email': 'unverified@example.com', 'permission': 'view',
    })
    assert res.status_code == 200
    assert not Share.objects.exists()
