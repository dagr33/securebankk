CREATE TABLE customers (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE CHECK (email = lower(email)),
    phone TEXT NOT NULL DEFAULT '',
    password_hash TEXT,
    is_demo BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK (is_demo OR password_hash IS NOT NULL)
);
CREATE TABLE sessions (
    token_hash TEXT PRIMARY KEY,
    customer_id TEXT NOT NULL REFERENCES customers(id),
    expires_at TIMESTAMPTZ NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX sessions_expiry_idx ON sessions(expires_at);
CREATE TABLE login_attempts (
    key TEXT PRIMARY KEY,
    attempts INTEGER NOT NULL,
    window_start TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE accounts (
    id TEXT PRIMARY KEY,
    customer_id TEXT NOT NULL REFERENCES customers(id),
    name TEXT NOT NULL,
    currency TEXT NOT NULL CHECK (currency IN ('AMD','USD','EUR')),
    kind TEXT NOT NULL CHECK (kind IN ('current','savings')),
    balance BIGINT NOT NULL DEFAULT 0 CHECK (balance >= 0 AND balance <= 100000000000000),
    number TEXT NOT NULL UNIQUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX accounts_customer_idx ON accounts(customer_id);
CREATE TABLE operations (
    id TEXT PRIMARY KEY,
    customer_id TEXT NOT NULL REFERENCES customers(id),
    request_id TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (customer_id, request_id)
);
CREATE TABLE transactions (
    id TEXT PRIMARY KEY,
    operation_id TEXT NOT NULL REFERENCES operations(id),
    customer_id TEXT NOT NULL REFERENCES customers(id),
    account_id TEXT NOT NULL REFERENCES accounts(id),
    name TEXT NOT NULL,
    amount BIGINT NOT NULL CHECK (amount <> 0),
    currency TEXT NOT NULL CHECK (currency IN ('AMD','USD','EUR')),
    category TEXT NOT NULL,
    type TEXT NOT NULL,
    note TEXT NOT NULL DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX transactions_customer_date_idx ON transactions(customer_id,created_at DESC);
CREATE TABLE cards (
    id TEXT PRIMARY KEY,
    customer_id TEXT NOT NULL REFERENCES customers(id),
    account_id TEXT NOT NULL REFERENCES accounts(id),
    last4 TEXT NOT NULL,
    frozen BOOLEAN NOT NULL DEFAULT FALSE,
    daily_limit BIGINT NOT NULL DEFAULT 50000000 CHECK (daily_limit > 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE goals (
    id TEXT PRIMARY KEY,
    customer_id TEXT NOT NULL REFERENCES customers(id),
    account_id TEXT NOT NULL UNIQUE REFERENCES accounts(id),
    name TEXT NOT NULL,
    target BIGINT NOT NULL CHECK (target > 0),
    icon TEXT NOT NULL DEFAULT 'travel',
    target_date DATE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE FUNCTION apply_ledger_entry() RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM accounts WHERE id=NEW.account_id AND customer_id=NEW.customer_id AND currency=NEW.currency) THEN
        RAISE EXCEPTION 'ledger_account_mismatch' USING ERRCODE='23514';
    END IF;
    UPDATE accounts SET balance=balance+NEW.amount WHERE id=NEW.account_id;
    RETURN NEW;
END;
$$;
CREATE TRIGGER ledger_balance AFTER INSERT ON transactions FOR EACH ROW EXECUTE FUNCTION apply_ledger_entry();
CREATE FUNCTION reject_ledger_mutation() RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'ledger_is_immutable' USING ERRCODE='23514';
END;
$$;
CREATE TRIGGER ledger_immutable BEFORE UPDATE OR DELETE ON transactions FOR EACH ROW EXECUTE FUNCTION reject_ledger_mutation();
