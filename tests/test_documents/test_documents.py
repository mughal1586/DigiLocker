import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.core.files.uploadedfile import SimpleUploadedFile
from cryptography.fernet import Fernet

from apps.lockers.models import Locker
from apps.documents.models import Document

User = get_user_model()


@pytest.fixture
def fernet_key(settings):
    key = Fernet.generate_key().decode()
    settings.FILE_ENCRYPTION_KEY = key
    return key


@pytest.mark.django_db
def test_upload_encrypts_file_and_download_decrypts(client, fernet_key):
    user = User.objects.create_user(username='alice', email='a@example.com', password='StrongPass123!', email_verified=True)
    locker = Locker.objects.create(owner=user, name='IDs')
    client.force_login(user)
    content = b'hello secret document'
    upload = SimpleUploadedFile('note.txt', content, content_type='text/plain')
    res = client.post(reverse('documents:upload'), {'locker': locker.pk, 'file': upload})
    assert res.status_code == 302
    doc = Document.objects.get(owner=user, locker=locker)
    # stored bytes should not equal plaintext
    with doc.stored_file.open('rb') as fh:
        stored = fh.read()
    assert stored != content
    # download should return original bytes
    res = client.get(reverse('documents:download', args=[doc.pk]))
    assert res.status_code == 200
    assert res.content == content


@pytest.mark.django_db
def test_user_cannot_download_other_users_document(client, fernet_key):
    owner = User.objects.create_user(username='owner', email='o@example.com', password='StrongPass123!', email_verified=True)
    other = User.objects.create_user(username='other', email='x@example.com', password='StrongPass123!', email_verified=True)
    locker = Locker.objects.create(owner=owner, name='IDs')
    doc = Document.objects.create(owner=owner, locker=locker, original_name='x.txt', content_type='text/plain', size_bytes=1, sha256='0'*64, is_encrypted=False)
    doc.stored_file.save('x.bin', SimpleUploadedFile('x.bin', b'x'), save=True)
    client.force_login(other)
    res = client.get(reverse('documents:download', args=[doc.pk]))
    assert res.status_code == 404
