from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import OuterRef, Subquery
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.audit.services import log_event
from .forms import AddFriendForm, AddMemberForm, GroupForm
from .models import Friend, Group, GroupMembership


def _member_group_or_404(request, pk):
    """Group details are only visible to authorized members."""
    group = get_object_or_404(Group, pk=pk)
    membership = group.membership_for(request.user)
    if membership is None:
        raise Http404()
    return group, membership


def _manageable_group_or_404(request, pk):
    group = get_object_or_404(Group, pk=pk)
    if not group.can_manage_members(request.user):
        raise Http404()
    return group


@login_required
def index(request):
    friends = request.user.friends_entries.select_related('friend')
    role_subquery = GroupMembership.objects.filter(
        group=OuterRef('pk'), user=request.user,
    ).values('role')[:1]
    groups = (
        Group.objects.filter(memberships__user=request.user)
        .annotate(my_role=Subquery(role_subquery))
        .distinct()
    )
    return render(request, 'contacts/index.html', {'friends': friends, 'groups': groups})


@login_required
def add_friend(request):
    if request.method == 'POST':
        form = AddFriendForm(request.POST, user=request.user)
        if form.is_valid():
            friend = Friend.objects.create(user=request.user, friend=form.friend)
            log_event(request, 'friend.add', actor=request.user, metadata={'friend_id': friend.friend_id})
            messages.success(request, 'Friend added.')
            return redirect('contacts:index')
    else:
        form = AddFriendForm(user=request.user)
    return render(request, 'contacts/add_friend.html', {'form': form})


@login_required
@require_POST
def remove_friend(request, pk):
    friend = get_object_or_404(Friend, pk=pk, user=request.user)
    friend_id = friend.friend_id
    friend.delete()
    log_event(request, 'friend.remove', actor=request.user, metadata={'friend_id': friend_id})
    messages.success(request, 'Friend removed.')
    return redirect('contacts:index')


@login_required
def group_create(request):
    if request.method == 'POST':
        form = GroupForm(request.POST, owner=request.user)
        if form.is_valid():
            group = form.save()
            log_event(request, 'group.create', actor=request.user, target=group, metadata={'name': group.name})
            messages.success(request, 'Group created.')
            return redirect('contacts:group_detail', pk=group.pk)
    else:
        form = GroupForm(owner=request.user)
    return render(request, 'contacts/group_form.html', {'form': form, 'title': 'Create group'})


@login_required
def group_detail(request, pk):
    group, membership = _member_group_or_404(request, pk)
    members = group.memberships.select_related('user')
    can_manage = membership.role in (GroupMembership.ROLE_OWNER, GroupMembership.ROLE_MANAGER)
    is_owner = membership.role == GroupMembership.ROLE_OWNER
    form = AddMemberForm(group=group) if can_manage else None
    return render(request, 'contacts/group_detail.html', {
        'group': group,
        'members': members,
        'membership': membership,
        'can_manage': can_manage,
        'is_owner': is_owner,
        'form': form,
    })


@login_required
def group_edit(request, pk):
    group = get_object_or_404(Group, pk=pk, owner=request.user)
    if request.method == 'POST':
        form = GroupForm(request.POST, instance=group, owner=request.user)
        if form.is_valid():
            form.save()
            log_event(request, 'group.update', actor=request.user, target=group, metadata={'name': group.name})
            messages.success(request, 'Group updated.')
            return redirect('contacts:group_detail', pk=group.pk)
    else:
        form = GroupForm(instance=group, owner=request.user)
    return render(request, 'contacts/group_form.html', {'form': form, 'title': 'Rename group', 'group': group})


@login_required
def group_delete(request, pk):
    group = get_object_or_404(Group, pk=pk, owner=request.user)
    if request.method == 'POST':
        name = group.name
        group_id = group.pk
        group.delete()
        log_event(request, 'group.delete', actor=request.user, metadata={'group_id': group_id, 'name': name})
        messages.success(request, 'Group deleted.')
        return redirect('contacts:index')
    return render(request, 'contacts/group_delete.html', {'group': group})


@login_required
@require_POST
def member_add(request, pk):
    group = _manageable_group_or_404(request, pk)
    form = AddMemberForm(request.POST, group=group)
    if form.is_valid():
        membership = GroupMembership.objects.create(group=group, user=form.member, role=GroupMembership.ROLE_MEMBER)
        log_event(request, 'group.member.add', actor=request.user, target=group, metadata={
            'group_id': group.pk, 'member_id': membership.user_id,
        })
        messages.success(request, 'Member added.')
    else:
        for errors in form.errors.values():
            for error in errors:
                messages.error(request, error)
    return redirect('contacts:group_detail', pk=group.pk)


@login_required
@require_POST
def member_remove(request, pk, membership_id):
    group = _manageable_group_or_404(request, pk)
    membership = get_object_or_404(GroupMembership, pk=membership_id, group=group)
    requester = group.membership_for(request.user)
    if membership.role == GroupMembership.ROLE_OWNER:
        raise Http404()
    # Managers can only remove regular members; owners can remove managers too.
    if requester.role == GroupMembership.ROLE_MANAGER and membership.role != GroupMembership.ROLE_MEMBER:
        raise Http404()
    member_id = membership.user_id
    membership.delete()
    log_event(request, 'group.member.remove', actor=request.user, target=group, metadata={
        'group_id': group.pk, 'member_id': member_id,
    })
    messages.success(request, 'Member removed.')
    return redirect('contacts:group_detail', pk=group.pk)


@login_required
@require_POST
def member_role(request, pk, membership_id):
    group = get_object_or_404(Group, pk=pk, owner=request.user)
    membership = get_object_or_404(GroupMembership, pk=membership_id, group=group)
    if membership.role == GroupMembership.ROLE_OWNER:
        raise Http404()
    action = request.POST.get('action')
    if action == 'promote' and membership.role == GroupMembership.ROLE_MEMBER:
        membership.role = GroupMembership.ROLE_MANAGER
    elif action == 'demote' and membership.role == GroupMembership.ROLE_MANAGER:
        membership.role = GroupMembership.ROLE_MEMBER
    else:
        raise Http404()
    membership.save(update_fields=['role'])
    log_event(request, 'group.member.role', actor=request.user, target=group, metadata={
        'group_id': group.pk, 'member_id': membership.user_id, 'role': membership.role,
    })
    messages.success(request, 'Member role updated.')
    return redirect('contacts:group_detail', pk=group.pk)
