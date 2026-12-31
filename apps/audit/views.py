from datetime import date

from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import render
from django.urls import reverse

from apps.documents.models import Document
from apps.lockers.models import Locker
from .models import AuditEvent
from .services import verify_chain


def visible_events(user):
    """Staff see all events; regular users see their own actions and events on resources they own."""
    if user.is_staff:
        return AuditEvent.objects.all()
    doc_ids = [str(pk) for pk in Document.all_objects.filter(owner=user).values_list('pk', flat=True)]
    locker_ids = [str(pk) for pk in Locker.all_objects.filter(owner=user).values_list('pk', flat=True)]
    query = Q(actor=user)
    if doc_ids:
        query |= Q(target_type='Document', target_id__in=doc_ids)
    if locker_ids:
        query |= Q(target_type='Locker', target_id__in=locker_ids)
    return AuditEvent.objects.filter(query)


@login_required
def index(request):
    events = visible_events(request.user)
    action = (request.GET.get('action') or '').strip()
    target_type = (request.GET.get('target_type') or '').strip()
    date_from = (request.GET.get('date_from') or '').strip()
    date_to = (request.GET.get('date_to') or '').strip()
    q = (request.GET.get('q') or '').strip()
    if action:
        events = events.filter(action__icontains=action)
    if target_type:
        events = events.filter(target_type=target_type)
    for raw, lookup in ((date_from, 'created_at__date__gte'), (date_to, 'created_at__date__lte')):
        if raw:
            try:
                parsed = date.fromisoformat(raw)
            except ValueError:
                parsed = None
            if parsed is not None:
                events = events.filter(**{lookup: parsed})
    if q:
        events = events.filter(
            Q(action__icontains=q) | Q(target_type__icontains=q) | Q(target_id__iexact=q)
        )
    action_choices = list(visible_events(request.user).values_list('action', flat=True).distinct().order_by('action'))
    metadata_map = {str(e.pk): e.metadata for e in visible_events(request.user) if e.metadata}
    verify_params = request.GET.copy()
    verify_params['verify'] = '1'
    context = {
        'events': events.select_related('actor')[:200],
        'action': action,
        'action_choices': action_choices,
        'target_type': target_type,
        'date_from': date_from,
        'date_to': date_to,
        'q': q,
        'target_types': ['Document', 'Locker', 'User', 'Share', 'TemporaryAccess', 'SecureLink'],
        'is_staff_view': request.user.is_staff,
        'verify_url': f"{reverse('audit:index')}?{verify_params.urlencode()}",
        'audit_meta_map': metadata_map,
    }
    # Chain verification covers every event in the system, so it is a staff-only
    # integrity check (regular users only see their own scoped subset).
    if request.GET.get('verify') == '1' and request.user.is_staff:
        context['chain_result'] = verify_chain()
    return render(request, 'audit/index.html', context)
