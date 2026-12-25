from django.contrib.auth.tokens import PasswordResetTokenGenerator
from django.utils.crypto import constant_time_compare
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from django.utils.http import base36_to_int

EMAIL_VERIFICATION_TIMEOUT_SECONDS = 24 * 60 * 60


class EmailVerificationTokenGenerator(PasswordResetTokenGenerator):
    key_salt = 'digilocker.email-verification'

    def _make_hash_value(self, user, timestamp):
        return f'{user.pk}{user.email}{user.email_verified}{timestamp}'

    def check_token(self, user, token):
        if not (user and token):
            return False
        try:
            ts_b36, _ = token.split('-')
            ts = base36_to_int(ts_b36)
        except (ValueError, TypeError):
            return False
        for secret in [self.secret, *self.secret_fallbacks]:
            if constant_time_compare(self._make_token_with_timestamp(user, ts, secret), token):
                break
        else:
            return False
        if (self._num_seconds(self._now()) - ts) > EMAIL_VERIFICATION_TIMEOUT_SECONDS:
            return False
        return True


email_verification_token_generator = EmailVerificationTokenGenerator()


def make_email_verification_token(user) -> str:
    return email_verification_token_generator.make_token(user)


def uidb64_for(user) -> str:
    return urlsafe_base64_encode(force_bytes(user.pk))


def user_from_uidb64(uidb64):
    from django.contrib.auth import get_user_model
    try:
        return get_user_model().objects.get(pk=force_str(urlsafe_base64_decode(uidb64)))
    except Exception:
        return None


def check_email_verification_token(user, token: str) -> bool:
    return email_verification_token_generator.check_token(user, token)
