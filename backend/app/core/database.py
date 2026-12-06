from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.core.config import get_settings


class Base(DeclarativeBase):
    pass


settings = get_settings()
engine = create_async_engine(settings.database_url, pool_pre_ping=True)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        yield session


async def init_db() -> None:
    from app.models.host import Host
    from app.models.key import SSHKey
    from app.models.notification import NotificationChannel
    from app.models.repo import Repo
    from app.models.run import DiscoveryRun
    from app.models.schedule import SweepSchedule
    from app.models.user import User
    from app.models.analytics import AnalyticsHost, AnalyticsExecutionRun, AnalyticsHostResult, AnalyticsVulnerabilitySummary

    _ = (Host, SSHKey, NotificationChannel, Repo, DiscoveryRun, SweepSchedule, User, AnalyticsHost, AnalyticsExecutionRun, AnalyticsHostResult, AnalyticsVulnerabilitySummary)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
