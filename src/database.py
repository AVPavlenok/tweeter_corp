from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import declarative_base

DB_URL = "postgresql+asyncpg://postgres:postgres@localhost:5432/tweeter_corp"


engine = create_async_engine(DB_URL, echo=True)


async_session = async_sessionmaker(
    engine, expire_on_commit=False, class_=AsyncSession
)


session = async_session()
Base = declarative_base()
