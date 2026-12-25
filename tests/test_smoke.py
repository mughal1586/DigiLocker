import pytest
from django.contrib.auth import get_user_model


@pytest.mark.django_db
def test_custom_user_model():
    User = get_user_model()
    u = User.objects.create_user(username='alice', email='alice@example.com', password='StrongPass123!', email_verified=True)
    assert u.email == 'alice@example.com'
    assert u.theme_preference == 'dark'


def test_home_redirect(client):
    res = client.get('/')
    assert res.status_code == 302
    assert '/dashboard/' in res.url
