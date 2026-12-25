from django import forms
from django.contrib.auth.hashers import make_password
from django.utils import timezone

from apps.documents.models import Document
from .models import SecureLink


class SecureLinkForm(forms.Form):
    document = forms.ModelChoiceField(queryset=Document.objects.none())
    expires_at = forms.DateTimeField(
        label='Expires at',
        widget=forms.DateTimeInput(attrs={'type': 'datetime-local'}, format='%Y-%m-%dT%H:%M'),
        input_formats=['%Y-%m-%dT%H:%M', '%Y-%m-%d %H:%M'],
    )
    max_uses = forms.IntegerField(min_value=1, max_value=10000, initial=1, label='Maximum uses')
    password = forms.CharField(
        required=False,
        widget=forms.PasswordInput(),
        label='Password (optional)',
        help_text='If set, visitors must enter this password before downloading.',
    )

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user is not None:
            self.fields['document'].queryset = Document.objects.filter(owner=user, locker__deleted_at__isnull=True)

    def clean_expires_at(self):
        value = self.cleaned_data['expires_at']
        if value <= timezone.now():
            raise forms.ValidationError('Expiry must be in the future.')
        return value

    def save(self, owner):
        password = self.cleaned_data.get('password') or ''
        return SecureLink.objects.create(
            owner=owner,
            document=self.cleaned_data['document'],
            expires_at=self.cleaned_data['expires_at'],
            max_uses=self.cleaned_data['max_uses'],
            password_hash=make_password(password) if password else '',
        )
