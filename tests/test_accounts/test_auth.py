import pytest
from django.contrib.auth import get_user_model
from django.core import mail
from django.urls import reverse

User = get_user_model()


@pytest.mark.django_db
def test_register_creates_unverified_user_and_sends_email(settings, client):
    settings.EMAIL_BACKEND = 'django.core.mail.backends.locmem.EmailBackend'
    res = client.post(reverse('accounts:register'), {
        'username': 'sagheer',
        'first_name': 'Muhammad',
        'last_name': 'Sagheer',
        'email': 'sagheer@example.com',
        'password1': 'StrongPass123!',
        'password2': 'StrongPass123!',
    })
    assert res.status_code == 200
    assert b'Check your email' in res.content
    user = User.objects.get(username='sagheer')
    assert user.email == 'sagheer@example.com'
    assert user.email_verified is False
    assert user.check_password('StrongPass123!')
    assert len(mail.outbox) == 1
    assert 'verify' in mail.outbox[0].subject.lower()
    # registration must not log the user in
    res2 = client.get(reverse('dashboard:index'))
    assert res2.status_code == 302
    assert reverse('accounts:login') in res2.url


@pytest.mark.django_db
def test_unverified_user_cannot_login(client):
    User.objects.create_user(username='alice', email='alice@example.com', password='StrongPass123!')
    res = client.post(reverse('accounts:login'), {
        'username': 'alice',
        'password': 'StrongPass123!',
    })
    assert res.status_code == 200
    assert b'verify your email' in res.content.lower()
    res2 = client.get(reverse('dashboard:index'))
    assert res2.status_code == 302
    assert reverse('accounts:login') in res2.url


@pytest.mark.django_db
def test_login_with_valid_credentials(client):
    User.objects.create_user(username='alice', email='alice@example.com', password='StrongPass123!', email_verified=True)
    res = client.post(reverse('accounts:login'), {
        'username': 'alice',
        'password': 'StrongPass123!',
    })
    assert res.status_code == 302
    assert res.url == reverse('dashboard:index')


@pytest.mark.django_db
def test_login_rejects_invalid_password(client):
    User.objects.create_user(username='alice', email='alice@example.com', password='StrongPass123!', email_verified=True)
    res = client.post(reverse('accounts:login'), {
        'username': 'alice',
        'password': 'wrongpass',
    })
    assert res.status_code == 200
    assert b'Please enter a correct username and password' in res.content or b'error' in res.content.lower()


@pytest.mark.django_db
def test_dashboard_requires_login(client):
    res = client.get(reverse('dashboard:index'))
    assert res.status_code == 302
    assert reverse('accounts:login') in res.url


@pytest.mark.django_db
def test_logout_logs_user_out(client):
    user = User.objects.create_user(username='alice', email='alice@example.com', password='StrongPass123!', email_verified=True)
    client.force_login(user)
    res = client.post(reverse('accounts:logout'))
    assert res.status_code == 302
    res2 = client.get(reverse('dashboard:index'))
    assert res2.status_code == 302
    assert reverse('accounts:login') in res2.url
