import pytest
import pyotp
from django.contrib.auth import get_user_model
from django.urls import reverse
from apps.accounts.mfa import decrypt_secret

User = get_user_model()


@pytest.mark.django_db
def test_mfa_setup_enables_mfa(client):
    user = User.objects.create_user(username='alice', email='alice@example.com', password='StrongPass123!', email_verified=True)
    client.force_login(user)
    res = client.get(reverse('accounts:mfa_setup'))
    assert res.status_code == 200
    secret = client.session['mfa_setup_secret']
    code = pyotp.TOTP(secret).now()
    res = client.post(reverse('accounts:mfa_setup'), {'code': code})
    assert res.status_code == 302
    user.refresh_from_db()
    assert user.mfa_enabled is True
    assert user.mfa_secret.startswith('enc:')
    assert user.mfa_secret != secret
    assert decrypt_secret(user.mfa_secret) == secret


@pytest.mark.django_db
def test_login_with_mfa_requires_code(client):
    secret = pyotp.random_base32()
    user = User.objects.create_user(username='alice', email='alice@example.com', password='StrongPass123!', email_verified=True)
    user.mfa_enabled = True
    user.mfa_secret = secret
    user.save()
    res = client.post(reverse('accounts:login'), {'username': 'alice', 'password': 'StrongPass123!'})
    assert res.status_code == 302
    assert res.url == reverse('accounts:mfa_verify')
    # not fully logged in
    res2 = client.get(reverse('dashboard:index'))
    assert reverse('accounts:login') in res2.url


@pytest.mark.django_db
def test_mfa_verify_completes_login(client):
    secret = pyotp.random_base32()
    user = User.objects.create_user(username='alice', email='alice@example.com', password='StrongPass123!', email_verified=True)
    user.mfa_enabled = True
    user.mfa_secret = secret
    user.save()
    client.post(reverse('accounts:login'), {'username': 'alice', 'password': 'StrongPass123!'})
    code = pyotp.TOTP(secret).now()
    res = client.post(reverse('accounts:mfa_verify'), {'code': code})
    assert res.status_code == 302
    res2 = client.get(reverse('dashboard:index'))
    assert res2.status_code == 200


@pytest.mark.django_db
def test_mfa_disable_requires_current_password(client):
    from apps.audit.models import AuditEvent
    user = User.objects.create_user(username='alice', email='alice@example.com', password='StrongPass123!', email_verified=True)
    user.mfa_enabled = True
    user.mfa_secret = 'enc:placeholder'
    user.save()
    client.force_login(user)
    res = client.post(reverse('accounts:mfa_disable'), {'password': 'wrong-password'})
    assert res.status_code == 302
    user.refresh_from_db()
    assert user.mfa_enabled is True
    assert user.mfa_secret == 'enc:placeholder'
    assert AuditEvent.objects.filter(action='auth.mfa.disable_failed').exists()
    res = client.post(reverse('accounts:mfa_disable'), {'password': 'StrongPass123!'})
    assert res.status_code == 302
    user.refresh_from_db()
    assert user.mfa_enabled is False
    assert user.mfa_secret == ''
    assert AuditEvent.objects.filter(action='auth.mfa.disabled').exists()


@pytest.mark.django_db
def test_mfa_verify_throttles_repeated_invalid_codes(client):
    from django.core.cache import cache
    from apps.audit.models import AuditEvent
    secret = pyotp.random_base32()
    user = User.objects.create_user(username='alice', email='alice@example.com', password='StrongPass123!', email_verified=True)
    user.mfa_enabled = True
    user.mfa_secret = secret
    user.save()
    cache.clear()
    try:
        res = client.post(reverse('accounts:login'), {'username': 'alice', 'password': 'StrongPass123!'})
        assert res.url == reverse('accounts:mfa_verify')
        wrong = next(c for c in ('000000', '111111', '222222', '333333') if not pyotp.TOTP(secret).verify(c, valid_window=1))
        for _ in range(5):
            res = client.post(reverse('accounts:mfa_verify'), {'code': wrong})
        assert res.status_code == 302
        assert res.url == reverse('accounts:login')
        assert AuditEvent.objects.filter(action='auth.mfa.failed').count() == 5
        assert AuditEvent.objects.filter(action='auth.mfa.throttled').exists()
        # Starting a fresh password step cannot bypass the active MFA throttle.
        res = client.post(reverse('accounts:login'), {'username': 'alice', 'password': 'StrongPass123!'})
        assert res.url == reverse('accounts:mfa_verify')
        res = client.post(reverse('accounts:mfa_verify'), {'code': pyotp.TOTP(secret).now()})
        assert res.status_code == 302
        assert res.url == reverse('accounts:login')
        res2 = client.get(reverse('dashboard:index'))
        assert res2.status_code == 302
        assert reverse('accounts:login') in res2.url
    finally:
        cache.clear()
