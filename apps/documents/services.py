import hashlib
from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings


class EncryptionError(Exception):
    pass


def _fernet() -> Fernet:
    key = (settings.FILE_ENCRYPTION_KEY or '').strip()
    if not key:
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
