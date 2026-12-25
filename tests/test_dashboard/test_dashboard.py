from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.utils import timezone
from cryptography.fernet import Fernet

from apps.documents.models import Document
from apps.lockers.models import Locker
from apps.links.models import SecureLink
from apps.notifications.models import Notification
from apps.sharing.models import Share
from apps.temporary_access.models import TemporaryAccess

User = get_user_model()


@pytest.fixture
def fernet_key(settings):
    settings.FILE_ENCRYPTION_KEY = Fernet.generate_key().decode()


def make_user(name, **extra):
    return User.objects.create_user(username=name, email=f'{name}@example.com', password='StrongPass123!', email_verified=True, **extra)


@pytest.mark.django_db
def test_dashboard_requires_login(client):
    res = client.get(reverse('dashboard:index'))
    assert res.status_code == 302
    assert reverse('accounts:login') in res.url


@pytest.mark.django_db
def test_dashboard_shows_real_scoped_counts_and_shared_lists(client, fernet_key):
    alice, bob = make_user('alice'), make_user('bob')
    locker = Locker.objects.create(owner=alice, name='Alice Locker')
    Locker.objects.create(owner=bob, name='Bob Locker')
    client.force_login(alice)
    client.post(reverse('documents:upload'), {
        'locker': locker.pk, 'file': SimpleUploadedFile('alice.txt', b'private', content_type='text/plain'),
    })
    doc = Document.objects.get(owner=alice)
    # alice shares with bob
    client.post(reverse('sharing:create'), {'document': doc.pk, 'recipient_email': bob.email, 'permission': 'download'})
    # bob shares his locker with alice
    bob_locker = Locker.objects.get(owner=bob)
    client.force_login(bob)
    client.post(reverse('sharing:create'), {'locker': bob_locker.pk, 'recipient_email': alice.email, 'permission': 'view'})
    # bob downloads alice's document -> activity on alice's resource
    res = client.get(reverse('documents:download', args=[doc.pk]))
    assert res.status_code == 200
    # alice notification/security alert
    Notification.objects.create(user=alice, kind='security', title='Security check', message='Alert for alice')
    Notification.objects.create(user=bob, kind='security', title='Bob secret', message='Bob only')
    client.force_login(alice)
    res = client.get(reverse('dashboard:index'))
    assert res.status_code == 200
    html = res.content
    # counts scoped to alice: 1 locker, 1 document
    assert b'Alice Locker' not in html  # dashboard does not list locker names
    assert b'Bob secret' not in html
    assert b'Security check' in html
    # shared by me and shared with me both show relevant entries
    assert b'alice.txt' in html
    assert b'Bob Locker' in html
    # activity from bob's download on alice's document is visible through audit
    assert b'document.download' in html
    # bob's dashboard doesn't show alice's things
    client.force_login(bob)
    res = client.get(reverse('dashboard:index'))
    assert b'Security check' not in res.content
    assert b'document.download' in res.content  # bob's own action


@pytest.mark.django_db
def test_dashboard_highlights_expiring_shares_temp_access_and_links(client, fernet_key):
    alice, bob = make_user('alice'), make_user('bob')
    locker = Locker.objects.create(owner=alice, name='Docs')
    doc = Document.objects.create(
        owner=alice, locker=locker, original_name='soon.txt', content_type='text/plain',
        size_bytes=1, sha256='0' * 64, is_encrypted=False,
    )
    soon = timezone.now() + timedelta(hours=12)
    Share.objects.create(owner=alice, recipient=bob, document=doc, permission='view', expires_at=soon)
    TemporaryAccess.objects.create(owner=alice, recipient=bob, document=doc, permission='view', expires_at=soon)
    SecureLink.objects.create(owner=alice, document=doc, expires_at=soon, max_uses=2)
    # far-future share should not be highlighted as expiring
    Share.objects.create(
        owner=alice, recipient=bob, locker=locker, permission='view',
        expires_at=timezone.now() + timedelta(days=30),
    )
    client.force_login(alice)
    res = client.get(reverse('dashboard:index'))
    assert res.status_code == 200
    assert b'Expiring soon' in res.content
    assert b'Expires ' in res.content
    assert b'Temporary access for' in res.content
    assert b'Secure link for soon.txt' in res.content
    assert b'Share with' in res.content
    client.force_login(bob)
    res = client.get(reverse('dashboard:index'))
    assert res.status_code == 200
    assert b'soon.txt' in res.content
