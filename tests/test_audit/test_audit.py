import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from apps.audit.models import AuditEvent

User = get_user_model()


@pytest.mark.django_db
def test_login_creates_audit_event(client):
    User.objects.create_user(username='alice', email='a@example.com', password='StrongPass123!', email_verified=True)
    client.post(reverse('accounts:login'), {'username': 'alice', 'password': 'StrongPass123!'})
    assert AuditEvent.objects.filter(action='auth.login.success').exists()
