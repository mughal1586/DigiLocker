import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from apps.lockers.models import Locker

User = get_user_model()


@pytest.mark.django_db
def test_create_locker(client):
    user = User.objects.create_user(username='alice', email='a@example.com', password='StrongPass123!', email_verified=True)
    client.force_login(user)
    res = client.post(reverse('lockers:create'), {'name': 'Personal IDs', 'description': 'My IDs'})
    assert res.status_code == 302
    assert Locker.objects.filter(owner=user, name='Personal IDs').exists()


@pytest.mark.django_db
def test_user_cannot_edit_other_users_locker(client):
    owner = User.objects.create_user(username='owner', email='o@example.com', password='StrongPass123!', email_verified=True)
    other = User.objects.create_user(username='other', email='x@example.com', password='StrongPass123!', email_verified=True)
    locker = Locker.objects.create(owner=owner, name='Private')
    client.force_login(other)
    res = client.post(reverse('lockers:edit', args=[locker.pk]), {'name': 'Hacked', 'description': ''})
    assert res.status_code == 404
    locker.refresh_from_db()
    assert locker.name == 'Private'


@pytest.mark.django_db
def test_list_shows_only_own_lockers(client):
    owner = User.objects.create_user(username='owner', email='o@example.com', password='StrongPass123!', email_verified=True)
    other = User.objects.create_user(username='other', email='x@example.com', password='StrongPass123!', email_verified=True)
    Locker.objects.create(owner=owner, name='Mine')
    Locker.objects.create(owner=other, name='NotMine')
    client.force_login(owner)
    res = client.get(reverse('lockers:index'))
    assert b'Mine' in res.content
    assert b'NotMine' not in res.content
