from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.hashers import check_password
from django.core.cache import cache
from django.db import transaction
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.http import content_disposition_header
from django.views.decorators.http import require_POST

from apps.audit.services import log_event
from apps.documents.services import decrypt_bytes, sha256_hex
from .forms import SecureLinkForm
from .models import SecureLink


@login_required
def index(request):
    links = SecureLink.objects.filter(owner=request.user).select_related('document')
    return render(request, 'links/index.html', {'links': links})


@login_required
def create(request):
    if request.method == 'POST':
        form = SecureLinkForm(request.POST, user=request.user)
        if form.is_valid():
            link = form.save(owner=request.user)
            log_event(request, 'link.create', actor=request.user, target=link.document, metadata={
                'link_id': link.pk, 'document_id': link.document_id, 'max_uses': link.max_uses,
            })
            messages.success(request, 'Secure link created.')
            return redirect('links:index')
    else:
        initial = {}
        if request.GET.get('document'):
            initial['document'] = request.GET['document']
        form = SecureLinkForm(user=request.user, initial=initial)
    return render(request, 'links/create.html', {'form': form})


@login_required
@require_POST
def revoke(request, pk):
    link = get_object_or_404(SecureLink, pk=pk, owner=request.user)
    if link.revoked_at is None:
        link.revoked_at = timezone.now()
        link.save(update_fields=['revoked_at'])
        log_event(request, 'link.revoke', actor=request.user, target=link.document, metadata={'link_id': link.pk})
        messages.success(request, 'Secure link revoked.')
    return redirect('links:index')


def _session_key(link) -> str:
    return f'link_access_{link.pk}'


def _link_target_available(link) -> bool:
    doc = link.document
    if doc is None or doc.deleted_at is not None:
        return False
    if doc.locker.deleted_at is not None:
        return False
    return True


def _get_active_link(token):
    link = SecureLink.objects.filter(token=token).select_related('document', 'document__locker').first()
    if link is None or not link.is_active or not _link_target_available(link):
        return None
    return link


LINK_REASON_INVALID = 'This link is invalid or no longer exists.'
LINK_REASON_REVOKED = 'This link has been revoked.'
LINK_REASON_EXPIRED = 'This link has expired.'
LINK_REASON_EXHAUSTED = 'This link has reached its maximum number of uses.'
LINK_REASON_UNAVAILABLE = 'The document is no longer available.'


def _denial_reason(link_or_token):
    """Return a safe, non-sensitive reason why a public link cannot be used."""
    link = link_or_token
    if isinstance(link, str):
        link = SecureLink.objects.filter(token=link).select_related('document', 'document__locker').first()
    if link is None:
        return LINK_REASON_INVALID
    if link.revoked_at is not None:
        return LINK_REASON_REVOKED
    if link.is_expired:
        return LINK_REASON_EXPIRED
    if link.is_exhausted:
        return LINK_REASON_EXHAUSTED
    if not _link_target_available(link):
        return LINK_REASON_UNAVAILABLE
    return LINK_REASON_INVALID


def public_link_view(request, token):
    link = SecureLink.objects.filter(token=token).select_related('document', 'document__locker').first()
    if link is None or not link.is_active or not _link_target_available(link):
        return render(request, 'links/public_denied.html', {
            'reason': _denial_reason(link),
        }, status=404)
    if link.has_password and not request.session.get(_session_key(link)):
        error = None
        if request.method == 'POST':
            ip = request.META.get('REMOTE_ADDR', 'unknown')
            fail_key = f'link_pw_fail:{link.token}:{ip}'
            attempts = cache.get(fail_key, 0)
            if attempts >= 5:
                log_event(request, 'link.password_throttled', metadata={'link_id': link.pk})
                return render(request, 'links/public_password.html', {
                    'link': link,
                    'error': 'Too many failed attempts. Please try again in 15 minutes.',
                }, status=429)
            password = request.POST.get('password', '')
            if check_password(password, link.password_hash):
                cache.delete(fail_key)
                request.session[_session_key(link)] = True
                return redirect('public_links:public_link', token=link.token)
            cache.set(fail_key, attempts + 1, 15 * 60)
            error = 'Incorrect password. Please try again.'
            log_event(request, 'link.password_failed', metadata={'link_id': link.pk})
        return render(request, 'links/public_password.html', {'link': link, 'error': error})
    return render(request, 'links/public_document.html', {'link': link})


def public_link_download(request, token):
    link = _get_active_link(token)
    if link is None:
        return render(request, 'links/public_denied.html', {
            'reason': _denial_reason(token),
        }, status=404)
    if link.has_password and not request.session.get(_session_key(link)):
        return redirect('public_links:public_link', token=link.token)
    doc = link.document
    try:
        with doc.stored_file.open('rb') as fh:
            data = fh.read()
        content = decrypt_bytes(data) if doc.is_encrypted else data
    except Exception:
        log_event(request, 'link.download_failed', target=doc, metadata={'link_id': link.pk, 'document_id': doc.pk})
        return render(request, 'links/public_denied.html', {
            'reason': LINK_REASON_UNAVAILABLE,
        }, status=404)
    if sha256_hex(content) != doc.sha256:
        log_event(request, 'document.integrity_failed', target=doc, metadata={'link_id': link.pk, 'document_id': doc.pk})
        return render(request, 'links/public_denied.html', {
            'reason': LINK_REASON_UNAVAILABLE,
        }, status=404)
    with transaction.atomic():
        locked = SecureLink.objects.select_for_update().filter(pk=link.pk).select_related('document', 'document__locker').first()
        if locked is None or not locked.is_active or not _link_target_available(locked):
            return render(request, 'links/public_denied.html', {
                'reason': _denial_reason(locked or token),
            }, status=404)
        locked.used_count += 1
        locked.save(update_fields=['used_count'])
        doc = locked.document
    log_event(request, 'link.access', target=doc, metadata={
        'link_id': link.pk, 'document_id': doc.pk, 'used_count': locked.used_count,
    })
    resp = HttpResponse(content, content_type=doc.content_type or 'application/octet-stream')
    resp['Content-Disposition'] = content_disposition_header(True, doc.original_name)
    resp['X-Content-Type-Options'] = 'nosniff'
    return resp
