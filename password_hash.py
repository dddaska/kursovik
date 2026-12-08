"""Хеширование паролей: PBKDF2-HMAC-SHA256 (по ТЗ)."""
import base64
import hashlib
import os

ALG = "pbkdf2_sha256"
ITER = 260000


def hash_password(password, salt=None):
    if salt is None:
        salt = os.urandom(32)
    key = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, ITER)
    return (f"{ALG}${ITER}$"
            f"{base64.b64encode(salt).decode('ascii')}$"
            f"{base64.b64encode(key).decode('ascii')}")


def verify_password(password, stored):
    try:
        alg, iter_s, salt_b64, key_b64 = stored.split("$")
        if alg != ALG:
            return False
        salt = base64.b64decode(salt_b64)
        expected = base64.b64decode(key_b64)
        actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, int(iter_s))
        import hmac
        return hmac.compare_digest(actual, expected)
    except Exception:
        return False
