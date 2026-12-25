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


@pytest.mark.django_db
def test_locker_category_search_and_filter(client):
    import datetime
    from django.utils import timezone
    user = User.objects.create_user(username='alice', email='alice@example.com', password='StrongPass123!', email_verified=True)
    Locker.objects.create(owner=user, name='University Docs', category='education')
    Locker.objects.create(owner=user, name='Office Files', category='work')
    client.force_login(user)
    res = client.post(reverse('lockers:create'), {'name': 'Home', 'description': 'Family papers', 'category': 'family'})
    assert res.status_code == 302
    assert Locker.objects.get(owner=user, name='Home').category == 'family'
    # search by name
    res = client.get(reverse('lockers:index'), {'q': 'university'})
    assert b'University Docs' in res.content
    assert b'Office Files' not in res.content
    # filter by category
    res = client.get(reverse('lockers:index'), {'category': 'work'})
    assert b'Office Files' in res.content
    assert b'University Docs' not in res.content
    # invalid category ignored safely
    res = client.get(reverse('lockers:index'), {'category': 'nonsense'})
    assert res.status_code == 200
    # category displayed on form page
    res = client.get(reverse('lockers:edit', args=[Locker.objects.get(name='Home').pk]))
    assert b'Family' in res.content


@pytest.mark.django_db
def test_locker_soft_delete_and_restore_window(client, settings):
    from datetime import timedelta
    from django.utils import timezone
    user = User.objects.create_user(username='alice', email='alice@example.com', password='StrongPass123!', email_verified=True)
    other = User.objects.create_user(username='bob', email='bob@example.com', password='StrongPass123!', email_verified=True)
    locker = Locker.objects.create(owner=user, name='Private')
    client.force_login(user)
    res = client.post(reverse('lockers:delete', args=[locker.pk]))
    assert res.status_code == 302
    locker = Locker.all_objects.get(pk=locker.pk)
    assert locker.deleted_at is not None
    assert not Locker.objects.filter(pk=locker.pk).exists()
    assert b'Private' not in client.get(reverse('lockers:index')).content
    assert b'Private' in client.get(reverse('lockers:trash')).content
    # other user cannot see or restore
    client.force_login(other)
    assert b'Private' not in client.get(reverse('lockers:trash')).content
    assert client.post(reverse('lockers:restore', args=[locker.pk])).status_code == 404
    # owner restores
    client.force_login(user)
    res = client.post(reverse('lockers:restore', args=[locker.pk]))
    assert res.status_code == 302
    locker.refresh_from_db()
    assert locker.deleted_at is None
    assert client.get(reverse('lockers:detail', args=[locker.pk])).status_code == 200
    # expired recovery window cannot be restored
    client.post(reverse('lockers:delete', args=[locker.pk]))
    Locker.all_objects.filter(pk=locker.pk).update(deleted_at=timezone.now() - timedelta(days=settings.RECOVERY_WINDOW_DAYS + 1))
    res = client.post(reverse('lockers:restore', args=[locker.pk]))
    assert res.status_code == 404
