import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.core import mail

User = get_user_model()


@pytest.mark.django_db
def test_profile_update(client):
    user = User.objects.create_user(username='alice', email='alice@example.com', password='StrongPass123!', email_verified=True)
    client.force_login(user)
    res = client.post(reverse('accounts:profile'), {
        'first_name': 'Alice',
        'last_name': 'Khan',
        'email': 'alice@example.com',
        'phone_number': '03001234567',
        'theme_preference': 'light',
    })
    assert res.status_code == 302
    user.refresh_from_db()
    assert user.first_name == 'Alice'
    assert user.email == 'alice@example.com'
    assert user.email_verified is True
    assert user.theme_preference == 'light'


@pytest.mark.django_db
def test_theme_preference_endpoint_persists_toggle(client):
    user = User.objects.create_user(username='alice', email='alice@example.com', password='StrongPass123!', email_verified=True)
    # Anonymous callers are redirected to login.
    res = client.post(reverse('accounts:theme'), {'theme': 'light'})
    assert res.status_code == 302
    assert reverse('accounts:login') in res.url
    client.force_login(user)
    res = client.post(reverse('accounts:theme'), {'theme': 'light'})
    assert res.status_code == 200
    assert res.json() == {'ok': True, 'theme': 'light'}
    user.refresh_from_db()
    assert user.theme_preference == 'light'
    # Invalid values are rejected and do not change the stored preference.
    res = client.post(reverse('accounts:theme'), {'theme': 'neon'})
    assert res.status_code == 400
    user.refresh_from_db()
    assert user.theme_preference == 'light'
    # The selected theme is rendered into the page for the signed-in user.
    html = client.get(reverse('dashboard:index')).content
    assert b'const serverTheme = "light";' in html


@pytest.mark.django_db
def test_password_change(client):
    user = User.objects.create_user(username='alice', email='alice@example.com', password='StrongPass123!', email_verified=True)
    client.force_login(user)
    res = client.post(reverse('accounts:password_change'), {
        'old_password': 'StrongPass123!',
        'new_password1': 'NewStrongPass123!',
        'new_password2': 'NewStrongPass123!',
    })
    assert res.status_code == 302
    user.refresh_from_db()
    assert user.check_password('NewStrongPass123!')


@pytest.mark.django_db
def test_password_reset_sends_email(settings, client):
    settings.EMAIL_BACKEND = 'django.core.mail.backends.locmem.EmailBackend'
    User.objects.create_user(username='alice', email='alice@example.com', password='StrongPass123!', email_verified=True)
    res = client.post(reverse('accounts:password_reset'), {'email': 'alice@example.com'})
    assert res.status_code == 302
    assert len(mail.outbox) == 1
    assert 'reset' in mail.outbox[0].subject.lower()
