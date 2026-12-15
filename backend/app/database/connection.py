from contextlib import contextmanager
from psycopg_pool import ConnectionPool
from psycopg.rows import dict_row
from ..config import settings

_pool = None

def get_pool():
    global _pool
    if not settings.database_url:
        raise RuntimeError("DATABASE_URL is not configured. Copy .env.example to .env and set Supabase connection string.")
    if _pool is None:
        _pool = ConnectionPool(settings.database_url, min_size=1, max_size=5, open=True, kwargs={"row_factory": dict_row})
    return _pool

@contextmanager
def connection():
    with get_pool().connection() as conn:
        yield conn

def close_pool():
    global _pool
    if _pool is not None:
        _pool.close()
        _pool = None
