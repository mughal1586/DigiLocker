from django import forms
from django.contrib.auth import get_user_model

from .models import Group

User = get_user_model()


class AddFriendForm(forms.Form):
    email = forms.EmailField(label='User email')

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        self.friend = None

    def clean_email(self):
        email = self.cleaned_data['email'].lower().strip()
        friend = User.objects.filter(email__iexact=email, email_verified=True).first()
        if friend is None:
            raise forms.ValidationError('No verified user exists with this email address.')
        if friend.pk == self.user.pk:
            raise forms.ValidationError('You cannot add yourself as a friend.')
        if self.user.friends_entries.filter(friend=friend).exists():
            raise forms.ValidationError('This user is already in your friends list.')
        self.friend = friend
        return email


class GroupForm(forms.ModelForm):
    class Meta:
        model = Group
        fields = ['name', 'description']
        widgets = {
            'name': forms.TextInput(attrs={'maxlength': 80}),
            'description': forms.Textarea(attrs={'rows': 3, 'maxlength': 500}),
        }

    def __init__(self, *args, owner=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.owner = owner

    def clean_name(self):
        name = self.cleaned_data['name'].strip()
        if not name:
            raise forms.ValidationError('Enter a group name.')
        qs = Group.objects.filter(owner=self.owner, name__iexact=name)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError('You already have a group with this name.')
        return name

    def save(self, commit=True):
        group = super().save(commit=False)
        if self.owner is not None and group.owner_id is None:
            group.owner = self.owner
        if commit:
            group.save()
            if self.owner is not None:
                from .models import GroupMembership
                GroupMembership.objects.get_or_create(group=group, user=self.owner, defaults={'role': GroupMembership.ROLE_OWNER})
        return group


class AddMemberForm(forms.Form):
    email = forms.EmailField(label='Member email')

    def __init__(self, *args, group=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.group = group
        self.member = None

    def clean_email(self):
        email = self.cleaned_data['email'].lower().strip()
        member = User.objects.filter(email__iexact=email, email_verified=True).first()
        if member is None:
            raise forms.ValidationError('No verified user exists with this email address.')
        if self.group.memberships.filter(user=member).exists():
            raise forms.ValidationError('This user is already a member of the group.')
        self.member = member
        return email
