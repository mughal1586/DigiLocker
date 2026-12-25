from datetime import timedelta

from django import forms
from django.contrib.auth import get_user_model
from django.utils import timezone

from apps.documents.models import Document
from apps.lockers.models import Locker
from .models import TemporaryAccess

User = get_user_model()

DURATION_CHOICES = [
    ('1h', '1 hour'),
    ('24h', '24 hours'),
    ('7d', '7 days'),
    ('custom', 'Custom expiry date & time'),
]


class TemporaryAccessForm(forms.Form):
    document = forms.ModelChoiceField(queryset=Document.objects.none(), required=False, label='Document')
    locker = forms.ModelChoiceField(queryset=Locker.objects.none(), required=False, label='Locker (whole)')
    recipient_email = forms.EmailField(label='Recipient email')
    permission = forms.ChoiceField(choices=TemporaryAccess.PERMISSION_CHOICES, initial=TemporaryAccess.PERM_VIEW)
    duration = forms.ChoiceField(choices=DURATION_CHOICES, initial='24h', label='Access duration')
    custom_expires_at = forms.DateTimeField(
        required=False,
        label='Custom expiry',
        widget=forms.DateTimeInput(attrs={'type': 'datetime-local'}, format='%Y-%m-%dT%H:%M'),
        input_formats=['%Y-%m-%dT%H:%M', '%Y-%m-%d %H:%M'],
    )
    one_time = forms.BooleanField(required=False, label='One-time access (invalidated after first use)')

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        self.expires_at = None
        if user is not None:
            self.fields['document'].queryset = Document.objects.filter(owner=user, locker__deleted_at__isnull=True)
            self.fields['locker'].queryset = Locker.objects.filter(owner=user)

    def clean(self):
        cleaned = super().clean()
        document = cleaned.get('document')
        locker = cleaned.get('locker')
        if not document and not locker:
            raise forms.ValidationError('Choose a document or a locker.')
        if document and locker:
            raise forms.ValidationError('Choose either a document or a locker, not both.')

        email = (cleaned.get('recipient_email') or '').lower().strip()
        recipient = User.objects.filter(email__iexact=email, email_verified=True).first()
        if recipient is None:
            raise forms.ValidationError('No verified user exists with this email address.')
        if recipient.pk == self.user.pk:
            raise forms.ValidationError('You cannot grant temporary access to yourself.')
        cleaned['recipient'] = recipient

        duration = cleaned.get('duration')
        now = timezone.now()
        if duration == 'custom':
            expires_at = cleaned.get('custom_expires_at')
            if not expires_at:
                self.add_error('custom_expires_at', 'Choose an expiry date and time.')
                return cleaned
        else:
            delta = {
                '1h': timedelta(hours=1),
                '24h': timedelta(hours=24),
                '7d': timedelta(days=7),
            }[duration]
            expires_at = now + delta
        if expires_at <= now:
            self.add_error('custom_expires_at', 'Expiry must be in the future.')
            return cleaned
        if TemporaryAccess.objects.filter(
            owner=self.user, recipient=recipient, revoked_at__isnull=True,
            expires_at__gt=now, document=document, locker=locker,
        ).exists():
            raise forms.ValidationError('An active temporary grant already exists for this recipient and item.')
        self.expires_at = expires_at
        cleaned['expires_at'] = expires_at
        return cleaned

    def save(self):
        return TemporaryAccess.objects.create(
            owner=self.user,
            recipient=self.cleaned_data['recipient'],
            document=self.cleaned_data.get('document'),
            locker=self.cleaned_data.get('locker'),
            permission=self.cleaned_data['permission'],
            expires_at=self.expires_at,
            one_time=self.cleaned_data.get('one_time', False),
        )
