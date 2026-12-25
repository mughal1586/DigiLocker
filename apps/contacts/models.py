from django.conf import settings
from django.db import models
from django.db.models import F, Q


class Friend(models.Model):
    """A registered user added to another user's friends list."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='friends_entries')
    friend = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='friended_by_entries')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['friend__username']
        constraints = [
            models.UniqueConstraint(fields=['user', 'friend'], name='unique_friend_pair'),
            models.CheckConstraint(condition=~Q(user=F('friend')), name='friend_not_self'),
        ]

    def __str__(self):
        return f'{self.user} -> {self.friend}'


class Group(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='owned_groups')
    name = models.CharField(max_length=80)
    description = models.TextField(blank=True, max_length=500)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']
        constraints = [
            models.UniqueConstraint(fields=['owner', 'name'], name='unique_group_name_per_owner'),
        ]

    def __str__(self):
        return self.name

    def membership_for(self, user):
        if not user or not user.is_authenticated:
            return None
        return self.memberships.filter(user=user).first()

    def can_view(self, user) -> bool:
        return self.membership_for(user) is not None

    def can_manage_members(self, user) -> bool:
        membership = self.membership_for(user)
        return membership is not None and membership.role in (GroupMembership.ROLE_OWNER, GroupMembership.ROLE_MANAGER)

    def is_owner(self, user) -> bool:
        return bool(user and user.is_authenticated and self.owner_id == user.id)


class GroupMembership(models.Model):
    ROLE_OWNER = 'owner'
    ROLE_MANAGER = 'manager'
    ROLE_MEMBER = 'member'
    ROLE_CHOICES = [
        (ROLE_OWNER, 'Owner'),
        (ROLE_MANAGER, 'Manager'),
        (ROLE_MEMBER, 'Member'),
    ]

    group = models.ForeignKey(Group, on_delete=models.CASCADE, related_name='memberships')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='group_memberships')
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default=ROLE_MEMBER)
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['role', 'user__username']
        constraints = [
            models.UniqueConstraint(fields=['group', 'user'], name='unique_group_membership'),
        ]

    def __str__(self):
        return f'{self.user} in {self.group} ({self.role})'
