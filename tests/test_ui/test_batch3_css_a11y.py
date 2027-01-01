import pytest
from pathlib import Path


def read(rel):
    return Path(rel).read_text()


def test_tailwind_cdn_removed_and_local_css_linked():
    base = read('templates/base.html')
    assert 'cdn.tailwindcss.com' not in base
    assert 'tailwind.config =' not in base
    assert 'href="{% static \'css/app.css\' %}"' in base
    assert 'href="{% static \'favicon.ico\' %}"' in base
    assert Path('tailwind.config.js').exists()
    assert Path('tailwind.input.css').exists()
    assert Path('static/css/app.css').exists()
    assert Path('static/favicon.ico').exists()


def test_focus_visible_rule_added():
    base_css = read('static/css/base.css')
    assert 'a:focus-visible' in base_css


def test_mobile_drawer_escape_closes_menu():
    js = read('static/js/theme-init.js')
    assert "e.key === 'Escape'" in js


def test_hover_only_action_wrappers_no_longer_hidden():
    for rel in ('templates/lockers/index.html', 'templates/lockers/detail.html'):
        text = read(rel)
        assert 'opacity-0 group-hover:opacity-100' not in text
    idx = read('templates/lockers/index.html')
    assert 'aria-label="Edit locker"' in idx
    assert 'aria-label="Delete locker"' in idx
    detail = read('templates/lockers/detail.html')
    assert 'aria-label="Preview document"' in detail
    assert 'aria-label="Download document"' in detail


def test_table_headers_have_scope_col():
    import re
    files = [
        'templates/audit/index.html',
        'templates/documents/index.html',
        'templates/documents/trash.html',
        'templates/links/index.html',
        'templates/lockers/shared_detail.html',
        'templates/lockers/trash.html',
        'templates/sharing/index.html',
        'templates/temporary_access/index.html',
    ]
    for rel in files:
        text = read(rel)
        ths = re.findall(r'<th[\s>][^>]*>', text)
        assert ths, (rel, 'no table headers found')
        for th in ths:
            assert 'scope="col"' in th, (rel, th)


def test_missing_labels_added():
    cg = read('templates/contacts/group_detail.html')
    assert 'for="id_add_member_email"' in cg
    prof = read('templates/accounts/profile.html')
    assert 'for="id_mfa_password"' in prof


@pytest.mark.django_db
def test_audit_metadata_dialog_renders_event_metadata(client):
    from django.contrib.auth import get_user_model
    from django.urls import reverse
    from apps.audit.services import log_event

    U = get_user_model()
    staff = U.objects.create_user(
        username='metastaff', email='metastaff@example.com', password='StrongPass123!',
        email_verified=True, is_staff=True,
    )
    event = log_event(None, 'document.download', actor=staff, metadata={'source': 'test'})
    client.force_login(staff)
    html = client.get(reverse('audit:index')).content.decode()
    assert 'data-meta-toggle' in html
    assert 'data-event-id="%d"' % event.pk in html
    assert 'audit-meta-map' in html
    assert str(event.pk) in html
    start = html.index('id="audit-meta-map"')
    end = html.index('</script>', start)
    payload = html[start:end]
    assert str(event.pk) in payload
    assert 'test' in payload


def test_destructive_action_forms_have_data_confirm():
    checks = [
        ('templates/sharing/index.html', 'data-confirm="Revoke this share?'),
        ('templates/temporary_access/index.html', 'data-confirm="Revoke this temporary access grant?"'),
        ('templates/contacts/index.html', 'data-confirm="Remove this friend?'),
        ('templates/contacts/group_detail.html', 'data-confirm="Remove this member from the group?"'),
        ('templates/links/index.html', 'data-confirm="Revoke this secure link?'),
        ('templates/accounts/profile.html', 'data-confirm="Disable multi-factor authentication?'),
        ('templates/accounts/profile.html', 'data-confirm="Sign out all other sessions?'),
        ('templates/accounts/profile.html', 'data-confirm="Sign out this session?"'),
        ('templates/notifications/index.html', 'data-confirm="Mark all notifications as read?"'),
    ]
    for rel, needle in checks:
        assert needle in read(rel), (rel, needle)
    base = read('templates/base.html')
    assert 'id="confirm-dialog"' in base
    assert 'data-confirm-cancel' in base
    assert 'data-confirm-ok' in base
    ui_js = read('static/js/ui.js')
    assert "form.hasAttribute('data-confirm')" in ui_js


def test_toast_region_and_loading_state_present():
    base = read('templates/base.html')
    assert 'id="toast-region"' in base
    assert 'aria-live="polite"' in base
    ui_js = read('static/js/ui.js')
    assert "setTimeout(function () { el.remove(); }, 5000)" in ui_js
    assert "buttons[i].disabled = true;" in ui_js
    assert "buttons[i].textContent = 'Submitting…';" in ui_js


def test_touch_target_utility_and_small_controls():
    # The .touch-target utility (44px minimum, only below the sm breakpoint) is defined
    # in the Tailwind input / built CSS.
    for rel in ['tailwind.input.css', 'static/css/app.css']:
        css = read(rel)
        assert '.touch-target' in css
        assert 'min-height: 44px' in css
    base_css = read('static/css/base.css')
    assert '.btn.hidden { display: none; }' in base_css
    base = read('templates/base.html')
    # Icon-only controls in base.html got the touch-target class
    assert 'p-1.5 -ml-1 rounded-lg text-slate-400 hover:text-slate-100 hover:bg-white/[0.03] touch-target' in base
    # A sample of templates with small controls now carry touch-target
    for rel, needle in [
        ('templates/lockers/index.html', 'btn btn-ghost btn-sm px-3.5 touch-target'),
        ('templates/lockers/detail.html', 'class="block touch-target"'),
        ('templates/documents/index.html', 'class="text-[11px] text-slate-400 hover:text-brand-400 transition-colors px-2 touch-target"'),
        ('templates/accounts/login.html', 'text-[14px] mt-2 touch-target'),
        ('templates/sharing/index.html', 'touch-target">Revoke'),
    ]:
        assert needle in read(rel), (rel, needle)
