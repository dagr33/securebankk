"""Run immutable, numbered SQL migrations before starting application pods."""
import hashlib
from pathlib import Path

import psycopg

from .config import settings


def migrate():
    if not settings.database_url:
        raise RuntimeError('Set DATABASE_URL before running migrations.')
    directory = Path(__file__).resolve().parent.parent / 'migrations'
    with psycopg.connect(settings.database_url) as connection:
        connection.execute('SELECT pg_advisory_xact_lock(84450001)')
        connection.execute('CREATE TABLE IF NOT EXISTS schema_migrations (version TEXT PRIMARY KEY, checksum TEXT NOT NULL, applied_at TIMESTAMPTZ NOT NULL DEFAULT now())')
        for file in sorted(directory.glob('*.sql')):
            contents = file.read_text()
            checksum = hashlib.sha256(contents.encode()).hexdigest()
            previous = connection.execute('SELECT checksum FROM schema_migrations WHERE version=%s', (file.name,)).fetchone()
            if previous:
                if previous[0] != checksum:
                    raise RuntimeError(f'Applied migration was changed: {file.name}. Add a new migration instead.')
                continue
            connection.execute(contents)
            connection.execute('INSERT INTO schema_migrations(version,checksum) VALUES(%s,%s)', (file.name, checksum))
            print(f'Applied {file.name}', flush=True)


if __name__ == '__main__':
    migrate()
