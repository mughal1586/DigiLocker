import hashlib

from django.db import migrations


def compute_hash(event):
    payload = '|'.join([
        event.prev_hash or '',
        str(event.actor_id or ''),
        event.action,
        event.target_type,
        event.target_id,
        str(event.ip_address or ''),
        event.user_agent or '',
        event.created_at.isoformat() if event.created_at else '',
        str(event.metadata),
    ])
    return hashlib.sha256(payload.encode()).hexdigest()


def rehash_existing_events(apps, schema_editor):
    """Recompute the chain after adding ip_address/user_agent to the hashed payload."""
    AuditEvent = apps.get_model('audit', 'AuditEvent')
    previous_hash = ''
    for event in AuditEvent.objects.order_by('id').iterator():
        event.prev_hash = previous_hash
        event.entry_hash = compute_hash(event)
        event.save(update_fields=['prev_hash', 'entry_hash'])
        previous_hash = event.entry_hash


class Migration(migrations.Migration):

    dependencies = [
        ('audit', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(rehash_existing_events, migrations.RunPython.noop),
    ]
