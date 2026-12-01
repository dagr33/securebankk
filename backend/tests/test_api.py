from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient


def account(state, currency='AMD', kind='current'):
    return next(a for a in state['accounts'] if a['currency'] == currency and a['kind'] == kind)


def balance(client, account_id):
    return next(a['balance'] for a in client.get('/api/bank').json()['accounts'] if a['id'] == account_id)


def send(client, source, recipient, amount='100', request_id=None, **extra):
    return client.post('/api/bank', json={'action': 'transfer', 'sourceId': source, 'recipientId': recipient, 'amount': amount, 'requestId': request_id or str(uuid4()), **extra})


def test_registration_session_customer_id_and_isolation(users):
    one, a, two, b = users
    assert a['customer']['id'] != b['customer']['id']
    assert len(a['accounts']) == 5
    assert a['persisted']
    assert account(a)['balance'] == 185000000
    assert all(x['customerId'] == a['customer']['id'] for x in a['accounts'])
    assert one.cookies.get('sb_session')
    assert all('password' not in key for key in a['customer'])
    assert not any(x['id'] == account(b)['id'] for x in one.get('/api/bank').json()['accounts'])


def test_auth_login_logout_and_duplicate_email(api, users):
    one, a, _, _ = users
    email = a['customer']['email']
    assert one.post('/api/auth/logout', json={}).status_code == 200
    assert one.get('/api/bank').status_code == 401
    assert one.post('/api/auth/login', json={'email': email, 'password': 'Wrong-password'}).status_code == 401
    response = one.post('/api/auth/login', json={'email': email.upper(), 'password': 'Correct-Test-Password-2026'})
    assert response.status_code == 200
    assert response.json()['customer']['id'] == a['customer']['id']
    assert 'httponly' in response.headers.get('set-cookie', '').lower()
    assert one.post('/api/auth/register', json={'email': email, 'name': 'Duplicate', 'password': 'Correct-Test-Password-2026'}).status_code == 409


def test_cross_customer_transfer_and_idempotency(users):
    one, a, two, b = users
    source, target = account(a)['id'], account(b)['id']
    before_a, before_b = balance(one, source), balance(two, target)
    key = str(uuid4())
    assert send(one, source, b['customer']['id'], '125.25', key).status_code == 200
    assert balance(one, source) == before_a-12525
    assert balance(two, target) == before_b+12525
    assert send(one, source, b['customer']['id'], '125.25', key).status_code == 409
    assert balance(one, source) == before_a-12525


@pytest.mark.parametrize('amount', ['-1', '0', '0.001', '999999999', '1e8'])
def test_invalid_amounts_and_overdraft_preserve_balances(users, amount):
    one, a, two, b = users
    source, target = account(a)['id'], account(b)['id']
    before_a, before_b = balance(one, source), balance(two, target)
    assert send(one, source, b['customer']['id'], amount).status_code >= 400
    assert balance(one, source) == before_a
    assert balance(two, target) == before_b


def test_account_ownership_and_unknown_recipient(users):
    one, a, two, b = users
    assert send(one, account(b)['id'], a['customer']['id']).status_code == 404
    assert send(one, account(a)['id'], 'SB-NOT-FOUND').status_code == 404
    assert send(one, account(a)['id'], None, destinationId=account(a)['id']).status_code == 400
    assert send(one, account(a)['id'], None, destinationId=account(a, 'USD')['id']).status_code == 400


def test_own_savings_and_exchange(users):
    one, a, _, _ = users
    source, savings = account(a)['id'], account(a, kind='savings')['id']
    before, saved = balance(one, source), balance(one, savings)
    assert send(one, source, None, '500', destinationId=savings).status_code == 200
    assert balance(one, source)+balance(one, savings) == before+saved
    usd = account(a, 'USD')['id']
    initial = balance(one, usd)
    assert send(one, source, None, '38950', destinationId=usd, action='exchange').status_code == 200
    assert balance(one, usd) == initial+10000


