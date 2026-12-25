from django import forms
from django.contrib.auth import get_user_model
from django.utils import timezone

from apps.documents.models import Document
from apps.lockers.models import Locker
from .models import Share

User = get_user_model()


class ShareForm(forms.Form):
    document = forms.ModelChoiceField(queryset=Document.objects.none(), required=False, label='Document')
    locker = forms.ModelChoiceField(queryset=Locker.objects.none(), required=False, label='Locker (whole)')
    recipient_email = forms.EmailField(label='Recipient email')
    permission = forms.ChoiceField(choices=Share.PERMISSION_CHOICES, initial=Share.PERM_VIEW)
    expires_at = forms.DateTimeField(
        required=False,
        label='Expires at (optional)',
        widget=forms.DateTimeInput(attrs={'type': 'datetime-local'}, format='%Y-%m-%dT%H:%M'),
        input_formats=['%Y-%m-%dT%H:%M', '%Y-%m-%d %H:%M'],
    )

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        if user is not None:
            self.fields['document'].queryset = Document.objects.filter(owner=user, locker__deleted_at__isnull=True)
            self.fields['locker'].queryset = Locker.objects.filter(owner=user)

    def clean(self):
        cleaned = super().clean()
        document = cleaned.get('document')
        locker = cleaned.get('locker')
        if not document and not locker:
            raise forms.ValidationError('Choose a document or a locker to share.')
        if document and locker:
            raise forms.ValidationError('Share either a single document or a whole locker, not both.')
        email = (cleaned.get('recipient_email') or '').lower().strip()
        recipient = User.objects.filter(email__iexact=email, email_verified=True).first()
        if recipient is None:
            raise forms.ValidationError('No verified user exists with this email address.')
        if recipient.pk == self.user.pk:
            raise forms.ValidationError('You cannot share with yourself.')
        expires_at = cleaned.get('expires_at')
        if expires_at and expires_at <= timezone.now():
            raise forms.ValidationError('Expiry time must be in the future.')
        if Share.objects.filter(owner=self.user, recipient=recipient, revoked_at__isnull=True,
                                expires_at__isnull=True, document=document, locker=locker).exists():
            raise forms.ValidationError('An active share already exists for this recipient and item.')
        cleaned['recipient'] = recipient
        return cleaned

    def save(self):
        return Share.objects.create(
            owner=self.user,
            recipient=self.cleaned_data['recipient'],
            document=self.cleaned_data.get('document'),
            locker=self.cleaned_data.get('locker'),
            permission=self.cleaned_data['permission'],
            expires_at=self.cleaned_data.get('expires_at'),
        )
