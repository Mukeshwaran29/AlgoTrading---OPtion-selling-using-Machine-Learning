"""Database session management with async and sync engines."""

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from app.config import settings
from app.db.models import Base


# --- Async engine (for FastAPI) ---
async_engine = create_async_engine(
    settings.resolved_db_url,
    echo=(settings.app_env == "dev"),
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True,
)

AsyncSessionLocal = async_sessionmaker(
    async_engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


# --- Sync engine (for scripts / backtesting) ---
sync_engine = create_engine(
    settings.resolved_db_sync_url,
    echo=(settings.app_env == "dev"),
    pool_size=5,
    max_overflow=10,
)

SyncSessionLocal = sessionmaker(bind=sync_engine, class_=Session)


async def init_db():
    """Create all tables asynchronously."""
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


def init_db_sync():
    """Create all tables synchronously."""
    Base.metadata.create_all(bind=sync_engine)


async def get_async_session() -> AsyncSession:
    """Dependency for FastAPI to get DB session."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


def get_sync_session() -> Session:
    """Get a synchronous DB session."""
    session = SyncSessionLocal()
    try:
        return session
    except Exception:
        session.close()
        raise
