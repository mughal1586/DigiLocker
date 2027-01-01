from datetime import date, timedelta

from cryptography.fernet import InvalidToken
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.files.base import ContentFile
from django.db.models import Q
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import content_disposition_header
from django.views.decorators.http import require_POST

from apps.audit.services import log_event
from apps.lockers.models import Locker
from apps.notifications.models import Notification
from apps.notifications.services import notify
from apps.sharing.models import user_can_access_document
from apps.temporary_access.models import consume_temporary_access, temporary_access_denial_reason
from .forms import DocumentEditForm, DocumentUploadForm
from .models import Document
from .services import EncryptionError, encrypt_bytes, decrypt_bytes, sha256_hex


class DocumentIntegrityError(Exception):
    pass


def _read_verified_content(doc):
    try:
        with doc.stored_file.open('rb') as fh:
            data = fh.read()
        content = decrypt_bytes(data) if doc.is_encrypted else data
    except (EncryptionError, InvalidToken, FileNotFoundError, OSError, ValueError) as exc:
        raise DocumentIntegrityError('Could not decrypt stored file.') from exc
    if sha256_hex(content) != doc.sha256:
        raise DocumentIntegrityError('Stored content hash does not match the expected hash.')
    return content


def _recovery_cutoff():
    days = int(getattr(settings, 'RECOVERY_WINDOW_DAYS', 30))
    return timezone.now() - timedelta(days=days)


@login_required
def index(request):
    docs = Document.objects.filter(owner=request.user, locker__deleted_at__isnull=True).select_related('locker')
    q = (request.GET.get('q') or '').strip()
    file_type = (request.GET.get('file_type') or '').strip()
    locker_category = (request.GET.get('locker_category') or '').strip()
    date_from = (request.GET.get('date_from') or '').strip()
    date_to = (request.GET.get('date_to') or '').strip()
    if q:
        docs = docs.filter(Q(original_name__icontains=q) | Q(locker__name__icontains=q))
    ext_map = {
        'pdf': ['.pdf'],
        'image': ['.png', '.jpg', '.jpeg'],
        'text': ['.txt'],
        'word': ['.docx'],
    }
    if file_type in ext_map:
        cond = Q()
        for ext in ext_map[file_type]:
            cond |= Q(original_name__iendswith=ext)
        docs = docs.filter(cond)
    if locker_category in dict(Locker.CATEGORY_CHOICES):
        docs = docs.filter(locker__category=locker_category)
    for raw, lookup in ((date_from, 'uploaded_at__date__gte'), (date_to, 'uploaded_at__date__lte')):
        if raw:
            try:
                parsed = date.fromisoformat(raw)
            except ValueError:
                parsed = None
            if parsed is not None:
                docs = docs.filter(**{lookup: parsed})
    return render(request, 'documents/index.html', {
        'documents': docs,
        'q': q,
        'file_type': file_type,
        'locker_category': locker_category,
        'date_from': date_from,
        'date_to': date_to,
        'file_types': [('pdf', 'PDF'), ('image', 'Images'), ('text', 'Text'), ('word', 'Word')],
        'categories': Locker.CATEGORY_CHOICES,
    })


