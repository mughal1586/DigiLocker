import base64
import hashlib
import io
import pyotp
import qrcode
from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings

SECRET_PREFIX = 'enc:'


def _mfa_fernet() -> Fernet:
    key = (getattr(settings, 'MFA_ENCRYPTION_KEY', '') or '').strip()
    if not key:
        derived = hashlib.sha256(settings.SECRET_KEY.encode()).digest()
        key = base64.urlsafe_b64encode(derived).decode()
    return Fernet(key.encode() if isinstance(key, str) else key)


def encrypt_secret(secret: str) -> str:
    return SECRET_PREFIX + _mfa_fernet().encrypt(secret.encode()).decode()


def decrypt_secret(value: str) -> str:
    if not value:
        return ''
    if not value.startswith(SECRET_PREFIX):
        # Legacy plaintext values remain readable so existing enrollments keep working.
        return value
    try:
        return _mfa_fernet().decrypt(value[len(SECRET_PREFIX):].encode()).decode()
    except InvalidToken:
        return ''


def generate_secret() -> str:
    return pyotp.random_base32()


def get_totp(secret: str) -> pyotp.TOTP:
    return pyotp.TOTP(decrypt_secret(secret))


def verify_code(secret: str, code: str) -> bool:
    if not secret or not code:
        return False
    plain = decrypt_secret(secret)
    if not plain:
        return False
    return pyotp.TOTP(plain).verify(code.strip(), valid_window=1)


def provisioning_uri(secret: str, username: str, issuer: str = 'DigiLocker') -> str:
    return pyotp.TOTP(secret).provisioning_uri(name=username, issuer_name=issuer)


def qr_data_uri(uri: str) -> str:
    img = qrcode.make(uri)
    buf = io.BytesIO()
    img.save(buf, format='PNG')
    encoded = base64.b64encode(buf.getvalue()).decode()
    return f'data:image/png;base64,{encoded}'
