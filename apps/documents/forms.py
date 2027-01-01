import codecs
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
        ext = next((e for e in ALLOWED_EXTENSIONS if name.endswith(e)), None)
        if ext is None:
            raise forms.ValidationError('File type not allowed.')
        ct = (getattr(f, 'content_type', '') or '').lower()
        if ct and ct not in ALLOWED_CONTENT_TYPES:
            # some browsers send octet-stream for txt/docx; allow by extension already checked
            if ct != 'application/octet-stream':
                raise forms.ValidationError('File type not allowed.')

        # Content-based verification so a renamed file cannot bypass type checks.
        head = f.read(8192)
        f.seek(0)
        if ext == '.pdf' and not head.startswith(b'%PDF-'):
            raise forms.ValidationError('File content does not match a PDF document.')
        if ext == '.png' and not head.startswith(b'\x89PNG\r\n\x1a\n'):
            raise forms.ValidationError('File content does not match a PNG image.')
        if ext in ('.jpg', '.jpeg') and not head.startswith(b'\xff\xd8\xff'):
            raise forms.ValidationError('File content does not match a JPEG image.')
        if ext == '.docx' and not head.startswith(b'PK\x03\x04'):
            raise forms.ValidationError('File content does not match a DOCX document.')
        if ext == '.txt':
            if b'\x00' in head:
                raise forms.ValidationError('Text file contains invalid binary content.')
            try:
                codecs.getincrementaldecoder('utf-8')().decode(head, final=False)
            except UnicodeDecodeError:
                raise forms.ValidationError('Text file must be valid UTF-8 text.')
        return f


class DocumentEditForm(forms.Form):
    original_name = forms.CharField(max_length=255, label='File name')

    def __init__(self, *args, original_name=None, **kwargs):
        super().__init__(*args, **kwargs)
        self._original_name = original_name or ''

    def clean_original_name(self):
        name = (self.cleaned_data['original_name'] or '').strip()
        if not name:
            raise forms.ValidationError('Enter a file name.')
        if any(ch in name for ch in ('/', '\\', '\x00', '\n', '\r')):
            raise forms.ValidationError('File name contains invalid characters.')
        if self._original_name:
            import os
            orig_ext = os.path.splitext(self._original_name.lower())[1]
            new_ext = os.path.splitext(name.lower())[1]
            if not orig_ext:
                raise forms.ValidationError('The original file name must include an extension.')
            if new_ext != orig_ext:
                raise forms.ValidationError(f'Keep the original file extension ({orig_ext}).')
        return name[:255]