@login_required
def upload(request):
    initial = {}
    locker_id = request.GET.get('locker') or request.POST.get('locker')
    if locker_id:
        locker = Locker.objects.filter(pk=locker_id, owner=request.user).first()
        if locker:
            initial['locker'] = locker
    if request.method == 'POST':
        form = DocumentUploadForm(request.POST, request.FILES, user=request.user)
        if form.is_valid():
            f = form.cleaned_data['file']
            locker = form.cleaned_data['locker']
            if locker.owner_id != request.user.id:
                raise Http404()
            raw = f.read()
            try:
                encrypted = encrypt_bytes(raw)
            except EncryptionError:
                log_event(request, 'document.encryption_failed', actor=request.user, metadata={
                    'locker_id': locker.pk, 'name': f.name[:255],
                })
                form.add_error('file', 'File could not be encrypted because server encryption is not configured.')
                return render(request, 'documents/upload.html', {
                    'form': form,
                    'max_upload_size_mb': settings.MAX_UPLOAD_SIZE_MB,
                })
            ext = ''
            lower_name = (f.name or '').lower()
            for e in ('.pdf', '.png', '.jpg', '.jpeg', '.txt', '.docx'):
                if lower_name.endswith(e):
                    ext = e
                    break
            ext_ct = {
                '.pdf': 'application/pdf',
                '.png': 'image/png',
                '.jpg': 'image/jpeg',
                '.jpeg': 'image/jpeg',
                '.txt': 'text/plain',
                '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            }.get(ext, (getattr(f, 'content_type', '') or 'application/octet-stream'))
            doc = Document(
                owner=request.user,
                locker=locker,
                original_name=f.name[:255],
                content_type=ext_ct[:120],
                size_bytes=f.size,
                sha256=sha256_hex(raw),
                is_encrypted=True,
            )
            doc.stored_file.save('upload.bin', ContentFile(encrypted), save=False)
            doc.save()
            log_event(request, 'document.upload', actor=request.user, target=doc, metadata={'locker_id': locker.pk, 'name': doc.original_name})
            messages.success(request, 'Document uploaded, encrypted, and integrity-protected.')
            return redirect('lockers:detail', pk=locker.pk)
    else:
        form = DocumentUploadForm(user=request.user, initial=initial)
    return render(request, 'documents/upload.html', {
        'form': form,
        'max_upload_size_mb': settings.MAX_UPLOAD_SIZE_MB,
    })


@login_required
def detail(request, pk):
    doc = get_object_or_404(Document.objects.select_related('locker'), pk=pk)
    if not user_can_access_document(request.user, doc, need='view'):
        reason = temporary_access_denial_reason(request.user, doc)
        if reason:
            return render(request, 'temporary_access/access_denied.html', {'reason': reason}, status=403)
        raise Http404()
    is_owner = doc.owner_id == request.user.id
    if not is_owner:
        log_event(request, 'document.view', actor=request.user, target=doc, metadata={'name': doc.original_name})
        notify(
            doc.owner,
            Notification.KIND_DOCUMENT_ACTIVITY,
            'Document viewed',
            f'Another user viewed "{doc.original_name}" from your locker.',
            link=reverse('notifications:index'),
        )
    return render(request, 'documents/detail.html', {
        'doc': doc,
        'is_owner': is_owner,
        'can_download': user_can_access_document(request.user, doc, need='download'),
        'can_edit': user_can_access_document(request.user, doc, need='edit'),
        'can_reshare': user_can_access_document(request.user, doc, need='reshare'),
        'can_preview': doc.can_preview,
        'back_url': reverse('lockers:detail', args=[doc.locker_id]) if is_owner else reverse('sharing:index'),
    })


@login_required
def preview(request, pk):
    doc = get_object_or_404(Document.objects.select_related('locker'), pk=pk)
    if not user_can_access_document(request.user, doc, need='view'):
        reason = temporary_access_denial_reason(request.user, doc)
        if reason:
            return render(request, 'temporary_access/access_denied.html', {'reason': reason}, status=403)
        raise Http404()
    if not doc.can_preview:
        messages.info(request, 'Preview is not available for this file type. Download it to view.')
        return redirect('documents:detail', pk=doc.pk)
    try:
        content = _read_verified_content(doc)
    except DocumentIntegrityError:
        log_event(request, 'document.integrity_failed', actor=request.user, target=doc, metadata={'document_id': doc.pk})
        messages.error(request, 'Document integrity check failed. The file may have been altered.')
        return redirect('documents:index')
    log_event(request, 'document.preview', actor=request.user, target=doc, metadata={
        'document_id': doc.pk, 'name': doc.original_name,
    })
    consumed = consume_temporary_access(request.user, doc)
    if consumed:
        log_event(request, 'temp_access.use', actor=request.user, target=doc, metadata={'grant_id': consumed.pk, 'document_id': doc.pk})
    resp = HttpResponse(content, content_type=doc.content_type)
    resp['Content-Disposition'] = content_disposition_header(False, f'preview-{doc.original_name}')
    resp['X-Content-Type-Options'] = 'nosniff'
    return resp


@login_required
def download(request, pk):
    doc = get_object_or_404(Document.objects.select_related('locker'), pk=pk)
    if not user_can_access_document(request.user, doc, need='download'):
        reason = temporary_access_denial_reason(request.user, doc)
        if reason:
            return render(request, 'temporary_access/access_denied.html', {'reason': reason}, status=403)
        raise Http404()
    try:
        content = _read_verified_content(doc)
    except DocumentIntegrityError:
        log_event(request, 'document.integrity_failed', actor=request.user, target=doc, metadata={'document_id': doc.pk})
        messages.error(request, 'Document integrity check failed. The file may have been altered.')
        return redirect('documents:index')
    consumed = consume_temporary_access(request.user, doc)
    log_event(request, 'document.download', actor=request.user, target=doc, metadata={
        'name': doc.original_name,
        'temp_access_id': consumed.pk if consumed else None,
    })
    if consumed:
        log_event(request, 'temp_access.use', actor=request.user, target=doc, metadata={
            'grant_id': consumed.pk, 'document_id': doc.pk,
        })
    if doc.owner_id != request.user.id:
        notify(
            doc.owner,
            Notification.KIND_DOCUMENT_ACTIVITY,
            'Document downloaded',
            f'Another user downloaded "{doc.original_name}" from your locker.',
            link=reverse('notifications:index'),
        )
    resp = HttpResponse(content, content_type=doc.content_type or 'application/octet-stream')
    resp['Content-Disposition'] = content_disposition_header(True, doc.original_name)
    resp['X-Content-Type-Options'] = 'nosniff'
    return resp


@login_required
def delete(request, pk):
    doc = get_object_or_404(Document, pk=pk, owner=request.user)
    if request.method == 'POST':
        locker_id = doc.locker_id
        name = doc.original_name
        doc_id = doc.pk
        doc.deleted_at = timezone.now()
        doc.save(update_fields=['deleted_at'])
        log_event(request, 'document.delete', actor=request.user, target=doc, metadata={'document_id': doc_id, 'name': name, 'locker_id': locker_id, 'soft_delete': True})
        days = int(getattr(settings, 'RECOVERY_WINDOW_DAYS', 30))
        messages.success(request, f'Document moved to trash. You can restore it within {days} days.')
        return redirect('lockers:detail', pk=locker_id)
    return render(request, 'documents/delete.html', {'doc': doc, 'is_owner': doc.owner_id == request.user.id})


@login_required
def trash(request):
    cutoff = _recovery_cutoff()
    documents = Document.all_objects.filter(
        owner=request.user, deleted_at__isnull=False, deleted_at__gte=cutoff,
    ).select_related('locker').order_by('-deleted_at')
    days = int(getattr(settings, 'RECOVERY_WINDOW_DAYS', 30))
    return render(request, 'documents/trash.html', {'documents': documents, 'recovery_days': days})


@login_required
@require_POST
def restore(request, pk):
    cutoff = _recovery_cutoff()
    doc = get_object_or_404(
        Document.all_objects, pk=pk, owner=request.user, deleted_at__isnull=False, deleted_at__gte=cutoff,
    )
    doc.deleted_at = None
    doc.save(update_fields=['deleted_at'])
    log_event(request, 'document.restore', actor=request.user, target=doc, metadata={'document_id': doc.pk, 'name': doc.original_name})
    messages.success(request, 'Document restored.')
    return redirect('documents:detail', pk=doc.pk)

@login_required
def edit(request, pk):
    doc = get_object_or_404(Document.objects.select_related('locker'), pk=pk)
    if not user_can_access_document(request.user, doc, need='edit'):
        raise Http404()
    is_owner = doc.owner_id == request.user.id
    if request.method == 'POST':
        form = DocumentEditForm(request.POST, original_name=doc.original_name)
        if form.is_valid():
            old_name = doc.original_name
            doc.original_name = form.cleaned_data['original_name']
            doc.save(update_fields=['original_name'])
            log_event(request, 'document.update', actor=request.user, target=doc, metadata={
                'document_id': doc.pk, 'old_name': old_name, 'new_name': doc.original_name,
            })
            if not is_owner:
                notify(
                    doc.owner,
                    Notification.KIND_DOCUMENT_ACTIVITY,
                    'Document edited',
                    f'A user with edit permission renamed "{old_name}".',
                    link=reverse('notifications:index'),
                )
            messages.success(request, 'Document updated.')
            return redirect('documents:detail', pk=doc.pk)
    else:
        form = DocumentEditForm(initial={'original_name': doc.original_name}, original_name=doc.original_name)
    return render(request, 'documents/edit.html', {'form': form, 'doc': doc})
