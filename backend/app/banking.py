"""Banking operations. A database transaction owns each complete write action."""
import re
import secrets
import uuid
from datetime import UTC, date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal

from .errors import BankError

RATES = {'AMD': Decimal(1), 'USD': Decimal('389.5'), 'EUR': Decimal('421.8')}
CONTACTS = [('SB-DEMO-0001', 'Անի Սարգսյան'), ('SB-DEMO-0002', 'Արամ Պետրոսյան'), ('SB-DEMO-0003', 'Նարե Մանուկյան')]


def uid():
    return str(uuid.uuid4())


def bounded(value, minimum=2, maximum=70):
    value = str(value or '').strip()
    if not minimum <= len(value) <= maximum:
        raise BankError(f'Enter between {minimum} and {maximum} characters.')
    return value


def mobile(value):
    value = str(value or '').strip()
    if value and not re.fullmatch(r'\+?[0-9 ()-]{7,24}', value):
        raise BankError('Enter a valid phone number.')
    return value


def minor(value):
    value = str(value or '').strip()
    if not re.fullmatch(r'\d{1,10}(\.\d{1,2})?', value):
        raise BankError('Enter a positive amount with up to two decimal places.')
    result = int(Decimal(value) * 100)
    if not 0 < result <= 100000000000:
        raise BankError('Amount is outside the transaction limit.')
    return result


def account_number():
    return 'SB00 ' + ' '.join(f'{secrets.randbelow(10000):04d}' for _ in range(3))


def ledger(connection, operation, customer, account, name, amount, currency, category, kind, note='', created=None):
    connection.execute('INSERT INTO transactions(id,operation_id,customer_id,account_id,name,amount,currency,category,type,note,created_at) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)',
                       (uid(), operation, customer, account, name, amount, currency, category, kind, note,
                        created or datetime.now(UTC)))


def new_account(connection, customer, name, currency, kind='current'):
    account = uid()
    connection.execute('INSERT INTO accounts(id,customer_id,name,currency,kind,number) VALUES(%s,%s,%s,%s,%s,%s)',
                       (account, customer, name, currency, kind, account_number()))
    return account


def initialize_customer(connection, customer_id):
    operation = uid()
    connection.execute('INSERT INTO operations(id,customer_id,request_id) VALUES(%s,%s,%s)', (operation, customer_id, 'welcome'))
    amd = new_account(connection, customer_id, 'Հիմնական հաշիվ', 'AMD')
    usd = new_account(connection, customer_id, 'Դոլարային հաշիվ', 'USD')
    eur = new_account(connection, customer_id, 'Եվրոյով հաշիվ', 'EUR')
    travel = new_account(connection, customer_id, 'Ամառային ճամփորդություն', 'AMD', 'savings')
    reserve = new_account(connection, customer_id, 'Անվտանգության բարձիկ', 'AMD', 'savings')
    now = datetime.now(UTC)
    expenses = [('Green Bean', -480000, 'food', 0), ('Yerevan City', -1825000, 'shopping', 2), ('Netflix', -499000, 'entertainment', 3), ('Team Telecom', -650000, 'bills', 4), ('gg Taxi', -240000, 'transport', 7), ('Coffee House', -320000, 'food', 9), ('Zara', -3490000, 'shopping', 12)]
    start = 185000000 - sum(item[1] for item in expenses) - 75000000
    ledger(connection, operation, customer_id, amd, 'Փորձնական մեկնարկային մնացորդ', start, 'AMD', 'income', 'topup', 'Demo funds', now - timedelta(days=30))
    ledger(connection, operation, customer_id, amd, 'Աշխատավարձ', 75000000, 'AMD', 'income', 'income', 'Demo salary', now - timedelta(days=1))
    for name, amount, category, days in expenses:
        ledger(connection, operation, customer_id, amd, name, amount, 'AMD', category, 'payment', 'Demo transaction', now - timedelta(days=days))
    for account, currency, amount in [(usd, 'USD', 245000), (eur, 'EUR', 120000), (travel, 'AMD', 14500000), (reserve, 'AMD', 27000000)]:
        ledger(connection, operation, customer_id, account, 'Փորձնական մեկնարկային մնացորդ', amount, currency, 'income', 'topup', 'Demo funds', now - timedelta(days=30))
    connection.execute('INSERT INTO cards(id,customer_id,account_id,last4) VALUES(%s,%s,%s,%s)', (uid(), customer_id, amd, '5820'))
    for account, name, target, icon in [(travel, 'Ամառային ճամփորդություն', 50000000, 'travel'), (reserve, 'Անվտանգության բարձիկ', 100000000, 'shield')]:
        connection.execute('INSERT INTO goals(id,customer_id,account_id,name,target,icon) VALUES(%s,%s,%s,%s,%s,%s)', (uid(), customer_id, account, name, target, icon))
    for contact_id, name in CONTACTS:
        connection.execute('INSERT INTO customers(id,name,email,is_demo) VALUES(%s,%s,%s,TRUE) ON CONFLICT(id) DO NOTHING', (contact_id, name, contact_id.lower()+'@demo.securebank.local'))
        for currency in RATES:
            connection.execute('INSERT INTO accounts(id,customer_id,name,currency,kind,number) VALUES(%s,%s,%s,%s,%s,%s) ON CONFLICT(id) DO NOTHING',
                               (contact_id+':'+currency, contact_id, 'Demo account', currency, 'current', 'DEMO '+contact_id+' '+currency))


