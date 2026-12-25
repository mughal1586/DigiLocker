import pytest
from django.contrib.auth import get_user_model
from django.core import mail
from django.urls import reverse
from django.utils.http import urlsafe_base64_encode
from django.utils.encoding import force_bytes

from apps.accounts.tokens import make_email_verification_token

User = get_user_model()


@pytest.mark.django_db
def test_verification_link_activates_account(client):
    user = User.objects.create_user(username='alice', email='alice@example.com', password='StrongPass123!')
    token = make_email_verification_token(user)
    url = reverse('accounts:verify_email', kwargs={'uidb64': urlsafe_base64_encode(force_bytes(user.pk)), 'token': token})
    res = client.get(url)
    assert res.status_code == 302
    assert res.url == reverse('accounts:login')
    user.refresh_from_db()
    assert user.email_verified is True
    # now login works
    res2 = client.post(reverse('accounts:login'), {'username': 'alice', 'password': 'StrongPass123!'})
    assert res2.status_code == 302


@pytest.mark.django_db
def test_invalid_verification_token_rejected(client):
    user = User.objects.create_user(username='alice', email='alice@example.com', password='StrongPass123!')
    uidb64 = urlsafe_base64_encode(force_bytes(user.pk))
    res = client.get(reverse('accounts:verify_email', kwargs={'uidb64': uidb64, 'token': 'bad-token'}))
    assert res.status_code == 400
    user.refresh_from_db()
    assert user.email_verified is False


@pytest.mark.django_db
def test_resend_verification_sends_email_for_unverified(settings, client):
    settings.EMAIL_BACKEND = 'django.core.mail.backends.locmem.EmailBackend'
    User.objects.create_user(username='alice', email='alice@example.com', password='StrongPass123!')
    res = client.post(reverse('accounts:resend_verification'), {'email': 'alice@example.com'})
    assert res.status_code == 302
    assert len(mail.outbox) == 1
    assert 'alice@example.com' in mail.outbox[0].to


@pytest.mark.django_db
def test_resend_does_not_email_verified_or_unknown(settings, client):
    settings.EMAIL_BACKEND = 'django.core.mail.backends.locmem.EmailBackend'
    User.objects.create_user(username='alice', email='alice@example.com', password='StrongPass123!', email_verified=True)
    client.post(reverse('accounts:resend_verification'), {'email': 'alice@example.com'})
    client.post(reverse('accounts:resend_verification'), {'email': 'nobody@example.com'})
    assert len(mail.outbox) == 0


@pytest.mark.django_db
def test_resend_verification_is_rate_limited_per_email(settings, client):
    from django.core.cache import cache
    settings.EMAIL_BACKEND = 'django.core.mail.backends.locmem.EmailBackend'
    cache.delete('verify-resend:rate@example.com')
    User.objects.create_user(username='rate', email='rate@example.com', password='StrongPass123!')
    first = client.post(reverse('accounts:resend_verification'), {'email': 'rate@example.com'})
    second = client.post(reverse('accounts:resend_verification'), {'email': 'rate@example.com'})
    assert first.status_code == 302 and second.status_code == 302
    assert len(mail.outbox) == 1
    cache.delete('verify-resend:rate@example.com')
