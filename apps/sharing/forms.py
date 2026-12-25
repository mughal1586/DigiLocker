from django import forms
from django.contrib.auth import get_user_model
from django.db.models import Q
from django.utils import timezone

from apps.documents.models import Document
from apps.lockers.models import Locker
from .models import Share, active_shares, effective_document_permission, effective_locker_permission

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
        self.is_reshare = False
        if user is not None:
            doc_ids = set(Document.objects.filter(owner=user, locker__deleted_at__isnull=True).values_list('pk', flat=True))
            locker_ids = set(Locker.objects.filter(owner=user).values_list('pk', flat=True))
            for share in active_shares().filter(
                recipient=user, permission=Share.PERM_RESHARE, document__isnull=False,
            ).select_related('document', 'document__locker'):
                doc = share.document
                if doc.pk not in doc_ids and effective_document_permission(user, doc) == Share.PERM_RESHARE:
                    doc_ids.add(doc.pk)
            for share in active_shares().filter(
                recipient=user, permission=Share.PERM_RESHARE, locker__isnull=False,
            ).select_related('locker'):
                locker = share.locker
                if locker.pk not in locker_ids and effective_locker_permission(user, locker) == Share.PERM_RESHARE:
                    locker_ids.add(locker.pk)
            self.fields['document'].queryset = Document.objects.filter(pk__in=doc_ids, locker__deleted_at__isnull=True).select_related('locker').order_by('original_name')
            self.fields['locker'].queryset = Locker.objects.filter(pk__in=locker_ids).order_by('name')

    def clean(self):
        cleaned = super().clean()
        document = cleaned.get('document')
        locker = cleaned.get('locker')
        if not document and not locker:
            raise forms.ValidationError('Choose a document or a locker to share.')
        if document and locker:
            raise forms.ValidationError('Share either a single document or a whole locker, not both.')

        target = document or locker
        target_owner_id = document.owner_id if document else locker.owner_id
        self.is_reshare = target_owner_id != self.user.id
        if self.is_reshare:
            if document and effective_document_permission(self.user, document) != Share.PERM_RESHARE:
                raise forms.ValidationError('You no longer have permission to re-share this document.')
            if locker and effective_locker_permission(self.user, locker) != Share.PERM_RESHARE:
                raise forms.ValidationError('You no longer have permission to re-share this locker.')

        email = (cleaned.get('recipient_email') or '').lower().strip()
        recipient = User.objects.filter(email__iexact=email, email_verified=True).first()
        if recipient is None:
            raise forms.ValidationError('No verified user exists with this email address.')
        if recipient.pk == self.user.pk:
            raise forms.ValidationError('You cannot share with yourself.')
        if recipient.pk == target_owner_id:
            raise forms.ValidationError('You cannot share an item with its owner.')

        permission = cleaned.get('permission')
        if self.is_reshare and permission not in Share.RESHARE_GRANTABLE:
            raise forms.ValidationError('Re-sharing cannot grant re-share permission. Choose view, download, or edit.')
        if self.is_reshare and permission_rank_exceeds(permission, Share.PERM_RESHARE):
            raise forms.ValidationError('You cannot grant more permission than you have.')

        expires_at = cleaned.get('expires_at')
        if expires_at and expires_at <= timezone.now():
            raise forms.ValidationError('Expiry time must be in the future.')
        target_filter = {'document': document, 'locker': locker}
        if Share.objects.filter(owner=self.user, recipient=recipient, revoked_at__isnull=True,
                                expires_at__isnull=True, **target_filter).exists():
            raise forms.ValidationError('An active share already exists for this recipient and item.')
        cleaned['recipient'] = recipient
        cleaned['target_owner_id'] = target_owner_id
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


def permission_rank_exceeds(permission, max_permission) -> bool:
    from .models import permission_rank
    return permission_rank(permission) > permission_rank(max_permission)


class SharePermissionForm(forms.Form):
    permission = forms.ChoiceField(choices=Share.PERMISSION_CHOICES)

    def __init__(self, *args, share=None, allow_reshare=True, **kwargs):
        super().__init__(*args, **kwargs)
        self.share = share
        self.allow_reshare = allow_reshare
        choices = Share.PERMISSION_CHOICES if allow_reshare else [
            (v, l) for v, l in Share.PERMISSION_CHOICES if v in Share.RESHARE_GRANTABLE
        ]
        self.fields['permission'].choices = choices
        if share is not None:
            self.fields['permission'].initial = share.permission

    def clean_permission(self):
        permission = self.cleaned_data['permission']
        if not self.allow_reshare and permission not in Share.RESHARE_GRANTABLE:
            raise forms.ValidationError('Choose view, download, or edit.')
        return permission
