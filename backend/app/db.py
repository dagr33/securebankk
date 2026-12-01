from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from .config import settings

pool = ConnectionPool(
    conninfo=settings.database_url,
    min_size=1,
    max_size=10,
    timeout=10,
    open=False,
    kwargs={'row_factory': dict_row, 'connect_timeout': 5},
)