def snapshot(connection, customer):
    return {
        'customer': {key: customer[key] for key in ['id', 'name', 'email', 'phone']},
        'accounts': connection.execute('SELECT id,customer_id AS "customerId",name,currency,kind,balance,number,created_at AS "createdAt" FROM accounts WHERE customer_id=%s ORDER BY created_at,id', (customer['id'],)).fetchall(),
        'transactions': connection.execute('SELECT id,account_id AS "accountId",name,amount,currency,category,type,note,created_at AS "createdAt" FROM transactions WHERE customer_id=%s ORDER BY created_at DESC,id DESC', (customer['id'],)).fetchall(),
        'cards': connection.execute('SELECT id,account_id AS "accountId",last4,frozen,daily_limit AS "dailyLimit" FROM cards WHERE customer_id=%s', (customer['id'],)).fetchall(),
        'goals': connection.execute('SELECT id,account_id AS "accountId",name,target,icon,target_date AS "targetDate" FROM goals WHERE customer_id=%s ORDER BY created_at,id', (customer['id'],)).fetchall(),
        'persisted': True, 'registered': True,
        'identity': {'name': customer['name'], 'email': customer['email']},
    }


def recipient(connection, customer_id, currency):
    return connection.execute('SELECT c.id,c.name,a.id AS "accountId",a.currency FROM customers c JOIN accounts a ON a.customer_id=c.id WHERE c.id=%s AND a.currency=%s AND a.kind=%s ORDER BY a.created_at,a.id LIMIT 1',
                              (str(customer_id or '').strip().upper(), currency, 'current')).fetchone()


