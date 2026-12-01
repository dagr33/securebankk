import pytest

from app.banking import bounded, minor, mobile
from app.errors import BankError
from app.security import normalize_email, password_hash, verify_password


def test_integer_minor_units_are_exact():
    assert minor('123.45') == 12345
    assert minor('0.01') == 1
    assert minor('100') == 10000


@pytest.mark.parametrize('value', ['0', '-1', '0.001', '1e5', 'NaN', None, '1000000001'])
def test_invalid_amounts_are_rejected(value):
    with pytest.raises(BankError):
        minor(value)


def test_passwords_are_salted_and_verified():
    first = password_hash('My-password-2026')
    second = password_hash('My-password-2026')
    assert first != second
    assert verify_password('My-password-2026', first)
    assert not verify_password('wrong', first)
    assert not verify_password('wrong', None)


def test_short_password_is_rejected():
    with pytest.raises(BankError):
        password_hash('short')


def test_contact_validation():
    assert normalize_email('  DAVIT@Example.COM ') == 'davit@example.com'
    assert mobile('+374 99 123 456') == '+374 99 123 456'
    assert bounded(' Davit ') == 'Davit'
    for value in ['invalid-email', 'a@b', 'x @example.com']:
        with pytest.raises(BankError):
            normalize_email(value)
    with pytest.raises(BankError):
        mobile('not a telephone')
