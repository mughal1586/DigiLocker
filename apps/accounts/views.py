from django.contrib import messages
from django.contrib.auth import login, logout, get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import (
    LoginView, LogoutView, PasswordChangeView, PasswordChangeDoneView,
    PasswordResetView, PasswordResetDoneView, PasswordResetConfirmView, PasswordResetCompleteView,
)
from django.contrib.sessions.models import Session
from django.core.cache import cache
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import (
    RegisterForm, LoginForm, ProfileForm, StyledPasswordChangeForm, OTPForm, ResendVerificationForm,
    DeactivateAccountForm, DeleteAccountForm,
)
from .mfa import generate_secret, encrypt_secret, verify_code, provisioning_uri, qr_data_uri
from .emails import send_verification_email
from .tokens import user_from_uidb64, check_email_verification_token
from .throttle import clear_failures, is_locked, lockout_remaining, record_failure
from apps.audit.services import log_event
from apps.notifications.models import Notification
from apps.notifications.services import notify, handle_successful_login, handle_failed_login

User = get_user_model()

LOCKOUT_MESSAGE = 'Too many failed sign-in attempts. Please try again later.'
MFA_MAX_FAILED_ATTEMPTS = 5
MFA_FAILURE_WINDOW_SECONDS = 15 * 60


class UserLoginView(LoginView):
    template_name = 'accounts/login.html'
    authentication_form = LoginForm
    redirect_authenticated_user = True

    def post(self, request, *args, **kwargs):
        identifier = (request.POST.get('username') or '').strip()[:150]
        if identifier and is_locked(identifier):
            form = self.get_form()
            remaining = lockout_remaining(identifier)
            minutes = max(1, int((remaining.total_seconds() if remaining else 0) // 60) + 1)
            form.add_error(None, f'{LOCKOUT_MESSAGE} Try again in about {minutes} minute(s).')
            log_event(request, 'auth.login.failed', metadata={'username': identifier, 'locked': True})
            handle_failed_login(request, identifier)
            return self.render_to_response(self.get_context_data(form=form))
        return super().post(request, *args, **kwargs)

    def form_valid(self, form):
        user = form.get_user()
        clear_failures(self.request.POST.get('username', ''))
        if user.mfa_enabled and user.mfa_secret:
            # Don't complete login yet; require MFA.
            self.request.session['mfa_pending_user_id'] = user.pk
            self.request.session['mfa_next'] = self.get_success_url()
            logout(self.request)
            self.request.session['mfa_pending_user_id'] = user.pk
            self.request.session['mfa_next'] = self.get_success_url()
            log_event(self.request, 'auth.login.mfa_challenge', actor=user)
            return redirect('accounts:mfa_verify')
        user = form.get_user()
        if not user.email_verified:
            log_event(
                self.request,
                'auth.login.failed',
                metadata={'username': user.get_username(), 'reason': 'email_not_verified'},
            )
            messages.error(self.request, 'Please verify your email address before signing in.')
            return self.render_to_response(self.get_context_data(form=form))
        response = super().form_valid(form)
        handle_successful_login(self.request, self.request.user)
        log_event(self.request, 'auth.login.success', actor=self.request.user)
        return response

    def form_invalid(self, form):
        username = form.data.get('username', '')[:150]
        log_event(self.request, 'auth.login.failed', metadata={'username': username})
        handle_failed_login(self.request, username)
        locked = record_failure(username)
        if locked:
            form.add_error(None, LOCKOUT_MESSAGE)
        return super().form_invalid(form)


class UserLogoutView(LogoutView):
    next_page = reverse_lazy('accounts:login')

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            log_event(request, 'auth.logout', actor=request.user)
        return super().dispatch(request, *args, **kwargs)


def register_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard:index')
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            # Email must be verified before the account can sign in.
            user.email_verified = False
            user.save(update_fields=['email_verified'])
            send_verification_email(request, user)
            log_event(request, 'auth.register', actor=user, metadata={'verification_email_sent': True})
            return render(request, 'accounts/verify_email_sent.html', {'email': user.email})
    else:
        form = RegisterForm()
    return render(request, 'accounts/register.html', {'form': form})


def verify_email_view(request, uidb64, token):
    user = user_from_uidb64(uidb64)
    if user is None or not check_email_verification_token(user, token):
        return render(request, 'accounts/verify_email_invalid.html', status=400)
    if not user.email_verified:
        user.email_verified = True
        user.save(update_fields=['email_verified'])
        log_event(request, 'auth.email.verified', actor=user)
    messages.success(request, 'Email verified. You can now sign in.')
    return redirect('accounts:login')


def resend_verification_view(request):
    if request.method == 'POST':
        form = ResendVerificationForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email'].lower().strip()
            user = User.objects.filter(email__iexact=email, email_verified=False, is_active=True).first()
            # Throttle resends per address to prevent verification-email bombing.
            if user is not None and cache.add(f'verify-resend:{email}', 1, 60):
                send_verification_email(request, user)
        messages.success(request, 'If that email belongs to an unverified account, a new verification link has been sent.')
        return redirect('accounts:login')
    else:
        form = ResendVerificationForm()
    return render(request, 'accounts/resend_verification.html', {'form': form})


def _user_sessions(user):
    from django.utils import timezone as tz
    sessions = []
    current_key = None
    for session in Session.objects.filter(expire_date__gt=tz.now()).order_by('-expire_date'):
        try:
            data = session.get_decoded()
        except Exception:
            continue
        if str(data.get('_auth_user_id')) != str(user.pk):
            continue
        sessions.append({
            'key': session.session_key,
            'short_key': session.session_key[:12],
            'expire_date': session.expire_date,
        })
    return sessions


def _revoke_user_sessions(user, keep_key=None):
    """Delete all persisted sessions belonging to ``user`` except ``keep_key``."""
    removed = 0
    for s in list(Session.objects.all()):
        if keep_key and s.session_key == keep_key:
            continue
        try:
            data = s.get_decoded()
        except Exception:
            continue
        if str(data.get('_auth_user_id')) == str(user.pk):
            s.delete()
            removed += 1
    return removed


@login_required
def profile_view(request):
    if request.method == 'POST':
        old_email = request.user.email
        form = ProfileForm(request.POST, instance=request.user)
        if form.is_valid():
            user = form.save(commit=False)
            email_changed = (user.email or '').lower().strip() != (old_email or '').lower().strip()
            if email_changed:
                user.email_verified = False
                user.save()
                send_verification_email(request, user)
                log_event(request, 'auth.email.change_requested', actor=user, metadata={'old_email': old_email, 'new_email': user.email})
                notify(
                    user,
                    Notification.KIND_SECURITY,
                    'Email address changed',
                    'Your DigiLocker email address was changed. Verify the new address to sign in again.',
                    link=reverse('accounts:login'),
                    is_security=True,
                )
                # The account is unverified again; terminate every active session.
                _revoke_user_sessions(user)
                logout(request)
                messages.info(request, 'Email changed. Please verify your new email address before signing in again.')
                return render(request, 'accounts/verify_email_sent.html', {'email': user.email})
            user.save()
            messages.success(request, 'Profile updated.')
            return redirect('accounts:profile')
    else:
        form = ProfileForm(instance=request.user)
    current_key = request.session.session_key
    sessions = []
    for s in _user_sessions(request.user):
        s['is_current'] = s['key'] == current_key
        sessions.append(s)
    return render(request, 'accounts/profile.html', {'form': form, 'sessions': sessions})


@login_required
@require_POST
def revoke_session_view(request, session_key):
    session = Session.objects.filter(session_key=session_key).first()
    if session is not None:
        try:
            data = session.get_decoded()
        except Exception:
            data = {}
        if str(data.get('_auth_user_id')) == str(request.user.pk):
            session.delete()
            log_event(request, 'auth.session.revoked', actor=request.user, metadata={'session_key_prefix': session_key[:8]})
            messages.success(request, 'Session signed out.')
            if session_key == request.session.session_key:
                logout(request)
                return redirect('accounts:login')
    else:
        messages.info(request, 'Session was already signed out.')
    return redirect('accounts:profile')


@login_required
@require_POST
def revoke_other_sessions_view(request):
    removed = _revoke_user_sessions(request.user, keep_key=request.session.session_key)
    log_event(request, 'auth.sessions.revoked_others', actor=request.user, metadata={'count': removed})
    messages.success(request, f'Signed out {removed} other session(s).')
    return redirect('accounts:profile')


def _purge_account_content(user):
    """Remove encrypted files and user-owned content while keeping audit events."""
    from apps.documents.models import Document
    from apps.lockers.models import Locker
    from apps.links.models import SecureLink
    from apps.sharing.models import Share
    from apps.temporary_access.models import TemporaryAccess
    from apps.contacts.models import Friend, Group, GroupMembership
    from apps.notifications.models import KnownDevice, Notification, NotificationPreference

    for doc in Document.all_objects.filter(owner=user):
        if doc.stored_file:
            try:
                doc.stored_file.delete(save=False)
            except Exception:
                pass
    SecureLink.objects.filter(owner=user).delete()
    Share.objects.filter(owner=user).delete()
    Share.objects.filter(recipient=user).delete()
    TemporaryAccess.objects.filter(owner=user).delete()
    TemporaryAccess.objects.filter(recipient=user).delete()
    Document.all_objects.filter(owner=user).delete()
    Locker.all_objects.filter(owner=user).delete()
    GroupMembership.objects.filter(user=user).delete()
    Friend.objects.filter(user=user).delete()
    Friend.objects.filter(friend=user).delete()
    Group.objects.filter(owner=user).delete()
    KnownDevice.objects.filter(user=user).delete()
    Notification.objects.filter(user=user).delete()
    NotificationPreference.objects.filter(user=user).delete()


@login_required
def deactivate_account_view(request):
    if request.method == 'POST':
        form = DeactivateAccountForm(request.POST)
        if form.is_valid():
            if not request.user.check_password(form.cleaned_data['password']):
                form.add_error('password', 'Incorrect password.')
            else:
                user = request.user
                user.is_active = False
                user.deactivated_at = timezone.now()
                user.save(update_fields=['is_active', 'deactivated_at'])
                log_event(request, 'auth.account.deactivated', actor=user)
                logout(request)
                messages.success(request, 'Your account has been deactivated and you have been signed out.')
                return redirect('accounts:login')
    else:
        form = DeactivateAccountForm()
    return render(request, 'accounts/deactivate.html', {'form': form})


@login_required
def delete_account_view(request):
    if request.method == 'POST':
        form = DeleteAccountForm(request.POST)
        if form.is_valid():
            if not request.user.check_password(form.cleaned_data['password']):
                form.add_error('password', 'Incorrect password.')
            else:
                user = request.user
                user_pk = user.pk
                log_event(request, 'auth.account.delete_requested', actor=user, metadata={'user_id': user_pk})
                _purge_account_content(user)
                user.is_active = False
                user.deactivated_at = timezone.now()
                user.deletion_requested_at = timezone.now()
                user.email_verified = False
                user.mfa_enabled = False
                user.mfa_secret = ''
                user.first_name = ''
                user.last_name = ''
                user.phone_number = ''
                user.username = f'deleted-{user_pk}'
                user.email = f'deleted-{user_pk}@deleted.invalid'
                user.set_unusable_password()
                user.save()
                log_event(request, 'auth.account.deleted', actor=user, metadata={'user_id': user_pk, 'audit_retained': True})
                logout(request)
                messages.success(request, 'Your account and encrypted files have been deleted. Audit records were retained for security and compliance.')
                return redirect('accounts:login')
    else:
        form = DeleteAccountForm()
    return render(request, 'accounts/delete_account.html', {'form': form})


class UserPasswordChangeView(PasswordChangeView):
    template_name = 'accounts/password_change.html'
    form_class = StyledPasswordChangeForm
    success_url = reverse_lazy('accounts:password_change_done')

    def form_valid(self, form):
        response = super().form_valid(form)
        log_event(self.request, 'auth.password.changed', actor=self.request.user)
        notify(
            self.request.user,
            Notification.KIND_SECURITY,
            'Password changed',
            'Your DigiLocker password was changed. If you did not do this, reset your password immediately.',
            link=reverse('accounts:profile'),
            is_security=True,
        )
        return response


class UserPasswordChangeDoneView(PasswordChangeDoneView):
    template_name = 'accounts/password_change_done.html'


class UserPasswordResetView(PasswordResetView):
    template_name = 'accounts/password_reset.html'
    email_template_name = 'accounts/password_reset_email.txt'
    subject_template_name = 'accounts/password_reset_subject.txt'
    success_url = reverse_lazy('accounts:password_reset_done')


class UserPasswordResetDoneView(PasswordResetDoneView):
    template_name = 'accounts/password_reset_done.html'


class UserPasswordResetConfirmView(PasswordResetConfirmView):
    template_name = 'accounts/password_reset_confirm.html'
    success_url = reverse_lazy('accounts:password_reset_complete')

    def form_valid(self, form):
        response = super().form_valid(form)
        if getattr(form, 'user', None) is not None:
            clear_failures(form.user.username)
            clear_failures(form.user.email)
        notify(
            form.user,
            Notification.KIND_SECURITY,
            'Password reset',
            'Your DigiLocker password was reset. If you did not do this, contact the administrator immediately.',
            link=reverse('accounts:login'),
            is_security=True,
        )
        return response


class UserPasswordResetCompleteView(PasswordResetCompleteView):
    template_name = 'accounts/password_reset_complete.html'


@login_required
def mfa_setup_view(request):
    if request.user.mfa_enabled:
        messages.info(request, 'MFA is already enabled.')
        return redirect('accounts:profile')
    secret = request.session.get('mfa_setup_secret')
    if not secret:
        secret = generate_secret()
        request.session['mfa_setup_secret'] = secret
    uri = provisioning_uri(secret, request.user.get_username())
    qr = qr_data_uri(uri)
    if request.method == 'POST':
        form = OTPForm(request.POST)
        if form.is_valid():
            if verify_code(secret, form.cleaned_data['code']):
                request.user.mfa_secret = encrypt_secret(secret)
                request.user.mfa_enabled = True
                request.user.save(update_fields=['mfa_secret', 'mfa_enabled'])
                request.session.pop('mfa_setup_secret', None)
                log_event(request, 'auth.mfa.enabled', actor=request.user)
                notify(
                    request.user,
                    Notification.KIND_SECURITY,
                    'Two-factor authentication enabled',
                    'Two-factor authentication was enabled for your account. If you did not do this, secure your account immediately.',
                    link=reverse('accounts:profile'),
                    is_security=True,
                )
                messages.success(request, 'Multi-factor authentication enabled.')
                return redirect('accounts:profile')
            form.add_error('code', 'Invalid code. Please try again.')
    else:
        form = OTPForm()
    return render(request, 'accounts/mfa_setup.html', {'form': form, 'qr': qr, 'secret': secret})


def mfa_verify_view(request):
    user_id = request.session.get('mfa_pending_user_id')
    if not user_id:
        return redirect('accounts:login')
    user = User.objects.filter(pk=user_id).first()
    if not user or not user.mfa_enabled or not user.is_active or not user.email_verified:
        request.session.pop('mfa_pending_user_id', None)
        request.session.pop('mfa_next', None)
        return redirect('accounts:login')
    fail_key = f'mfa_fail:{user.pk}'
    if cache.get(fail_key, 0) >= MFA_MAX_FAILED_ATTEMPTS:
        # Brute-force window active: do not even show the code form.
        request.session.pop('mfa_pending_user_id', None)
        request.session.pop('mfa_next', None)
        messages.error(request, 'Too many invalid authentication codes. Please sign in again later.')
        return redirect('accounts:login')
    if request.method == 'POST':
        form = OTPForm(request.POST)
        if form.is_valid():
            if verify_code(user.mfa_secret, form.cleaned_data['code']):
                cache.delete(fail_key)
                login(request, user)
                request.session.pop('mfa_pending_user_id', None)
                next_url = request.session.pop('mfa_next', None) or reverse_lazy('dashboard:index')
                log_event(request, 'auth.login.mfa_success', actor=user)
                handle_successful_login(request, user)
                messages.success(request, 'Signed in securely with MFA.')
                return redirect(next_url)
            attempts = cache.get(fail_key, 0) + 1
            cache.set(fail_key, attempts, MFA_FAILURE_WINDOW_SECONDS)
            log_event(request, 'auth.mfa.failed', actor=user, metadata={'attempts': attempts})
            if attempts >= MFA_MAX_FAILED_ATTEMPTS:
                request.session.pop('mfa_pending_user_id', None)
                request.session.pop('mfa_next', None)
                log_event(request, 'auth.mfa.throttled', actor=user, metadata={'attempts': attempts})
                messages.error(request, 'Too many invalid authentication codes. Please sign in again later.')
                return redirect('accounts:login')
            form.add_error('code', 'Invalid authentication code.')
    else:
        form = OTPForm()
    return render(request, 'accounts/mfa_verify.html', {'form': form})


@login_required
@require_POST
def theme_preference_view(request):
    """Persist the header theme toggle for signed-in users."""
    theme = (request.POST.get('theme') or '').strip().lower()
    valid = {choice[0] for choice in User._meta.get_field('theme_preference').choices}
    if theme not in valid:
        return JsonResponse({'ok': False, 'error': 'Invalid theme preference.'}, status=400)
    if request.user.theme_preference != theme:
        request.user.theme_preference = theme
        request.user.save(update_fields=['theme_preference'])
    return JsonResponse({'ok': True, 'theme': theme})


@login_required
@require_POST
def mfa_disable_view(request):
    # Disabling a second factor is a sensitive change and requires re-auth.
    if not request.user.check_password(request.POST.get('password') or ''):
        log_event(request, 'auth.mfa.disable_failed', actor=request.user)
        messages.error(request, 'Enter your current password to disable multi-factor authentication.')
        return redirect('accounts:profile')
    request.user.mfa_enabled = False
    request.user.mfa_secret = ''
    request.user.save(update_fields=['mfa_enabled', 'mfa_secret'])
    log_event(request, 'auth.mfa.disabled', actor=request.user)
    notify(
        request.user,
        Notification.KIND_SECURITY,
        'Two-factor authentication disabled',
        'Two-factor authentication was disabled for your account. If you did not do this, re-enable it immediately.',
        link=reverse('accounts:profile'),
        is_security=True,
    )
    messages.success(request, 'Multi-factor authentication disabled.')
    return redirect('accounts:profile')
