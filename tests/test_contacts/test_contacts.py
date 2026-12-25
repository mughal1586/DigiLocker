import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

from apps.audit.models import AuditEvent
from apps.contacts.models import Friend, Group, GroupMembership
from apps.documents.models import Document
from apps.lockers.models import Locker
from apps.sharing.models import user_can_access_document

User = get_user_model()


def make_user(name, verified=True):
    return User.objects.create_user(
        username=name, email=f'{name}@example.com', password='StrongPass123!', email_verified=verified,
    )


@pytest.mark.django_db
def test_friend_add_and_remove(client):
    alice, bob = make_user('alice'), make_user('bob')
    client.force_login(alice)
    res = client.post(reverse('contacts:add_friend'), {'email': bob.email})
    assert res.status_code == 302
    friend = Friend.objects.get(user=alice, friend=bob)
    assert AuditEvent.objects.filter(action='friend.add').exists()
    # bob cannot remove alice's friend entry
    client.force_login(bob)
    res = client.post(reverse('contacts:remove_friend', args=[friend.pk]))
    assert res.status_code == 404
    assert Friend.objects.filter(pk=friend.pk).exists()
    # alice can remove
    client.force_login(alice)
    res = client.post(reverse('contacts:remove_friend', args=[friend.pk]))
    assert res.status_code == 302
    assert not Friend.objects.exists()


@pytest.mark.django_db
def test_friend_validation_rejects_self_unverified_unknown_duplicate(client):
    alice, bob = make_user('alice'), make_user('bob')
    make_user('unv', verified=False)
    client.force_login(alice)
    for email in [alice.email, 'unv@example.com', 'nobody@example.com']:
        res = client.post(reverse('contacts:add_friend'), {'email': email})
        assert res.status_code == 200
        assert not Friend.objects.exists()
    assert client.post(reverse('contacts:add_friend'), {'email': bob.email}).status_code == 302
    res = client.post(reverse('contacts:add_friend'), {'email': bob.email})
    assert res.status_code == 200
    assert Friend.objects.count() == 1


@pytest.mark.django_db
def test_create_group_owner_membership_and_duplicate_name(client):
    alice, bob = make_user('alice'), make_user('bob')
    client.force_login(alice)
    res = client.post(reverse('contacts:group_create'), {'name': 'Family', 'description': 'Close family'})
    assert res.status_code == 302
    group = Group.objects.get(owner=alice, name='Family')
    membership = GroupMembership.objects.get(group=group, user=alice)
    assert membership.role == GroupMembership.ROLE_OWNER
    # duplicate name for same owner rejected (case-insensitive)
    res = client.post(reverse('contacts:group_create'), {'name': 'family', 'description': 'dupe'})
    assert res.status_code == 200
    assert Group.objects.filter(owner=alice).count() == 1
    # another user may use the same group name
    client.force_login(bob)
    res = client.post(reverse('contacts:group_create'), {'name': 'Family', 'description': 'Bob family'})
    assert res.status_code == 302
    assert Group.objects.filter(name='Family').count() == 2


@pytest.mark.django_db
def test_group_visibility_only_for_members(client):
    alice, bob, stranger = make_user('alice'), make_user('bob'), make_user('stranger')
    group = Group.objects.create(owner=alice, name='Family')
    GroupMembership.objects.create(group=group, user=alice, role='owner')
    GroupMembership.objects.create(group=group, user=bob, role='member')
    client.force_login(bob)
    assert client.get(reverse('contacts:group_detail', args=[group.pk])).status_code == 200
    client.force_login(stranger)
    assert client.get(reverse('contacts:group_detail', args=[group.pk])).status_code == 404
    client.logout()
    res = client.get(reverse('contacts:group_detail', args=[group.pk]))
    assert res.status_code == 302
    assert reverse('accounts:login') in res.url
    # strangers do not see the group in their index
    client.force_login(stranger)
    res = client.get(reverse('contacts:index'))
    assert b'No groups yet.' in res.content
    assert reverse('contacts:group_detail', args=[group.pk]).encode() not in res.content


