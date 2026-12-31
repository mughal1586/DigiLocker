from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone

from apps.audit.models import AuditEvent
from apps.audit.services import log_event, verify_chain
from apps.documents.models import Document
from apps.lockers.models import Locker

User = get_user_model()


def make_user(name, **extra):
    return User.objects.create_user(username=name, email=f'{name}@example.com', password='StrongPass123!', email_verified=True, **extra)


@pytest.mark.django_db
def test_audit_visibility_owner_and_staff(client):
    owner, other, admin = make_user('owner'), make_user('other'), make_user('admin', is_staff=True)
    locker = Locker.objects.create(owner=owner, name='Docs')
    doc = Document.objects.create(
        owner=owner, locker=locker, original_name='x.txt', content_type='text/plain',
        size_bytes=1, sha256='0' * 64, is_encrypted=False,
    )
    log_event(None, 'document.download', actor=other, target=doc)
    log_event(None, 'document.upload', actor=owner, target=doc)
    log_event(None, 'auth.login.success', actor=other)
    # owner sees actions on own doc, not other's unrelated auth event
    client.force_login(owner)
    html = client.get(reverse('audit:index')).content
    assert b'document.download' in html
    assert b'document.upload' in html
    assert b'auth.login.success' not in html
    # a third party sees nothing from owner/other
    stranger = make_user('stranger')
    client.force_login(stranger)
    html = client.get(reverse('audit:index')).content
    assert b'document.download' not in html
    # staff see all
    client.force_login(admin)
    html = client.get(reverse('audit:index')).content
    assert b'document.download' in html
    assert b'auth.login.success' in html


def table_body(html):
    """Extract only rendered event rows (excluding filter dropdown options)."""
    text = html.decode()
    start = text.index('<tbody')
    end = text.index('</tbody>', start)
    return text[start:end].encode()


@pytest.mark.django_db
def test_audit_filters(client):
    user = make_user('alice')
    locker = Locker.objects.create(owner=user, name='Docs')
    doc = Document.objects.create(
        owner=user, locker=locker, original_name='x.txt', content_type='text/plain',
        size_bytes=1, sha256='0' * 64, is_encrypted=False,
    )
    log_event(None, 'document.download', actor=user, target=doc)
    log_event(None, 'locker.create', actor=user, target=locker)
    event = log_event(None, 'auth.login.success', actor=user)
    AuditEvent.objects.filter(pk=event.pk).update(created_at=timezone.now() - timedelta(days=3))
    client.force_login(user)
    # action filter
    html = client.get(reverse('audit:index'), {'action': 'download'}).content
    assert b'document.download' in table_body(html)
    assert b'locker.create' not in table_body(html)
    # target type filter
    html = client.get(reverse('audit:index'), {'target_type': 'Locker'}).content
    assert b'locker.create' in table_body(html)
    assert b'document.download' not in table_body(html)
    # date range filter excludes old login event
    today = timezone.localdate().isoformat()
    html = client.get(reverse('audit:index'), {'date_from': today}).content
    assert b'document.download' in table_body(html)
    assert b'auth.login.success' not in table_body(html)
    # resource id search
    html = client.get(reverse('audit:index'), {'q': str(doc.pk), 'target_type': 'Document'}).content
    assert b'document.download' in table_body(html)
    assert b'locker.create' not in table_body(html)


@pytest.mark.django_db
def test_audit_hash_chain_detects_tampering(client):
    user = make_user('alice')
    log_event(None, 'auth.login.success', actor=user)
    log_event(None, 'documents.upload', actor=user)
    log_event(None, 'auth.logout', actor=user)
    assert verify_chain()['valid'] is True
    assert verify_chain()['checked'] == 3
    first = AuditEvent.objects.order_by('id').first()
    AuditEvent.objects.filter(pk=first.pk).update(action='tampered.action')
    result = verify_chain()
    assert result['valid'] is False
    assert result['first_bad_id'] == first.pk
    # Regular users cannot run the global chain verification (staff-only check).
    client.force_login(user)
    html = client.get(reverse('audit:index'), {'verify': '1'}).content
    assert b'verification failed' not in html.lower()
    assert b'verify log integrity' not in html.lower()
    # Staff see the global failure via the verify link.
    admin = make_user('admin', is_staff=True)
    client.force_login(admin)
    html = client.get(reverse('audit:index'), {'verify': '1'}).content
    assert b'verification failed' in html.lower()


@pytest.mark.django_db
def test_audit_hash_detects_ip_and_user_agent_tampering():
    user = make_user('alice')
    first = log_event(None, 'auth.login.success', actor=user)
    log_event(None, 'auth.logout', actor=user)
    assert verify_chain()['valid'] is True
    AuditEvent.objects.filter(pk=first.pk).update(ip_address='203.0.113.9')
    assert verify_chain()['valid'] is False
    AuditEvent.objects.filter(pk=first.pk).update(ip_address=None, user_agent='')
    assert verify_chain()['valid'] is True
    AuditEvent.objects.filter(pk=first.pk).update(user_agent='Mozilla/5.0 tampered')
    assert verify_chain()['valid'] is False


def test_audit_client_ip_ignores_forwarded_header_unless_trusted(settings):
    from django.test import RequestFactory
    from apps.audit.services import get_client_ip
    request = RequestFactory().get('/', REMOTE_ADDR='203.0.113.5', HTTP_X_FORWARDED_FOR='1.2.3.4, 10.0.0.1')
    settings.TRUST_X_FORWARDED_FOR = False
    assert get_client_ip(request) == '203.0.113.5'
    settings.TRUST_X_FORWARDED_FOR = True
    assert get_client_ip(request) == '1.2.3.4'


@pytest.mark.django_db
def test_audit_chained_events_have_links():
    user = make_user('alice')
    first = log_event(None, 'auth.login.success', actor=user)
    second = log_event(None, 'auth.logout', actor=user)
    assert first.prev_hash == ''
    assert second.prev_hash == first.entry_hash
    assert first.entry_hash and second.entry_hash
    assert first.entry_hash != second.entry_hash
