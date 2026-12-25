from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.core.files.base import ContentFile

from apps.lockers.models import Locker
from .forms import DocumentUploadForm
from .models import Document
from .services import encrypt_bytes, decrypt_bytes, sha256_hex
from apps.audit.services import log_event
from apps.notifications.models import Notification
from apps.notifications.services import notify
from apps.sharing.models import user_can_access_document
from apps.temporary_access.models import consume_temporary_access, temporary_access_denial_reason


@login_required
def index(request):
    docs = Document.objects.filter(owner=request.user).select_related('locker')
    return render(request, 'documents/index.html', {'documents': docs})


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
            encrypted = encrypt_bytes(raw)
            doc = Document(
                owner=request.user,
                locker=locker,
                original_name=f.name[:255],
                content_type=getattr(f, 'content_type', 'application/octet-stream')[:120],
                size_bytes=f.size,
                sha256=sha256_hex(raw),
                is_encrypted=True,
            )
            doc.stored_file.save('upload.bin', ContentFile(encrypted), save=False)
            doc.save()
            log_event(request, 'document.upload', actor=request.user, target=doc, metadata={'locker_id': locker.pk, 'name': doc.original_name})
            messages.success(request, 'Document uploaded and encrypted.')
            return redirect('lockers:detail', pk=locker.pk)
    else:
        form = DocumentUploadForm(user=request.user, initial=initial)
    return render(request, 'documents/upload.html', {'form': form})


@login_required
def download(request, pk):
    doc = get_object_or_404(Document, pk=pk)
    if not user_can_access_document(request.user, doc, need='download'):
        reason = temporary_access_denial_reason(request.user, doc)
        if reason:
            return render(request, 'temporary_access/access_denied.html', {'reason': reason}, status=403)
        raise Http404()
    try:
        with doc.stored_file.open('rb') as fh:
            data = fh.read()
        content = decrypt_bytes(data) if doc.is_encrypted else data
    except Exception:
        messages.error(request, 'Unable to download this file.')
        return redirect('lockers:detail', pk=doc.locker_id)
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
    resp['Content-Disposition'] = f'attachment; filename="{doc.original_name}"'
    return resp


@login_required
def delete(request, pk):
    doc = get_object_or_404(Document, pk=pk, owner=request.user)
    if request.method == 'POST':
        locker_id = doc.locker_id
        name = doc.original_name
        doc_id = doc.pk
        doc.stored_file.delete(save=False)
        doc.delete()
        log_event(request, 'document.delete', actor=request.user, metadata={'document_id': doc_id, 'name': name, 'locker_id': locker_id})
        messages.success(request, 'Document deleted.')
        return redirect('lockers:detail', pk=locker_id)
    return render(request, 'documents/delete.html', {'doc': doc})