@pytest.mark.django_db
def test_member_management_permissions(client):
    owner, manager, member, outsider = make_user('owner'), make_user('manager'), make_user('member'), make_user('outsider')
    group = Group.objects.create(owner=owner, name='Team')
    GroupMembership.objects.create(group=group, user=owner, role='owner')
    GroupMembership.objects.create(group=group, user=manager, role='manager')
    GroupMembership.objects.create(group=group, user=member, role='member')

    # manager can add a verified member
    client.force_login(manager)
    res = client.post(reverse('contacts:member_add', args=[group.pk]), {'email': outsider.email})
    assert res.status_code == 302
    assert GroupMembership.objects.filter(group=group, user=outsider, role='member').exists()

    # manager cannot remove another manager or the owner
    manager_membership = GroupMembership.objects.get(group=group, user=manager)
    owner_membership = GroupMembership.objects.get(group=group, user=owner)
    member_membership = GroupMembership.objects.get(group=group, user=member)
    assert client.post(reverse('contacts:member_remove', args=[group.pk, manager_membership.pk])).status_code == 404
    assert client.post(reverse('contacts:member_remove', args=[group.pk, owner_membership.pk])).status_code == 404
    # manager can remove a regular member
    assert client.post(reverse('contacts:member_remove', args=[group.pk, member_membership.pk])).status_code == 302
    assert not GroupMembership.objects.filter(pk=member_membership.pk).exists()

    # regular member cannot add anyone
    client.force_login(outsider)
    res = client.post(reverse('contacts:member_add', args=[group.pk]), {'email': member.email})
    assert res.status_code == 404
    # outsider cannot add
    client.force_login(member)
    res = client.post(reverse('contacts:member_add', args=[group.pk]), {'email': member.email})
    assert res.status_code == 404


@pytest.mark.django_db
def test_only_owner_promotes_and_demotes(client):
    owner, manager, member = make_user('owner'), make_user('manager'), make_user('member')
    group = Group.objects.create(owner=owner, name='Team')
    GroupMembership.objects.create(group=group, user=owner, role='owner')
    GroupMembership.objects.create(group=group, user=manager, role='manager')
    mm = GroupMembership.objects.create(group=group, user=member, role='member')
    om = GroupMembership.objects.get(group=group, user=owner)

    # manager cannot promote
    client.force_login(manager)
    res = client.post(reverse('contacts:member_role', args=[group.pk, mm.pk]), {'action': 'promote'})
    assert res.status_code == 404
    mm.refresh_from_db()
    assert mm.role == 'member'

    # owner promotes member to manager, cannot change own role
    client.force_login(owner)
    res = client.post(reverse('contacts:member_role', args=[group.pk, mm.pk]), {'action': 'promote'})
    assert res.status_code == 302
    mm.refresh_from_db()
    assert mm.role == 'manager'
    assert client.post(reverse('contacts:member_role', args=[group.pk, om.pk]), {'action': 'demote'}).status_code == 404
    # owner demotes
    res = client.post(reverse('contacts:member_role', args=[group.pk, mm.pk]), {'action': 'demote'})
    assert res.status_code == 302
    mm.refresh_from_db()
    assert mm.role == 'member'


@pytest.mark.django_db
def test_only_owner_renames_and_deletes_group(client):
    owner, manager = make_user('owner'), make_user('manager')
    group = Group.objects.create(owner=owner, name='Team', description='desc')
    GroupMembership.objects.create(group=group, user=owner, role='owner')
    GroupMembership.objects.create(group=group, user=manager, role='manager')

    # non-owner cannot edit or delete even as manager
    client.force_login(manager)
    assert client.get(reverse('contacts:group_edit', args=[group.pk])).status_code == 404
    assert client.get(reverse('contacts:group_delete', args=[group.pk])).status_code == 404
    assert client.post(reverse('contacts:group_delete', args=[group.pk])).status_code == 404
    group.refresh_from_db()
    assert group.name == 'Team'

    # owner rename
    client.force_login(owner)
    res = client.post(reverse('contacts:group_edit', args=[group.pk]), {'name': 'Team 2', 'description': 'updated'})
    assert res.status_code == 302
    group.refresh_from_db()
    assert group.name == 'Team 2'
    assert group.description == 'updated'

    # delete requires confirmation POST
    res = client.get(reverse('contacts:group_delete', args=[group.pk]))
    assert res.status_code == 200
    assert Group.objects.filter(pk=group.pk).exists()
    res = client.post(reverse('contacts:group_delete', args=[group.pk]))
    assert res.status_code == 302
    assert not Group.objects.exists()
    assert not GroupMembership.objects.exists()


@pytest.mark.django_db
def test_group_membership_does_not_grant_document_access(client):
    owner, member = make_user('owner'), make_user('member')
    locker = Locker.objects.create(owner=owner, name='Private')
    doc = Document.objects.create(
        owner=owner, locker=locker, original_name='secret.txt', content_type='text/plain',
        size_bytes=3, sha256='x', is_encrypted=False,
    )
    group = Group.objects.create(owner=owner, name='Team')
    GroupMembership.objects.create(group=group, user=owner, role='owner')
    GroupMembership.objects.create(group=group, user=member, role='member')
    # membership alone grants no document access
    assert user_can_access_document(member, doc) is False
    assert user_can_access_document(member, doc, need='download') is False
    client.force_login(member)
    assert client.get(reverse('documents:download', args=[doc.pk])).status_code == 404
    # no sharing records were created by group membership
    assert doc.shares.count() == 0
