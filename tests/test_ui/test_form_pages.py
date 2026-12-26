from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone

from apps.contacts.models import Friend, Group, GroupMembership
from apps.documents.models import Document
from apps.links.models import SecureLink
from apps.lockers.models import Locker
from apps.sharing.models import Share
from apps.temporary_access.models import TemporaryAccess

User = get_user_model()


def make_user(name, **extra):
    return User.objects.create_user(
        username=name, email=f'{name}@example.com', password='StrongPass123!',
        email_verified=True, **extra,
    )


def make_document(owner, locker, name='doc.txt', deleted=False):
    return Document.all_objects.create(
        owner=owner, locker=locker, original_name=name, stored_file=f'documents/{name}',
        content_type='text/plain', size_bytes=4, sha256='0' * 64, is_encrypted=False,
        deleted_at=timezone.now() if deleted else None,
    )


def assert_action_is_post_form(html, url):
    assert f'action="{url}"' in html
    assert f'href="{url}"' not in html


@pytest.mark.django_db
def test_register_page_renders_every_required_field(client):
    res = client.get(reverse('accounts:register'))
    assert res.status_code == 200
    html = res.content.decode()
    for field in ('first_name', 'last_name', 'username', 'email', 'password1', 'password2'):
        assert f'name="{field}"' in html


@pytest.mark.django_db
def test_delete_account_page_renders_confirmation_field(client):
    user = make_user('alice')
    client.force_login(user)
    res = client.get(reverse('accounts:delete_account'))
    assert res.status_code == 200
    assert b'name="confirm"' in res.content


@pytest.mark.django_db
def test_group_detail_lists_members_and_renders_post_controls(client):
    owner, manager, member = make_user('owner'), make_user('manager'), make_user('member')
    group = Group.objects.create(owner=owner, name='Team', description='Core team')
    owner_membership = GroupMembership.objects.create(group=group, user=owner, role='owner')
    manager_membership = GroupMembership.objects.create(group=group, user=manager, role='manager')
    member_membership = GroupMembership.objects.create(group=group, user=member, role='member')

    client.force_login(owner)
    res = client.get(reverse('contacts:group_detail', args=[group.pk]))
    assert res.status_code == 200
    html = res.content.decode()
    # Members are listed (the page previously iterated an undefined context name).
    assert member.email in html and manager.email in html
    assert 'Core team' in html
    # Add-member form posts to the POST-only endpoint.
    assert_action_is_post_form(html, reverse('contacts:member_add', args=[group.pk]))
    assert f'action="{reverse("contacts:member_role", args=[group.pk, member_membership.pk])}"' in html
    assert 'name="action" value="promote"' in html
    assert f'action="{reverse("contacts:member_role", args=[group.pk, manager_membership.pk])}"' in html
    assert 'name="action" value="demote"' in html
    assert_action_is_post_form(html, reverse('contacts:member_remove', args=[group.pk, member_membership.pk]))
    assert_action_is_post_form(html, reverse('contacts:member_remove', args=[group.pk, manager_membership.pk]))
    assert reverse('contacts:member_remove', args=[group.pk, owner_membership.pk]) not in html

    # Managers can remove regular members but do not get owner-only role controls.
    client.force_login(manager)
    res = client.get(reverse('contacts:group_detail', args=[group.pk]))
    manager_html = res.content.decode()
    assert_action_is_post_form(manager_html, reverse('contacts:member_remove', args=[group.pk, member_membership.pk]))
    assert reverse('contacts:member_role', args=[group.pk, member_membership.pk]) not in manager_html

    # Contacts index lists friend identities and the caller's group role.
    Friend.objects.create(user=owner, friend=member)
    client.force_login(owner)
    index_html = client.get(reverse('contacts:index')).content.decode()
    assert member.email in index_html
    assert 'Your role: Owner' in index_html
    assert_action_is_post_form(index_html, reverse('contacts:remove_friend', args=[Friend.objects.get(user=owner).pk]))
    client.force_login(manager)
    assert 'Your role: Manager' in client.get(reverse('contacts:index')).content.decode()


@pytest.mark.django_db
def test_share_and_temporary_access_pages_render_all_form_fields(client):
    owner, recipient = make_user('owner'), make_user('recipient')
    locker = Locker.objects.create(owner=owner, name='IDs')
    doc = make_document(owner, locker)
    client.force_login(owner)

    share_html = client.get(reverse('sharing:create')).content.decode()
    for field in ('document', 'locker', 'recipient_email', 'permission', 'expires_at'):
        assert f'name="{field}"' in share_html
    res = client.post(reverse('sharing:create'), {
        'document': doc.pk, 'recipient_email': recipient.email, 'permission': 'view',
    })
    assert res.status_code == 302
    assert Share.objects.filter(document=doc, recipient=recipient, permission='view').exists()

    temp_html = client.get(reverse('temporary_access:create')).content.decode()
    for field in ('document', 'locker', 'recipient_email', 'permission', 'duration', 'custom_expires_at', 'one_time'):
        assert f'name="{field}"' in temp_html
    custom_expiry = timezone.localtime(timezone.now() + timedelta(hours=3)).strftime('%Y-%m-%dT%H:%M')
    res = client.post(reverse('temporary_access:create'), {
        'document': doc.pk, 'recipient_email': recipient.email, 'permission': 'view',
        'duration': 'custom', 'custom_expires_at': custom_expiry,
    })
    assert res.status_code == 302
    assert TemporaryAccess.objects.filter(document=doc, recipient=recipient, permission='view').exists()


@pytest.mark.django_db
def test_list_pages_render_post_actions_as_forms(client):
    owner, recipient = make_user('owner'), make_user('recipient')
    locker = Locker.objects.create(owner=owner, name='IDs')
    active_doc = make_document(owner, locker, 'active.txt')
    deleted_doc = make_document(owner, locker, 'deleted.txt', deleted=True)
    friend = Friend.objects.create(user=owner, friend=recipient)
    link = SecureLink.objects.create(owner=owner, document=active_doc, expires_at=timezone.now() + timedelta(hours=2))
    share = Share.objects.create(owner=owner, recipient=recipient, document=active_doc, permission='view')
    grant = TemporaryAccess.objects.create(
        owner=owner, recipient=recipient, document=active_doc, permission='view',
        expires_at=timezone.now() + timedelta(hours=2),
    )
    client.force_login(owner)

    assert_action_is_post_form(
        client.get(reverse('contacts:index')).content.decode(),
        reverse('contacts:remove_friend', args=[friend.pk]),
    )
    assert_action_is_post_form(
        client.get(reverse('documents:trash')).content.decode(),
        reverse('documents:restore', args=[deleted_doc.pk]),
    )
    assert_action_is_post_form(
        client.get(reverse('links:index')).content.decode(),
        reverse('links:revoke', args=[link.pk]),
    )
    assert_action_is_post_form(
        client.get(reverse('sharing:index')).content.decode(),
        reverse('sharing:revoke', args=[share.pk]),
    )
    assert_action_is_post_form(
        client.get(reverse('temporary_access:index')).content.decode(),
        reverse('temporary_access:revoke', args=[grant.pk]),
    )
