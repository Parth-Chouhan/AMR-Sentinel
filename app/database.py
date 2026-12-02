"""
app/database.py
===============
Asynchronous database engine, session factory, and dependency injection.
Supports PostgreSQL (asyncpg) and SQLite (aiosqlite) for testing.
"""

import os
from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import NullPool

from app.config import settings

# Engine configuration kwargs
engine_kwargs = {
    "echo": settings.APP_DEBUG,
    "future": True,
}
if settings.is_sqlite:
    engine_kwargs["connect_args"] = {"check_same_thread": False}
else:
    engine_kwargs["pool_pre_ping"] = True
    if os.environ.get("VERCEL") == "1":
        # Serverless functions should avoid persistent connection pools per isolate
        engine_kwargs["poolclass"] = NullPool

# Create asynchronous SQLAlchemy engine
engine: AsyncEngine = create_async_engine(
    settings.DATABASE_URL,
    **engine_kwargs,
)

# Async session factory
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    FastAPI dependency yielding an asynchronous SQLAlchemy database session.
    Automatically closes session upon request completion.
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()

