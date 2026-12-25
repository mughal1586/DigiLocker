from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm, PasswordChangeForm
from .models import User


class RegisterForm(UserCreationForm):
    first_name = forms.CharField(max_length=150, required=True, label='First name')
    last_name = forms.CharField(max_length=150, required=False, label='Last name')
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ('username', 'first_name', 'last_name', 'email', 'password1', 'password2')

    def clean_email(self):
        email = self.cleaned_data['email'].lower().strip()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email already exists.')
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email'].lower().strip()
        if commit:
            user.save()
        return user


class LoginForm(AuthenticationForm):
    username = forms.CharField(
        label='Email or username',
        widget=forms.TextInput(attrs={'autofocus': True, 'autocomplete': 'username'}),
    )

    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if not user.email_verified:
            raise forms.ValidationError(
                'Please verify your email address before signing in.',
                code='email_unverified',
            )


class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'email', 'phone_number', 'theme_preference')

    def clean_email(self):
        email = self.cleaned_data['email'].lower().strip()
        qs = User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError('An account with this email already exists.')
        return email


class StyledPasswordChangeForm(PasswordChangeForm):
    pass


class ResendVerificationForm(forms.Form):
    email = forms.EmailField()


class OTPForm(forms.Form):
    code = forms.CharField(max_length=6, min_length=6, label='Authentication code')

    def clean_code(self):
        code = self.cleaned_data['code'].strip()
        if not code.isdigit():
            raise forms.ValidationError('Enter the 6-digit code.')
        return code


class DeactivateAccountForm(forms.Form):
    password = forms.CharField(widget=forms.PasswordInput, label='Current password')


class DeleteAccountForm(forms.Form):
    password = forms.CharField(widget=forms.PasswordInput, label='Current password')
    confirm = forms.CharField(
        max_length=10,
        label='Type DELETE to confirm',
        widget=forms.TextInput(attrs={'placeholder': 'DELETE', 'autocomplete': 'off'}),
    )

    def clean_confirm(self):
        value = (self.cleaned_data['confirm'] or '').strip()
        if value != 'DELETE':
            raise forms.ValidationError('Type DELETE exactly to confirm account deletion.')
        return value
