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
from apps.sharing.models import Share, active_shares, user_can_access_document, user_can_access_locker
from apps.temporary_access.models import TemporaryAccess

User = get_user_model()


@pytest.fixture
def fernet_key(settings):
    settings.FILE_ENCRYPTION_KEY = Fernet.generate_key().decode()


def make_users():
    owner = User.objects.create_user(username='owner', email='owner@example.com', password='StrongPass123!', email_verified=True)
    alice = User.objects.create_user(username='alice', email='alice@example.com', password='StrongPass123!', email_verified=True)
    bob = User.objects.create_user(username='bob', email='bob@example.com', password='StrongPass123!', email_verified=True)
    return owner, alice, bob


def upload_doc(client, owner, content=b'document body'):
    locker = Locker.objects.create(owner=owner, name='Docs')
    client.force_login(owner)
    res = client.post(reverse('documents:upload'), {
        'locker': locker.pk,
        'file': SimpleUploadedFile('report.txt', content, content_type='text/plain'),
    })
    assert res.status_code == 302
    return locker, Document.objects.get(owner=owner)


@pytest.mark.django_db
def test_download_permission_allows_preview_view_and_edit(client, fernet_key):
    owner, alice, bob = make_users()
    locker, doc = upload_doc(client, owner)
    client.post(reverse('sharing:create'), {
        'document': doc.pk, 'recipient_email': alice.email, 'permission': 'edit',
    })
    client.force_login(alice)
    # view + preview + download
    assert client.get(reverse('documents:detail', args=[doc.pk])).status_code == 200
    res = client.get(reverse('documents:preview', args=[doc.pk]))
    assert res.status_code == 200 and res.content == b'document body'
    assert client.get(reverse('documents:download', args=[doc.pk])).status_code == 200
    # edit permission can rename
    res = client.post(reverse('documents:edit', args=[doc.pk]), {'original_name': 'renamed.txt'})
    assert res.status_code == 302
    doc.refresh_from_db()
    assert doc.original_name == 'renamed.txt'
    # cannot delete as non-owner
    assert client.get(reverse('documents:delete', args=[doc.pk])).status_code == 404
    # download-only cannot edit
    client.force_login(owner)
    share = Share.objects.get(recipient=alice)
    share.permission = 'download'
    share.save(update_fields=['permission'])
    client.force_login(alice)
    assert client.get(reverse('documents:edit', args=[doc.pk])).status_code == 404
    assert client.post(reverse('documents:edit', args=[doc.pk]), {'original_name': 'x.txt'}).status_code == 404


@pytest.mark.django_db
def test_owner_can_update_permission_and_immediate_effect(client, fernet_key):
    owner, alice, bob = make_users()
    locker, doc = upload_doc(client, owner)
    client.post(reverse('sharing:create'), {
        'document': doc.pk, 'recipient_email': alice.email, 'permission': 'view',
    })
    share = Share.objects.get(recipient=alice)
    # view-only cannot download
    client.force_login(alice)
    assert client.get(reverse('documents:download', args=[doc.pk])).status_code == 404
    assert client.get(reverse('documents:preview', args=[doc.pk])).status_code == 200
    # stranger cannot change permission
    client.force_login(bob)
    res = client.post(reverse('sharing:update_permission', args=[share.pk]), {'permission': 'download'})
    assert res.status_code == 404
    share.refresh_from_db()
    assert share.permission == 'view'
    # owner upgrades to download -> immediately effective
    client.force_login(owner)
    res = client.post(reverse('sharing:update_permission', args=[share.pk]), {'permission': 'download'})
    assert res.status_code == 302
    share.refresh_from_db()
    assert share.permission == 'download'
    assert AuditEvent.objects.filter(action='share.permission.update').exists()
    client.force_login(alice)
    assert client.get(reverse('documents:download', args=[doc.pk])).status_code == 200
    # invalid permission rejected without changing stored value
    client.force_login(owner)
    client.post(reverse('sharing:update_permission', args=[share.pk]), {'permission': 'bogus'})
    share.refresh_from_db()
    assert share.permission == 'download'


