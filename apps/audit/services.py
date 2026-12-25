import hashlib
import threading

from django.conf import settings
from django.db import transaction
from django.db.models import Q
from .models import AuditEvent

# Serialize hash-chain appends so concurrent requests cannot fork the chain
# (SQLite ignores SELECT ... FOR UPDATE, so an in-process lock guards writes).
_CHAIN_LOCK = threading.Lock()


def get_client_ip(request):
    # Only trust proxy forwarding headers when explicitly enabled; otherwise a
    # client could forge the IP recorded in the audit log.
    if getattr(settings, 'TRUST_X_FORWARDED_FOR', False):
        xff = request.META.get('HTTP_X_FORWARDED_FOR')
        if xff:
            return xff.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR')


def log_event(request, action: str, *, actor=None, target=None, metadata=None):
    actor = actor or (request.user if getattr(request, 'user', None) and request.user.is_authenticated else None)
    target_type = ''
    target_id = ''
    if target is not None:
        target_type = target.__class__.__name__
        target_id = str(getattr(target, 'pk', ''))
    with _CHAIN_LOCK, transaction.atomic():
        prev = AuditEvent.objects.order_by('-id').first()
        event = AuditEvent(
            actor=actor,
            action=action,
            target_type=target_type,
            target_id=target_id,
            ip_address=get_client_ip(request) if request else None,
            user_agent=(request.META.get('HTTP_USER_AGENT', '')[:500] if request else ''),
            metadata=metadata or {},
            prev_hash=prev.entry_hash if prev else '',
        )
        # Created timestamp is set on first save; then compute and store the chain hash.
        event.save()
        event.entry_hash = event.compute_hash()
        event.save(update_fields=['entry_hash'])
    return event


def verify_chain() -> dict:
    """Recompute the audit hash chain from the first event onward."""
    previous_hash = ''
    checked = 0
    for event in AuditEvent.objects.order_by('id').iterator():
        expected = event.compute_hash()
        if event.prev_hash != previous_hash or event.entry_hash != expected:
            return {'valid': False, 'checked': checked, 'first_bad_id': event.pk}
        previous_hash = event.entry_hash
        checked += 1
    return {'valid': True, 'checked': checked, 'first_bad_id': None}
