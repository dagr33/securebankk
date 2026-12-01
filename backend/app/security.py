import base64
import hashlib
import hmac
import re
import secrets
from datetime import UTC, datetime, timedelta

from fastapi import Request, Response

from .config import settings
from .errors import BankError

COOKIE = 'sb_session'


def password_hash(password: str) -> str:
    if not isinstance(password, str) or not 10 <= len(password) <= 128:
        raise BankError('Password must contain 10 to 128 characters.')
    salt = secrets.token_bytes(16)
    key = hashlib.scrypt(password.encode(), salt=salt, n=16384, r=8, p=1, dklen=64)
    return 'scrypt$' + base64.b64encode(salt).decode() + '$' + base64.b64encode(key).decode()


def verify_password(password: str, encoded: str | None) -> bool:
    try:
        _, salt, expected = (encoded or '').split('$')
        actual = hashlib.scrypt(password.encode(), salt=base64.b64decode(salt), n=16384, r=8, p=1, dklen=64)
        return hmac.compare_digest(actual, base64.b64decode(expected))
    except (ValueError, TypeError):
        hashlib.scrypt(str(password).encode(), salt=b'securebank-dummy!', n=16384, r=8, p=1, dklen=64)
        return False


def normalize_email(value) -> str:
    email = str(value or '').strip().lower()
    if len(email) > 254 or not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+', email):
        raise BankError('Enter a valid email address.')
    return email


def current_customer(connection, request: Request):
    token = request.cookies.get(COOKIE, '')
    if not token or len(token) > 200:
        raise BankError('Please sign in.', 401)
    customer = connection.execute('SELECT c.* FROM sessions s JOIN customers c ON c.id=s.customer_id WHERE s.token_hash=%s AND s.expires_at>now() AND NOT c.is_demo',
                                  (hashlib.sha256(token.encode()).hexdigest(),)).fetchone()
    if not customer:
        raise BankError('Your session has expired. Please sign in.', 401)
    return customer


def start_session(connection, customer_id: str, response: Response):
    token = secrets.token_urlsafe(48)
    expiry = datetime.now(UTC) + timedelta(hours=settings.session_hours)
    connection.execute('DELETE FROM sessions WHERE expires_at<now()')
    connection.execute('INSERT INTO sessions(token_hash,customer_id,expires_at) VALUES(%s,%s,%s)',
                       (hashlib.sha256(token.encode()).hexdigest(), customer_id, expiry))
    response.set_cookie(COOKIE, token, max_age=settings.session_hours * 3600, httponly=True,
                        secure=settings.cookie_secure, samesite='lax', path='/')


def clear_session(connection, request: Request, response: Response):
    token = request.cookies.get(COOKIE, '')
    if token:
        connection.execute('DELETE FROM sessions WHERE token_hash=%s', (hashlib.sha256(token.encode()).hexdigest(),))
    response.delete_cookie(COOKIE, path='/', secure=settings.cookie_secure, httponly=True, samesite='lax')
