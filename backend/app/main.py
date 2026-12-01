import hashlib
import json
import logging
import time
import uuid
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta

from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from psycopg import OperationalError, errors
from psycopg_pool import PoolTimeout

from . import banking
from .config import settings
from .db import pool
from .errors import BankError
from .security import clear_session, current_customer, normalize_email, password_hash, start_session, verify_password

logging.basicConfig(level=logging.INFO, format='%(message)s')
log = logging.getLogger('securebank')
REQUESTS = Counter('securebank_http_requests_total', 'HTTP responses', ['method', 'route', 'status'])
LATENCY = Histogram('securebank_http_request_duration_seconds', 'HTTP duration', ['method', 'route'])
TRANSFERS = Counter('securebank_transfers_total', 'Completed sandbox transfers', ['type'])
START = time.monotonic()


@asynccontextmanager
async def lifespan(app):
    if not settings.database_url:
        raise RuntimeError('DATABASE_URL is required. See .env.example.')
    pool.open(wait=True)
    yield
    pool.close()


app = FastAPI(title='SecureBank API', version=settings.app_version, lifespan=lifespan, docs_url='/api/docs', openapi_url='/api/openapi.json', redoc_url=None)


@app.middleware('http')
async def observe(request: Request, call_next):
    request_id = uuid.uuid4().hex
    start = time.monotonic()
    if request.method in ['POST', 'PUT', 'PATCH', 'DELETE']:
        origin = request.headers.get('origin')
        if request.headers.get('sec-fetch-site') == 'cross-site' or (origin and origin not in settings.allowed_origins):
            return JSONResponse({'error': 'Request origin is not allowed.'}, status_code=403)
        if 'application/json' not in request.headers.get('content-type', ''):
            return JSONResponse({'error': 'Use application/json.'}, status_code=415)
        if int(request.headers.get('content-length', '0') or '0') > 65536:
            return JSONResponse({'error': 'Request is too large.'}, status_code=413)
    response = await call_next(request)
    route = getattr(request.scope.get('route'), 'path', 'unmatched')
    duration = time.monotonic() - start
    if route not in ['/healthz', '/readyz', '/metrics']:
        REQUESTS.labels(request.method, route, str(response.status_code)).inc()
        LATENCY.labels(request.method, route).observe(duration)
        log.info(json.dumps({'event': 'http_request', 'request_id': request_id, 'method': request.method, 'route': route, 'status': response.status_code, 'duration_ms': round(duration*1000, 2)}))
    response.headers['X-Request-ID'] = request_id
    response.headers['X-App-Version'] = settings.app_version
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['Cache-Control'] = 'no-store'
    return response


@app.exception_handler(BankError)
async def bank_error(request, error):
    return JSONResponse({'error': error.message}, status_code=error.status)


@app.exception_handler(errors.UniqueViolation)
async def duplicate_error(request, error):
    message = 'This request has already been processed. Refresh your balances.' if 'operations' in (error.diag.constraint_name or '') else 'This email or record is already registered.'
    return JSONResponse({'error': message}, status_code=409)


@app.exception_handler(errors.CheckViolation)
async def constraint_error(request, error):
    return JSONResponse({'error': 'Insufficient funds or invalid account data.'}, status_code=400)


@app.exception_handler(RequestValidationError)
async def invalid_request(request, error):
    return JSONResponse({'error': 'Check the required fields.'}, status_code=422)


@app.exception_handler(OperationalError)
@app.exception_handler(PoolTimeout)
async def unavailable(request, error):
    return JSONResponse({'error': 'Database is temporarily unavailable.'}, status_code=503)


@app.get('/healthz')
def health():
    return {'status': 'ok', 'service': 'securebank-api', 'version': settings.app_version, 'environment': settings.environment, 'demo': True, 'uptime_seconds': round(time.monotonic()-START)}


@app.get('/readyz')
def ready():
    with pool.connection() as connection:
        row = connection.execute('SELECT version FROM schema_migrations ORDER BY version DESC LIMIT 1').fetchone()
        if not row:
            raise BankError('Database migrations are pending.', 503)
    return {'status': 'ready'}


@app.get('/metrics', include_in_schema=False)
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.post('/api/auth/register')
def register(body: dict, response: Response):
    name, phone = banking.bounded(body.get('name')), banking.mobile(body.get('phone'))
    email, encoded = normalize_email(body.get('email')), password_hash(body.get('password'))
    customer_id = 'SB-' + uuid.uuid4().hex[:12].upper()
    with pool.connection() as connection:
        customer = connection.execute('INSERT INTO customers(id,name,email,phone,password_hash) VALUES(%s,%s,%s,%s,%s) RETURNING *',
                                      (customer_id, name, email, phone, encoded)).fetchone()
        banking.initialize_customer(connection, customer_id)
        start_session(connection, customer_id, response)
        result = banking.snapshot(connection, customer)
    return result


@app.post('/api/auth/login')
def login(body: dict, response: Response):
    email, password = normalize_email(body.get('email')), body.get('password', '')
    if not isinstance(password, str) or len(password) > 128:
        raise BankError('Invalid email or password.', 401)
    key = hashlib.sha256(email.encode()).hexdigest()
    with pool.connection() as connection:
        connection.execute('INSERT INTO login_attempts(key,attempts) VALUES(%s,0) ON CONFLICT(key) DO NOTHING', (key,))
        attempt = connection.execute('SELECT * FROM login_attempts WHERE key=%s FOR UPDATE', (key,)).fetchone()
        if attempt['window_start'] < datetime.now(UTC)-timedelta(minutes=10):
            connection.execute('UPDATE login_attempts SET attempts=0,window_start=now() WHERE key=%s', (key,))
            attempt['attempts'] = 0
        if attempt['attempts'] >= 10:
            raise BankError('Too many attempts. Try again in 10 minutes.', 429)
        customer = connection.execute('SELECT * FROM customers WHERE email=%s AND NOT is_demo', (email,)).fetchone()
        if not verify_password(password, customer['password_hash'] if customer else None):
            connection.execute('UPDATE login_attempts SET attempts=attempts+1 WHERE key=%s', (key,))
            connection.commit()
            raise BankError('Invalid email or password.', 401)
        connection.execute('DELETE FROM login_attempts WHERE key=%s', (key,))
        start_session(connection, customer['id'], response)
        result = banking.snapshot(connection, customer)
    return result


@app.post('/api/auth/logout')
def logout(request: Request, response: Response):
    with pool.connection() as connection:
        clear_session(connection, request, response)
    return {'status': 'signed_out'}


@app.get('/api/bank')
def get_bank(request: Request, recipient: str | None = None, currency: str = 'AMD'):
    with pool.connection() as connection:
        customer = current_customer(connection, request)
        if recipient is not None:
            return {'recipient': banking.recipient(connection, recipient, currency)}
        return banking.snapshot(connection, customer)


@app.post('/api/bank')
def bank_action(request: Request, body: dict):
    with pool.connection() as connection:
        customer = current_customer(connection, request)
        banking.act(connection, customer, body)
        customer = connection.execute('SELECT * FROM customers WHERE id=%s', (customer['id'],)).fetchone()
        result = banking.snapshot(connection, customer)
    if body.get('action') in ['transfer', 'exchange']:
        TRANSFERS.labels(body['action']).inc()
    return result