@pytest.mark.django_db
def test_reshare_permission_and_revocation_chain(client, fernet_key):
    owner, alice, bob = make_users()
    locker, doc = upload_doc(client, owner)
    client.post(reverse('sharing:create'), {
        'document': doc.pk, 'recipient_email': alice.email, 'permission': 'reshare',
    })
    alice_share = Share.objects.get(recipient=alice)
    assert user_can_access_document(alice, doc, need='reshare') is True
    # alice re-shares with bob (download permission allowed)
    client.force_login(alice)
    res = client.post(reverse('sharing:create'), {
        'document': doc.pk, 'recipient_email': bob.email, 'permission': 'download',
    })
    assert res.status_code == 302
    bob_share = Share.objects.get(recipient=bob)
    assert bob_share.owner_id == alice.pk
    assert bob_share.is_direct is False
    # bob can access
    client.force_login(bob)
    assert client.get(reverse('documents:download', args=[doc.pk])).status_code == 200
    # alice cannot grant re-share permission
    carol = User.objects.create_user(username='carol', email='carol@example.com', password='StrongPass123!', email_verified=True)
    client.force_login(alice)
    res = client.post(reverse('sharing:create'), {
        'document': doc.pk, 'recipient_email': carol.email, 'permission': 'reshare',
    })
    assert res.status_code == 200
    assert not Share.objects.filter(recipient=carol).exists()
    # bob cannot re-share further
    assert user_can_access_document(bob, doc, need='reshare') is False

    # owner can see the re-share in their sharing page and revoke it
    client.force_login(owner)
    res = client.get(reverse('sharing:index'))
    assert b'bob@example.com' in res.content
    res = client.post(reverse('sharing:revoke', args=[bob_share.pk]))
    assert res.status_code == 302
    bob_share.refresh_from_db()
    assert bob_share.revoked_at is not None
    client.force_login(bob)
    assert client.get(reverse('documents:download', args=[doc.pk])).status_code == 404

    # recreate bob share, then revoke alice's source share -> bob loses access too
    Share.objects.filter(pk=bob_share.pk).update(revoked_at=None)
    client.force_login(owner)
    client.post(reverse('sharing:revoke', args=[alice_share.pk]))
    assert user_can_access_document(bob, doc, need='view') is False
    client.force_login(bob)
    assert client.get(reverse('documents:detail', args=[doc.pk])).status_code == 404
    assert client.get(reverse('documents:download', args=[doc.pk])).status_code == 404


@pytest.mark.django_db
def test_shared_locker_view_download_and_edit_permissions(client, fernet_key):
    owner, alice, bob = make_users()
    locker, doc = upload_doc(client, owner)
    client.post(reverse('sharing:create'), {
        'locker': locker.pk, 'recipient_email': alice.email, 'permission': 'view',
    })
    share = Share.objects.get(locker=locker)
    client.force_login(alice)
    res = client.get(reverse('lockers:shared_detail', args=[locker.pk]))
    assert res.status_code == 200
    assert b'report.txt' in res.content
    # view-only can preview document through locker share but cannot download or edit
    assert client.get(reverse('documents:preview', args=[doc.pk])).status_code == 200
    assert client.get(reverse('documents:download', args=[doc.pk])).status_code == 404
    assert client.get(reverse('lockers:shared_edit', args=[locker.pk])).status_code == 404
    # outsider cannot view shared locker
    client.force_login(bob)
    assert client.get(reverse('lockers:shared_detail', args=[locker.pk])).status_code == 404

    # upgrade to download + edit
    client.force_login(owner)
    client.post(reverse('sharing:update_permission', args=[share.pk]), {'permission': 'edit'})
    client.force_login(alice)
    assert client.get(reverse('documents:download', args=[doc.pk])).status_code == 200
    res = client.post(reverse('lockers:shared_edit', args=[locker.pk]), {
        'name': 'Renamed by Alice', 'description': 'updated', 'category': 'work',
    })
    assert res.status_code == 302
    locker.refresh_from_db()
    assert locker.name == 'Renamed by Alice'
    assert locker.category == 'work'
    # owner sees original owner detail still works
    client.force_login(owner)
    assert client.get(reverse('lockers:detail', args=[locker.pk])).status_code == 200


@pytest.mark.django_db
def test_temp_locker_grant_one_time_consumed_on_document_preview(client, fernet_key):
    owner, alice, bob = make_users()
    locker, doc = upload_doc(client, owner)
    grant = TemporaryAccess.objects.create(
        owner=owner, recipient=alice, locker=locker,
        permission='view', expires_at=timezone.now() + timedelta(hours=2), one_time=True,
    )
    client.force_login(alice)
    res = client.get(reverse('lockers:shared_detail', args=[locker.pk]))
    assert res.status_code == 200
    # previewing the first document consumes the one-time locker grant
    res = client.get(reverse('documents:preview', args=[doc.pk]))
    assert res.status_code == 200
    grant.refresh_from_db()
    assert grant.used_at is not None
    res = client.get(reverse('documents:preview', args=[doc.pk]))
    assert res.status_code == 403
    assert b'already been used' in res.content.lower()


@pytest.mark.django_db
def test_temp_view_one_time_consumed_on_preview_not_detail(client, fernet_key):
    owner, alice, _ = make_users()
    locker, doc = upload_doc(client, owner)
    grant = TemporaryAccess.objects.create(
        owner=owner, recipient=alice, document=doc,
        permission='view', expires_at=timezone.now() + timedelta(hours=2), one_time=True,
    )
    client.force_login(alice)
    res = client.get(reverse('documents:detail', args=[doc.pk]))
    assert res.status_code == 200
    grant.refresh_from_db()
    assert grant.used_at is None
    res = client.get(reverse('documents:preview', args=[doc.pk]))
    assert res.status_code == 200
    grant.refresh_from_db()
    assert grant.used_at is not None
    res = client.get(reverse('documents:detail', args=[doc.pk]))
    assert res.status_code == 403
