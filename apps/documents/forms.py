from django import forms
from django.conf import settings
from apps.lockers.models import Locker


ALLOWED_CONTENT_TYPES = {
    'application/pdf',
    'image/png',
    'image/jpeg',
    'text/plain',
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
}
ALLOWED_EXTENSIONS = {'.pdf', '.png', '.jpg', '.jpeg', '.txt', '.docx'}


class DocumentUploadForm(forms.Form):
    locker = forms.ModelChoiceField(queryset=Locker.objects.none())
    file = forms.FileField()

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user is not None:
            self.fields['locker'].queryset = Locker.objects.filter(owner=user)

    def clean_file(self):
        f = self.cleaned_data['file']
        max_bytes = int(settings.MAX_UPLOAD_SIZE_MB) * 1024 * 1024
        if f.size > max_bytes:
            raise forms.ValidationError(f'File too large. Max size is {settings.MAX_UPLOAD_SIZE_MB} MB.')
        name = (f.name or '').lower()
        if not any(name.endswith(ext) for ext in ALLOWED_EXTENSIONS):
            raise forms.ValidationError('File type not allowed.')
        ct = (getattr(f, 'content_type', '') or '').lower()
        if ct and ct not in ALLOWED_CONTENT_TYPES:
            # some browsers send octet-stream for txt/docx; allow by extension already checked
            if ct != 'application/octet-stream':
                raise forms.ValidationError('File type not allowed.')
        return f
