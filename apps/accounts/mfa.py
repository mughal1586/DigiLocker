import base64
import io
import pyotp
import qrcode


def generate_secret() -> str:
    return pyotp.random_base32()


def get_totp(secret: str) -> pyotp.TOTP:
    return pyotp.TOTP(secret)


def verify_code(secret: str, code: str) -> bool:
    if not secret or not code:
        return False
    return get_totp(secret).verify(code.strip(), valid_window=1)


def provisioning_uri(secret: str, username: str, issuer: str = 'DigiLocker') -> str:
    return get_totp(secret).provisioning_uri(name=username, issuer_name=issuer)


def qr_data_uri(uri: str) -> str:
    img = qrcode.make(uri)
    buf = io.BytesIO()
    img.save(buf, format='PNG')
    encoded = base64.b64encode(buf.getvalue()).decode()
    return f'data:image/png;base64,{encoded}'
