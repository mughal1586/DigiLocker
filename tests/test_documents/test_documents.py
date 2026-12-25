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


def _upload(client, locker, name='note.txt', content=b'hello world', content_type='text/plain'):
    from django.core.files.uploadedfile import SimpleUploadedFile
    return client.post(reverse('documents:upload'), {
        'locker': locker.pk, 'file': SimpleUploadedFile(name, content, content_type=content_type),
    })


@pytest.mark.django_db
def test_upload_rejects_content_not_matching_extension(client, fernet_key):
    user = User.objects.create_user(username='alice', email='alice@example.com', password='StrongPass123!', email_verified=True)
    locker = Locker.objects.create(owner=user, name='Docs')
    client.force_login(user)
    # fake PDF
    res = client.post(reverse('documents:upload'), {
        'locker': locker.pk, 'file': SimpleUploadedFile('evil.pdf', b'not a real pdf', content_type='application/pdf'),
    })
    assert res.status_code == 200
    assert not Document.objects.exists()
    # binary content in txt
    res = client.post(reverse('documents:upload'), {
        'locker': locker.pk, 'file': SimpleUploadedFile('evil.txt', b'hello\x00world', content_type='text/plain'),
    })
    assert res.status_code == 200
    assert not Document.objects.exists()
    # valid text still accepted
    assert _upload(client, locker).status_code == 302
    assert Document.objects.count() == 1


@pytest.mark.django_db
def test_upload_fails_closed_when_encryption_not_configured(client, settings):
    settings.FILE_ENCRYPTION_KEY = ''
    user = User.objects.create_user(username='alice', email='alice@example.com', password='StrongPass123!', email_verified=True)
    locker = Locker.objects.create(owner=user, name='Docs')
    client.force_login(user)
    res = _upload(client, locker, 'secret.txt', b'should not be stored')
    assert res.status_code == 200
    assert not Document.objects.exists()
    from apps.audit.models import AuditEvent
    assert AuditEvent.objects.filter(action='document.encryption_failed').exists()


@pytest.mark.django_db
def test_preview_and_integrity_check(client, fernet_key):
    user = User.objects.create_user(username='alice', email='alice@example.com', password='StrongPass123!', email_verified=True)
    locker = Locker.objects.create(owner=user, name='Docs')
    client.force_login(user)
    assert _upload(client, locker, 'hello.txt', b'preview me').status_code == 302
    doc = Document.objects.get()
    res = client.get(reverse('documents:detail', args=[doc.pk]))
    assert res.status_code == 200
    res = client.get(reverse('documents:preview', args=[doc.pk]))
    assert res.status_code == 200
    assert res.content == b'preview me'
    assert res['Content-Disposition'].startswith('inline')
    assert res['X-Content-Type-Options'] == 'nosniff'
    # tamper with stored ciphertext -> integrity check fails and nothing leaks
    with doc.stored_file.open('rb') as fh:
        original = fh.read()
    with doc.stored_file.open('wb') as fh:
        fh.write(original[:-4] + b'AAAA')
    res = client.get(reverse('documents:download', args=[doc.pk]))
    assert res.status_code == 302
    res = client.get(reverse('documents:preview', args=[doc.pk]))
    assert res.status_code == 302
    from apps.audit.models import AuditEvent
    assert AuditEvent.objects.filter(action='document.integrity_failed').count() == 2
    assert AuditEvent.objects.filter(action='document.preview').count() == 1


@pytest.mark.django_db
def test_document_search_filters_and_soft_delete_restore(client, fernet_key):
    from datetime import timedelta
    from django.utils import timezone
    user = User.objects.create_user(username='alice', email='alice@example.com', password='StrongPass123!', email_verified=True)
    other = User.objects.create_user(username='bob', email='bob@example.com', password='StrongPass123!', email_verified=True)
    study = Locker.objects.create(owner=user, name='Study', category='education')
    work = Locker.objects.create(owner=user, name='Work', category='work')
    client.force_login(user)
    assert _upload(client, study, 'notes.txt', b'notes').status_code == 302
    assert _upload(client, work, 'report.pdf', b'%PDF-1.4 fake', content_type='application/pdf').status_code == 302
    # search by name
    res = client.get(reverse('documents:index'), {'q': 'notes'})
    assert b'notes.txt' in res.content
    assert b'report.pdf' not in res.content
    # file type filter
    res = client.get(reverse('documents:index'), {'file_type': 'pdf'})
    assert b'report.pdf' in res.content
    assert b'notes.txt' not in res.content
    # category filter
    res = client.get(reverse('documents:index'), {'locker_category': 'education'})
    assert b'notes.txt' in res.content
    assert b'report.pdf' not in res.content
    # date range filter
    today = timezone.localdate().isoformat()
    res = client.get(reverse('documents:index'), {'date_from': today, 'date_to': today})
    assert b'notes.txt' in res.content
    res = client.get(reverse('documents:index'), {'date_to': (timezone.localdate() - timedelta(days=1)).isoformat()})
    assert b'notes.txt' not in res.content
    # soft delete
    doc = Document.objects.get(original_name='notes.txt')
    res = client.post(reverse('documents:delete', args=[doc.pk]))
    assert res.status_code == 302
    assert not Document.objects.filter(pk=doc.pk).exists()
    assert Document.all_objects.get(pk=doc.pk).deleted_at is not None
    assert b'notes.txt' not in client.get(reverse('documents:index')).content
    assert b'notes.txt' in client.get(reverse('documents:trash')).content
    # other user cannot restore
    client.force_login(other)
    assert client.post(reverse('documents:restore', args=[doc.pk])).status_code == 404
    # owner restores
    client.force_login(user)
    assert client.post(reverse('documents:restore', args=[doc.pk])).status_code == 302
    assert Document.objects.filter(pk=doc.pk).exists()
    # expired entry cannot be restored
    client.post(reverse('documents:delete', args=[doc.pk]))
    Document.all_objects.filter(pk=doc.pk).update(deleted_at=timezone.now() - timedelta(days=31))
    assert client.post(reverse('documents:restore', args=[doc.pk])).status_code == 404


@pytest.mark.django_db
def test_trashed_locker_blocks_document_access_until_restored(client, fernet_key):
    user = User.objects.create_user(username='alice', email='alice@example.com', password='StrongPass123!', email_verified=True)
    locker = Locker.objects.create(owner=user, name='Docs')
    client.force_login(user)
    assert _upload(client, locker).status_code == 302
    doc = Document.objects.get()
    client.post(reverse('lockers:delete', args=[locker.pk]))
    assert client.get(reverse('documents:download', args=[doc.pk])).status_code == 404
    assert client.get(reverse('documents:detail', args=[doc.pk])).status_code == 404
    client.post(reverse('lockers:restore', args=[locker.pk]))
    assert client.get(reverse('documents:download', args=[doc.pk])).status_code == 200
