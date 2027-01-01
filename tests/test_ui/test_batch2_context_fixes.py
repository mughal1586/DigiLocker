from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone

from apps.audit.models import AuditEvent
from apps.audit.services import log_event
from apps.documents.models import Document
from apps.lockers.models import Locker
from apps.sharing.models import Share
from apps.temporary_access.models import TemporaryAccess

User = get_user_model()


def make_user(name, staff=False):
    return User.objects.create_user(
        username=name, email=f'{name}@example.com', password='StrongPass123!',
        email_verified=True, is_staff=staff,
    )


def make_doc(owner, locker, name='batch2.txt', deleted=False):
    return Document.all_objects.create(
        owner=owner, locker=locker, original_name=name, stored_file=f'documents/{name}',
        content_type='text/plain', size_bytes=4, sha256='0' * 64, is_encrypted=False,
        deleted_at=timezone.now() if deleted else None,
    )


@pytest.mark.django_db
def test_audit_verify_url_action_options_and_submit(client):
    staff = make_user('auditor', staff=True)
    locker = Locker.objects.create(owner=staff, name='Audit Vault')
    doc = make_doc(staff, locker)
    log_event(None, 'document.download', actor=staff, target=doc)
    log_event(None, 'locker.create', actor=staff, target=locker)
    client.force_login(staff)
    res = client.get(reverse('audit:index'), {'q': 'document', 'action': 'document.download'})
    assert res.status_code == 200
    html = res.content.decode()
    assert 'href="/audit/?q=document&amp;action=document.download&amp;verify=1"' in html
    assert 'verify=1verify=1' not in html
    assert '>Apply filters</button>' in html
    assert '<option value="document.download"' in html
    assert '<option value="locker.create"' in html

    verified = client.get(reverse('audit:index'), {'q': 'document', 'action': 'document.download', 'verify': '1'})
    assert verified.status_code == 200
    assert 'Audit chain is valid' in verified.content.decode()


@pytest.mark.django_db
def test_document_delete_cancel_uses_owner_context(client):
    owner = make_user('owner2')
    locker = Locker.objects.create(owner=owner, name='Tax')
    doc = make_doc(owner, locker)
    client.force_login(owner)
    url = reverse('documents:delete', args=[doc.pk])
    html = client.get(url).content.decode()
    assert f'href="{reverse("lockers:detail", args=[locker.pk])}" class="btn btn-ghost flex-1 text-center touch-target">Cancel' in html
    res = client.post(url)
    assert res.status_code == 302
    doc.refresh_from_db()
    assert doc.deleted_at is not None


@pytest.mark.django_db
def test_locker_and_category_table_values(client):
    owner = make_user('owner3')
    locker = Locker.objects.create(owner=owner, name='Passports', category='work')
    doc = make_doc(owner, locker)
    trashed = make_doc(owner, locker, name='old.txt', deleted=True)
    trashed_locker = Locker.objects.create(owner=owner, name='Old Vault', category='family', deleted_at=timezone.now())
    client.force_login(owner)

    idx = client.get(reverse('documents:index')).content.decode()
    assert '>Passports</td>' in idx
    assert '>Work</span>' in idx
    trash = client.get(reverse('documents:trash')).content.decode()
    assert '>Passports</td>' in trash
    locker_trash = client.get(reverse('lockers:trash')).content.decode()
    assert '<th class="px-6 py-4 text-right">Category</th>' not in locker_trash
    assert 'Old Vault' in locker_trash
    assert 'Family' in locker_trash


@pytest.mark.django_db
def test_sharing_permission_controls_and_received_visibility(client):
    owner = make_user('giver')
    recipient = make_user('receiver')
    locker = Locker.objects.create(owner=owner, name='Shared Vault')
    doc = make_doc(owner, locker)
    share = Share.objects.create(owner=owner, recipient=recipient, document=doc, permission=Share.PERM_VIEW)
    grant = TemporaryAccess.objects.create(
        owner=owner, recipient=recipient, locker=locker,
        expires_at=timezone.now() + timedelta(hours=2), permission=TemporaryAccess.PERM_DOWNLOAD,
    )
    client.force_login(owner)
    url = reverse('sharing:index')
    html = client.get(url).content.decode()
    assert f'action="{reverse("sharing:update_permission", args=[share.pk])}"' in html
    assert f'id="permission_{share.pk}"' in html
    assert 'Shared with me' not in html
    assert '>Update</button>' in html

    res = client.post(reverse('sharing:update_permission', args=[share.pk]), {'permission': 'download'})
    assert res.status_code == 302
    share.refresh_from_db()
    assert share.permission == Share.PERM_DOWNLOAD

    client.force_login(recipient)
    rec_html = client.get(url).content.decode()
    assert 'Shared with me' in rec_html
    assert 'batch2.txt' in rec_html
    assert 'Shared Vault (locker)' in rec_html
    assert 'View &amp; download' in rec_html


@pytest.mark.django_db
def test_temporary_access_index_handles_locker_only_grant(client):
    owner = make_user('tempowner')
    recipient = make_user('temprecip')
    locker = Locker.objects.create(owner=owner, name='Vault B')
    TemporaryAccess.objects.create(
        owner=owner, recipient=recipient, locker=locker,
        expires_at=timezone.now() + timedelta(hours=1),
    )
    client.force_login(owner)
    html = client.get(reverse('temporary_access:index')).content.decode()
    assert '<th scope="col" class="px-6 py-4">Document / locker</th>' in html
    assert 'Vault B (locker)' in html
    assert 'Entire locker' in html


@pytest.mark.django_db
def test_audit_action_choices_are_scoped_to_visible_events(client):
    owner = make_user('scopeowner')
    other = make_user('scopeother')
    doc = make_doc(owner, Locker.objects.create(owner=owner, name='Scope'))
    log_event(None, 'document.download', actor=owner, target=doc)
    log_event(None, 'auth.login.success', actor=other)
    client.force_login(owner)
    html = client.get(reverse('audit:index')).content.decode()
    assert '<option value="document.download"' in html
    assert '<option value="auth.login.success"' not in html
    assert AuditEvent.objects.count() == 2


def test_btn_brand_is_defined_and_used_for_restore_buttons():
    from pathlib import Path
    base_css = Path('static/css/base.css').read_text()
    assert '.btn-brand {' in base_css
    assert 'html:not(.dark) .btn-brand' in base_css
    for tpl in ('templates/lockers/trash.html', 'templates/documents/trash.html'):
        text = Path(tpl).read_text()
        assert 'btn btn-brand btn-sm px-3.5' in text
