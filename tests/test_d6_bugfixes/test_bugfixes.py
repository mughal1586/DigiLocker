import pytest
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.utils import timezone
from datetime import timedelta

from apps.lockers.models import Locker
from apps.documents.models import Document
from apps.links.models import SecureLink

User = get_user_model()


def make_user(name):
    u = User.objects.create_user(username=name, email=f'{name}@example.com', password='StrongPass123!')
    u.email_verified = True
    u.is_active = True
    u.save()
    return u


def upload_pdf(client, owner, name='report.pdf', content=b'%PDF-1.4 fake pdf content', content_type='application/pdf'):
    locker = Locker.objects.create(owner=owner, name=f'Locker-{name}')
    client.force_login(owner)
    res = client.post(reverse('documents:upload'), {
        'locker': locker.pk,
        'file': SimpleUploadedFile(name, content, content_type=content_type),
    })
    assert res.status_code == 302
    return locker, Document.objects.get(original_name=name)


@pytest.mark.django_db
def test_bug1_secure_link_use_not_consumed_on_failed_download(client):
    """A failed decrypt/read/integrity should NOT burn a limited-use secure link."""
    owner = make_user('ownerb1')
    _locker, doc = upload_pdf(client, owner)
    link = SecureLink.objects.create(
        owner=owner, document=doc,
        expires_at=timezone.now() + timedelta(hours=1),
        max_uses=1, password_hash='',
    )
    # Corrupt stored bytes to force decrypt/integrity failure
    path = doc.stored_file.path
    with open(path, 'rb') as fh:
        orig = fh.read()
    with open(path, 'wb') as fh:
        fh.write(b'CORRUPTED-BYTES')

    anon = client.__class__()  # anonymous client
    res = anon.get(reverse('public_links:public_download', args=[link.token]))
    link.refresh_from_db()

    assert res.status_code == 404
    # The critical assertion: use was NOT consumed
    assert link.used_count == 0
    assert link.is_active is True
    assert link.is_exhausted is False

    # Restore file and confirm the link still works
    with open(path, 'wb') as fh:
        fh.write(orig)
    res2 = anon.get(reverse('public_links:public_download', args=[link.token]))
    link.refresh_from_db()
    assert res2.status_code == 200
    assert b'%PDF-1.4' in res2.content
    assert link.used_count == 1


@pytest.mark.django_db
def test_bug2_text_upload_octet_stream_is_previewable(client):
    """A .txt uploaded as application/octet-stream must be stored as text/plain and previewable."""
    owner = make_user('ownerb2')
    locker = Locker.objects.create(owner=owner, name='TxtLocker')
    client.force_login(owner)
    res = client.post(reverse('documents:upload'), {
        'locker': locker.pk,
        'file': SimpleUploadedFile('notes.txt', b'hello world', content_type='application/octet-stream'),
    })
    assert res.status_code == 302
    doc = Document.objects.get(original_name='notes.txt')
    assert doc.content_type == 'text/plain'
    assert doc.can_preview is True

    res = client.get(reverse('documents:preview', args=[doc.pk]))
    assert res.status_code == 200
    assert b'hello world' in res.content


@pytest.mark.django_db
def test_bug3_rename_rejects_extension_mismatch(client):
    """Renaming must not allow changing/removing the original file extension."""
    owner = make_user('ownerb3')
    _locker, doc = upload_pdf(client, owner, name='report.pdf')

    # attempt to change extension
    res = client.post(reverse('documents:edit', args=[doc.pk]), {'original_name': 'report.exe'})
    doc.refresh_from_db()
    assert res.status_code == 200  # form re-render with error
    assert doc.original_name == 'report.pdf'

    # attempt to remove extension
    res = client.post(reverse('documents:edit', args=[doc.pk]), {'original_name': 'report'})
    doc.refresh_from_db()
    assert res.status_code == 200
    assert doc.original_name == 'report.pdf'

    # valid rename keeping extension
    res = client.post(reverse('documents:edit', args=[doc.pk]), {'original_name': 'report-final.pdf'})
    doc.refresh_from_db()
    assert res.status_code == 302
    assert doc.original_name == 'report-final.pdf'

@pytest.mark.django_db
def test_bug4_csp_header_present(client):
    """ZAP 10038: CSP header must be present on HTML responses."""
    res = client.get('/accounts/login/')
    assert res.status_code == 200
    assert 'Content-Security-Policy' in res
    assert "default-src 'self'" in res['Content-Security-Policy']


@pytest.mark.django_db
def test_bug5_nosniff_header_present(client):
    """ZAP 10021: X-Content-Type-Options nosniff must be present."""
    res = client.get('/accounts/login/')
    assert res['X-Content-Type-Options'] == 'nosniff'
