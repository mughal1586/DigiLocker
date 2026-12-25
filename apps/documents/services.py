import base64
import hashlib

from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings


class EncryptionError(Exception):
    pass


def _fernet() -> Fernet:
    key = (getattr(settings, 'FILE_ENCRYPTION_KEY', '') or '').strip()
    if not key:
        # Dev convenience: derive a stable local key when DEBUG is on.
        # Production must set FILE_ENCRYPTION_KEY explicitly.
        if getattr(settings, 'DEBUG', False):
            secret = (getattr(settings, 'SECRET_KEY', '') or 'digilocker-dev-key').encode()
            key = base64.urlsafe_b64encode(hashlib.sha256(b'digilocker-file-key:' + secret).digest()).decode()
        else:
            raise EncryptionError('FILE_ENCRYPTION_KEY is not configured.')
    try:
        return Fernet(key.encode() if isinstance(key, str) else key)
    except Exception as exc:
        raise EncryptionError('FILE_ENCRYPTION_KEY is invalid.') from exc


def encrypt_bytes(data: bytes) -> bytes:
    return _fernet().encrypt(data)


def decrypt_bytes(data: bytes) -> bytes:
    try:
        return _fernet().decrypt(data)
    except InvalidToken as exc:
        raise EncryptionError('Could not decrypt file.') from exc


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()
