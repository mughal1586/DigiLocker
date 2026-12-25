from datetime import timedelta

import pytest
from cryptography.fernet import Fernet
from django.contrib.auth import get_user_model
from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import LoginThrottle
from apps.audit.models import AuditEvent
from apps.documents.models import Document
from apps.lockers.models import Locker

User = get_user_model()


@pytest.fixture
def fernet_key(settings):
    settings.FILE_ENCRYPTION_KEY = Fernet.generate_key().decode()


@pytest.fixture
def locmem(settings):
    settings.EMAIL_BACKEND = 'django.core.mail.backends.locmem.EmailBackend'


def make_user(name='alice', **extra):
    return User.objects.create_user(
        username=name, email=f'{name}@example.com', password='StrongPass123!', email_verified=True, **extra
    )


@pytest.mark.django_db
def test_login_accepts_email_address(client):
    user = make_user('alice')
    res = client.post(reverse('accounts:login'), {'username': 'ALICE@example.com', 'password': 'StrongPass123!'})
    assert res.status_code == 302
    assert res.url == reverse('dashboard:index')
    assert client.get(reverse('dashboard:index')).status_code == 200


@pytest.mark.django_db
def test_lockout_after_three_failures_blocks_even_correct_password(client):
    user = make_user('alice')
    # Mix username and email attempts: both resolve to the same account key.
    client.post(reverse('accounts:login'), {'username': 'alice', 'password': 'wrong'})
    client.post(reverse('accounts:login'), {'username': 'alice@example.com', 'password': 'wrong'})
    res = client.post(reverse('accounts:login'), {'username': 'alice', 'password': 'wrong'})
    assert res.status_code == 200
    assert b'Too many failed sign-in attempts' in res.content
    record = LoginThrottle.objects.get()
    assert record.failed_count == 3
    assert record.locked_until > timezone.now()
    # Correct password is refused while locked.
    res = client.post(reverse('accounts:login'), {'username': 'alice', 'password': 'StrongPass123!'})
    assert res.status_code == 200
    assert b'Too many failed sign-in attempts' in res.content
    assert client.get(reverse('dashboard:index')).status_code == 302
    # Once the lock expires, sign-in works and clears the counter.
    LoginThrottle.objects.filter(pk=record.pk).update(locked_until=timezone.now() - timedelta(minutes=1))
    res = client.post(reverse('accounts:login'), {'username': 'alice', 'password': 'StrongPass123!'})
    assert res.status_code == 302
    assert not LoginThrottle.objects.filter(identifier=record.identifier).exists()


@pytest.mark.django_db
def test_successful_login_resets_consecutive_failure_count(client):
    make_user('alice')
    client.post(reverse('accounts:login'), {'username': 'alice', 'password': 'wrong'})
    client.post(reverse('accounts:login'), {'username': 'alice', 'password': 'wrong'})
    assert LoginThrottle.objects.get().failed_count == 2
    res = client.post(reverse('accounts:login'), {'username': 'alice', 'password': 'StrongPass123!'})
    assert res.status_code == 302
    assert not LoginThrottle.objects.exists()
    client.post(reverse('accounts:logout'))
    # Two more failures after a success must not lock the account.
    client.post(reverse('accounts:login'), {'username': 'alice', 'password': 'wrong'})
    res = client.post(reverse('accounts:login'), {'username': 'alice', 'password': 'wrong'})
    assert res.status_code == 200
    assert LoginThrottle.objects.get().failed_count == 2
    assert LoginThrottle.objects.get().locked_until is None


@pytest.mark.django_db
def test_registration_stores_name_fields(client, locmem):
    res = client.post(reverse('accounts:register'), {
        'username': 'sagheer', 'first_name': 'Muhammad', 'last_name': 'Sagheer',
        'email': 'sagheer@example.com', 'password1': 'StrongPass123!', 'password2': 'StrongPass123!',
    })
    assert res.status_code == 200
    user = User.objects.get(username='sagheer')
    assert user.first_name == 'Muhammad'
    assert user.last_name == 'Sagheer'
    # Missing first name is rejected.
    res = client.post(reverse('accounts:register'), {
        'username': 'other', 'first_name': '', 'email': 'other@example.com',
        'password1': 'StrongPass123!', 'password2': 'StrongPass123!',
    })
    assert res.status_code == 200
    assert not User.objects.filter(username='other').exists()


@pytest.mark.django_db
def test_deactivation_requires_password_and_blocks_login(client):
    user = make_user('alice')
    client.force_login(user)
    res = client.post(reverse('accounts:deactivate'), {'password': 'wrong'})
    assert res.status_code == 200
    user.refresh_from_db()
    assert user.is_active is True
    res = client.post(reverse('accounts:deactivate'), {'password': 'StrongPass123!'})
    assert res.status_code == 302
    user.refresh_from_db()
    assert user.is_active is False
    assert user.deactivated_at is not None
    assert client.get(reverse('dashboard:index')).status_code == 302
    res = client.post(reverse('accounts:login'), {'username': 'alice', 'password': 'StrongPass123!'})
    assert res.status_code == 200
    assert client.get(reverse('dashboard:index')).status_code == 302
    assert AuditEvent.objects.filter(action='auth.account.deactivated').exists()


