from .models import AuditEvent


def get_client_ip(request):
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
    # need created_at for hash; save twice minimally or compute after save using auto time
    event.save()
    event.entry_hash = event.compute_hash()
    event.save(update_fields=['entry_hash'])
    return event