def test_cards_goals_accounts_bills_and_topup(users):
    one, a, two, _ = users
    card = a['cards'][0]['id']
    assert one.post('/api/bank', json={'action': 'card', 'cardId': card, 'frozen': True}).json()['cards'][0]['frozen']
    assert two.post('/api/bank', json={'action': 'card', 'cardId': card, 'frozen': False}).status_code == 404
    goal = one.post('/api/bank', json={'action': 'goal', 'name': 'My car', 'target': '1000000', 'icon': 'car', 'requestId': str(uuid4())})
    assert goal.status_code == 200
    assert any(g['name'] == 'My car' for g in goal.json()['goals'])
    extra = one.post('/api/bank', json={'action': 'account', 'name': 'Second account', 'currency': 'AMD', 'requestId': str(uuid4())})
    assert extra.status_code == 200
    source = account(a)['id']
    before = balance(one, source)
    for action, amount in [('topup', '5000'), ('payment', '1000')]:
        response = one.post('/api/bank', json={'action': action, 'sourceId': source, 'amount': amount, 'merchant': 'electricity', 'subscriber': '12345678', 'requestId': str(uuid4())})
        assert response.status_code == 200
    assert balance(one, source) == before+400000


def test_anonymous_csrf_and_content_type_are_rejected(api, users):
    one, a, _, _ = users
    from app.main import app
    anonymous = TestClient(app)
    assert anonymous.get('/api/bank').status_code == 401
    assert anonymous.post('/api/bank', json={}).status_code == 401
    assert one.post('/api/bank', json={'action': 'topup'}, headers={'Origin': 'https://other.example'}).status_code == 403
    assert one.post('/api/bank', content='{}', headers={'Content-Type': 'text/plain'}).status_code == 415
    assert one.post('/api/bank', json={'action': 'profile', 'name': 'New name', 'phone': ''}, headers={'Origin': 'http://localhost:8088'}).status_code == 200
    anonymous.close()


def test_concurrent_debits_cannot_overdraw(users):
    one, a, two, b = users
    source, target = account(a)['id'], account(b)['id']
    before, other = balance(one, source), balance(two, target)
    amount = str((before*6//10)/100)
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: send(one, source, b['customer']['id'], amount).status_code, range(2)))
    assert sorted(results) == [200, 400]
    assert balance(one, source) >= 0
    assert balance(one, source)+balance(two, target) == before+other


def test_concurrent_duplicates_apply_once(users):
    one, a, two, b = users
    source, target = account(a)['id'], account(b)['id']
    before, other, key = balance(one, source), balance(two, target), str(uuid4())
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: send(one, source, b['customer']['id'], '10', key).status_code, range(2)))
    assert sorted(results) == [200, 409]
    assert balance(one, source) == before-1000
    assert balance(two, target) == other+1000


def test_opposite_transfers_finish_without_deadlock(users):
    one, a, two, b = users
    source, target = account(a)['id'], account(b)['id']
    before, other = balance(one, source), balance(two, target)
    with ThreadPoolExecutor(max_workers=2) as pool:
        requests = [pool.submit(send, one, source, b['customer']['id'], '50'), pool.submit(send, two, target, a['customer']['id'], '50')]
        assert all(task.result(timeout=20).status_code == 200 for task in requests)
    assert balance(one, source) == before
    assert balance(two, target) == other


def test_health_readiness_metrics_and_customer_lookup(users):
    one, _, _, _ = users
    assert one.get('/healthz').json()['status'] == 'ok'
    assert one.get('/readyz').json()['status'] == 'ready'
    assert 'securebank_http_requests_total' in one.get('/metrics').text
    found = one.get('/api/bank?recipient=SB-DEMO-0001&currency=AMD').json()['recipient']
    assert found['id'] == 'SB-DEMO-0001'