@pytest.mark.django_db
def test_account_deletion_purges_files_and_anonymizes_but_keeps_audit(client, fernet_key):
    user = make_user('alice')
    locker = Locker.objects.create(owner=user, name='Docs')
    client.force_login(user)
    res = client.post(reverse('documents:upload'), {
        'locker': locker.pk, 'file': SimpleUploadedFile('secret.txt', b'top secret', content_type='text/plain'),
    })
    assert res.status_code == 302
    doc = Document.all_objects.get(owner=user)
    file_path = doc.stored_file.path
    import os
    assert os.path.exists(file_path)
    # Wrong confirmation text or password does nothing.
    res = client.post(reverse('accounts:delete_account'), {'password': 'StrongPass123!', 'confirm': 'yes'})
    assert res.status_code == 200
    assert User.objects.filter(pk=user.pk, email='alice@example.com').exists()
    res = client.post(reverse('accounts:delete_account'), {'password': 'wrong', 'confirm': 'DELETE'})
    assert res.status_code == 200
    assert User.objects.filter(pk=user.pk, email='alice@example.com').exists()
    # Correct confirmation deletes content and anonymizes the account.
    res = client.post(reverse('accounts:delete_account'), {'password': 'StrongPass123!', 'confirm': 'DELETE'})
    assert res.status_code == 302
    user.refresh_from_db()
    assert user.is_active is False
    assert user.deletion_requested_at is not None
    assert user.email == f'deleted-{user.pk}@deleted.invalid'
    assert user.username == f'deleted-{user.pk}'
    assert user.first_name == '' and user.last_name == '' and user.phone_number == ''
    assert not user.has_usable_password()
    assert not Locker.all_objects.filter(owner=user).exists()
    assert not Document.all_objects.filter(owner=user).exists()
    assert not os.path.exists(file_path)
    assert client.get(reverse('dashboard:index')).status_code == 302
    # Original email can be reused; login with old credentials fails.
    res = client.post(reverse('accounts:login'), {'username': 'alice@example.com', 'password': 'StrongPass123!'})
    assert res.status_code == 200
    assert client.get(reverse('dashboard:index')).status_code == 302
    assert AuditEvent.objects.filter(action='auth.account.deleted').exists()
    assert AuditEvent.objects.filter(action='auth.account.delete_requested').exists()


@pytest.mark.django_db
def test_profile_session_listing_and_revoking_other_sessions(client, locmem):
    from django.test import Client
    user = make_user('alice')
    other = Client()
    client.force_login(user)
    other.force_login(user)
    other_key = other.session.session_key
    res = client.get(reverse('accounts:profile'))
    assert res.status_code == 200
    assert other_key[:12].encode() in res.content
    assert b'This device' in res.content
    # A different account cannot revoke Alice's session.
    stranger = make_user('bob')
    intruder = Client()
    intruder.force_login(stranger)
    res = intruder.post(reverse('accounts:revoke_session', args=[other_key]))
    assert res.status_code == 302
    assert other.get(reverse('dashboard:index')).status_code == 200
    # Alice revokes the other session; her current session stays valid.
    res = client.post(reverse('accounts:revoke_session', args=[other_key]))
    assert res.status_code == 302
    assert other.get(reverse('dashboard:index')).status_code == 302
    assert client.get(reverse('dashboard:index')).status_code == 200
    # Sign out other sessions removes remaining sessions except current.
    third = Client()
    third.force_login(user)
    res = client.post(reverse('accounts:revoke_other_sessions'))
    assert res.status_code == 302
    assert third.get(reverse('dashboard:index')).status_code == 302
    assert client.get(reverse('dashboard:index')).status_code == 200


@pytest.mark.django_db
def test_email_change_requires_reverification_before_login(client, locmem):
    from apps.accounts.tokens import make_email_verification_token, uidb64_for
    user = make_user('alice')
    client.force_login(user)
    res = client.post(reverse('accounts:profile'), {
        'first_name': 'Alice', 'last_name': 'Khan', 'email': 'new@example.com',
        'phone_number': '03001234567', 'theme_preference': 'dark',
    })
    assert res.status_code == 200
    assert b'Check your email' in res.content
    user.refresh_from_db()
    assert user.email == 'new@example.com'
    assert user.email_verified is False
    assert len(mail.outbox) == 1
    assert 'new@example.com' in mail.outbox[0].to
    # Signed out; cannot sign in until the new address is verified.
    assert client.get(reverse('dashboard:index')).status_code == 302
    res = client.post(reverse('accounts:login'), {'username': 'new@example.com', 'password': 'StrongPass123!'})
    assert b'verify your email' in res.content.lower()
    token = make_email_verification_token(user)
    res = client.get(reverse('accounts:verify_email', kwargs={'uidb64': uidb64_for(user), 'token': token}))
    assert res.status_code == 302
    user.refresh_from_db()
    assert user.email_verified is True
    res = client.post(reverse('accounts:login'), {'username': 'new@example.com', 'password': 'StrongPass123!'})
    assert res.status_code == 302


@pytest.mark.django_db
def test_email_change_revokes_all_existing_sessions(client, locmem):
    from django.test import Client
    user = make_user('alice')
    other = Client()
    client.force_login(user)
    other.force_login(user)
    assert other.get(reverse('dashboard:index')).status_code == 200
    res = client.post(reverse('accounts:profile'), {
        'first_name': 'Alice', 'last_name': 'Khan', 'email': 'changed@example.com',
        'phone_number': '03001234567', 'theme_preference': 'dark',
    })
    assert res.status_code == 200
    assert b'Check your email' in res.content
    user.refresh_from_db()
    assert user.email == 'changed@example.com'
    assert user.email_verified is False
    # Other browsers that were signed in before the email change are signed out.
    assert other.get(reverse('dashboard:index')).status_code == 302
