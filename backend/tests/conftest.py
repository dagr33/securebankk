import os
from urllib.parse import urlparse

import pytest

TEST_URL = os.environ.get('TEST_DATABASE_URL', '')
if TEST_URL:
    assert urlparse(TEST_URL).path.rsplit('/', 1)[-1].endswith('_test'), 'Use a dedicated database whose name ends with _test.'
    os.environ['DATABASE_URL'] = TEST_URL


@pytest.fixture(scope='session')
def api():
    if not TEST_URL:
        pytest.skip('Set TEST_DATABASE_URL to run PostgreSQL integration tests, or run ./scripts/test.sh.')
    from app.migrate import migrate
    migrate()
    from fastapi.testclient import TestClient

    from app.main import app
    with TestClient(app) as client:
        yield client


@pytest.fixture
def users(api):
    import uuid

    from fastapi.testclient import TestClient

    from app.main import app
    one, two = TestClient(app), TestClient(app)
    payload = {'name': 'Test Customer', 'password': 'Correct-Test-Password-2026', 'phone': '+374 99123456'}
    a = one.post('/api/auth/register', json={**payload, 'email': uuid.uuid4().hex+'@example.com'})
    b = two.post('/api/auth/register', json={**payload, 'name': 'Other Customer', 'email': uuid.uuid4().hex+'@example.com'})
    assert a.status_code == 200, a.text
    assert b.status_code == 200, b.text
    yield one, a.json(), two, b.json()
    one.close()
    two.close()
