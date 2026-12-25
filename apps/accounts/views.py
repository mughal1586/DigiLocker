from django.contrib import messages
from django.contrib.auth import login, get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import (
    LoginView, LogoutView, PasswordChangeView, PasswordChangeDoneView,
    PasswordResetView, PasswordResetDoneView, PasswordResetConfirmView, PasswordResetCompleteView,
)
from django.shortcuts import redirect, render
from django.urls import reverse, reverse_lazy
from django.views.decorators.http import require_POST

from .forms import RegisterForm, LoginForm, ProfileForm, StyledPasswordChangeForm, OTPForm, ResendVerificationForm
from .mfa import generate_secret, verify_code, provisioning_uri, qr_data_uri
from .emails import send_verification_email
from .tokens import user_from_uidb64, check_email_verification_token
from apps.audit.services import log_event
from apps.notifications.models import Notification
from apps.notifications.services import notify, handle_successful_login, handle_failed_login

User = get_user_model()


class UserLoginView(LoginView):
    template_name = 'accounts/login.html'
    authentication_form = LoginForm
    redirect_authenticated_user = True

    def form_valid(self, form):
        user = form.get_user()
        if user.mfa_enabled and user.mfa_secret:
            # Don't complete login yet; require MFA.
            self.request.session['mfa_pending_user_id'] = user.pk
            self.request.session['mfa_next'] = self.get_success_url()
            from django.contrib.auth import logout
            logout(self.request)
            self.request.session['mfa_pending_user_id'] = user.pk
            self.request.session['mfa_next'] = self.get_success_url()
            log_event(self.request, 'auth.login.mfa_challenge', actor=user)
            return redirect('accounts:mfa_verify')
        response = super().form_valid(form)
        handle_successful_login(self.request, self.request.user)
        log_event(self.request, 'auth.login.success', actor=self.request.user)
        return response

    def form_invalid(self, form):
        username = form.data.get('username', '')[:150]
        log_event(self.request, 'auth.login.failed', metadata={'username': username})
        handle_failed_login(self.request, username)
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
            user = User.objects.filter(email__iexact=email, email_verified=False).first()
            if user is not None:
                send_verification_email(request, user)
        messages.success(request, 'If that email belongs to an unverified account, a new verification link has been sent.')
        return redirect('accounts:login')
    else:
        form = ResendVerificationForm()
    return render(request, 'accounts/resend_verification.html', {'form': form})


@login_required
def profile_view(request):
    if request.method == 'POST':
        form = ProfileForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Profile updated.')
            return redirect('accounts:profile')
    else:
        form = ProfileForm(instance=request.user)
    return render(request, 'accounts/profile.html', {'form': form})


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
                request.user.mfa_secret = secret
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
    if not user or not user.mfa_enabled:
        request.session.pop('mfa_pending_user_id', None)
        return redirect('accounts:login')
    if request.method == 'POST':
        form = OTPForm(request.POST)
        if form.is_valid():
            if verify_code(user.mfa_secret, form.cleaned_data['code']):
                login(request, user)
                request.session.pop('mfa_pending_user_id', None)
                next_url = request.session.pop('mfa_next', None) or reverse_lazy('dashboard:index')
                log_event(request, 'auth.login.mfa_success', actor=user)
                handle_successful_login(request, user)
                messages.success(request, 'Signed in securely with MFA.')
                return redirect(next_url)
            form.add_error('code', 'Invalid authentication code.')
    else:
        form = OTPForm()
    return render(request, 'accounts/mfa_verify.html', {'form': form})


@login_required
@require_POST
def mfa_disable_view(request):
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
