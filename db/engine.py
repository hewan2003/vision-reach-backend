from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from config import DATABASE_URL

# Vercel's Python functions are short-lived (each invocation is effectively a
# fresh process), so a long-lived connection pool doesn't carry meaning across
# invocations -- NullPool avoids holding connections open between requests.
# statement_cache_size=0 is required because Supabase's pooler (port 6543,
# transaction mode / pgbouncer) doesn't preserve session state across
# statements the way asyncpg's default prepared-statement cache assumes.
engine = create_async_engine(
    DATABASE_URL,
    poolclass=NullPool,
    connect_args={"statement_cache_size": 0},
)

async_session = async_sessionmaker(engine, expire_on_commit=False)