def act(connection, customer, body):
    action = body.get('action')
    if action == 'profile':
        connection.execute('UPDATE customers SET name=%s,phone=%s WHERE id=%s', (bounded(body.get('name')), mobile(body.get('phone')), customer['id']))
        return
    if action == 'card':
        card = connection.execute('SELECT id FROM cards WHERE id=%s AND customer_id=%s FOR UPDATE', (body.get('cardId'), customer['id'])).fetchone()
        if not card:
            raise BankError('Card not found.', 404)
        if isinstance(body.get('frozen'), bool):
            connection.execute('UPDATE cards SET frozen=%s WHERE id=%s', (body['frozen'], card['id']))
        else:
            connection.execute('UPDATE cards SET daily_limit=%s WHERE id=%s', (minor(body.get('limit')), card['id']))
        return
    try:
        request_id = str(uuid.UUID(str(body.get('requestId', ''))))
    except ValueError:
        raise BankError('A valid request ID is required.') from None
    operation = uid()
    connection.execute('INSERT INTO operations(id,customer_id,request_id) VALUES(%s,%s,%s)', (operation, customer['id'], request_id))
    if action in ['account', 'goal']:
        currency = 'AMD' if action == 'goal' else body.get('currency')
        if currency not in RATES:
            raise BankError('Unsupported currency.')
        name = bounded(body.get('name'), maximum=65)
        account = new_account(connection, customer['id'], name, currency, 'savings' if action == 'goal' else 'current')
        if action == 'goal':
            target_date = None
            if body.get('targetDate'):
                try:
                    target_date = date.fromisoformat(body['targetDate'])
                except ValueError:
                    raise BankError('Enter a valid target date.') from None
            icon = body.get('icon') if body.get('icon') in ['travel', 'shield', 'home', 'car'] else 'travel'
            connection.execute('INSERT INTO goals(id,customer_id,account_id,name,target,icon,target_date) VALUES(%s,%s,%s,%s,%s,%s,%s)',
                               (uid(), customer['id'], account, name, minor(body.get('target')), icon, target_date))
        return
    if action not in ['topup', 'payment', 'transfer', 'exchange']:
        raise BankError('Unknown action.')
    amount = minor(body.get('amount'))
    source = connection.execute('SELECT * FROM accounts WHERE id=%s AND customer_id=%s', (body.get('sourceId'), customer['id'])).fetchone()
    if not source:
        raise BankError('Source account not found.', 404)
    destination = None
    if action in ['transfer', 'exchange']:
        if body.get('recipientId'):
            found = recipient(connection, body['recipientId'], source['currency'])
            if not found:
                raise BankError('Customer or matching currency account not found.', 404)
            destination = connection.execute('SELECT a.*,c.name AS customer_name FROM accounts a JOIN customers c ON c.id=a.customer_id WHERE a.id=%s', (found['accountId'],)).fetchone()
        else:
            destination = connection.execute('SELECT a.*,c.name AS customer_name FROM accounts a JOIN customers c ON c.id=a.customer_id WHERE a.id=%s AND a.customer_id=%s', (body.get('destinationId'), customer['id'])).fetchone()
        if not destination or destination['id'] == source['id']:
            raise BankError('Choose a different destination account.')
        if action == 'transfer' and destination['currency'] != source['currency']:
            raise BankError('Use currency exchange for accounts with different currencies.')
        if action == 'exchange' and (destination['customer_id'] != customer['id'] or destination['currency'] == source['currency']):
            raise BankError('Choose your account in a different currency.')
    # Acquire both account locks in a stable order so opposite transfers cannot
    # deadlock. Re-read the balance AFTER locking; initial reads can be stale.
    ids = sorted([source['id']] + ([destination['id']] if destination else []))
    locked = connection.execute('SELECT id,balance FROM accounts WHERE id=ANY(%s) ORDER BY id FOR UPDATE', (ids,)).fetchall()
    balances = {account['id']: account['balance'] for account in locked}
    if action != 'topup' and balances[source['id']] < amount:
        raise BankError('Insufficient funds.')
    note = str(body.get('note') or '').strip()[:140]
    if action == 'topup':
        ledger(connection, operation, customer['id'], source['id'], 'Փորձնական համալրում', amount, source['currency'], 'income', 'topup', 'Demo funds')
    elif action == 'payment':
        merchants = {'electricity': 'ՀԷՑ · Էլեկտրաէներգիա', 'internet': 'Team Telecom · Ինտերնետ', 'mobile': 'Viva · Բջջային կապ', 'water': 'Veolia · Ջուր'}
        if body.get('merchant') not in merchants:
            raise BankError('Select a bill provider.')
        subscriber = bounded(body.get('subscriber'), 3, 30)
        ledger(connection, operation, customer['id'], source['id'], merchants[body['merchant']], -amount, source['currency'], 'bills', 'payment', 'Subscriber: '+subscriber)
    else:
        received = int((Decimal(amount)*RATES[source['currency']]/RATES[destination['currency']]).quantize(Decimal(1), rounding=ROUND_HALF_UP)) if action == 'exchange' else amount
        if received < 1:
            raise BankError('Amount is too small to exchange.')
        category = 'savings' if destination['kind'] == 'savings' else 'exchange' if action == 'exchange' else 'transfer'
        name = destination['name'] if destination['customer_id'] == customer['id'] else destination['customer_name']
        ledger(connection, operation, customer['id'], source['id'], name, -amount, source['currency'], category, action, note)
        ledger(connection, operation, destination['customer_id'], destination['id'], customer['name'], received, destination['currency'], category, action, note)
