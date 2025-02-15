from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base


DATABASE_URL = "postgresql+asyncpg://postgres:postgres@localhost:5432/tweeter_corp"


engine = create_async_engine(DATABASE_URL, echo=True)


async_session = async_sessionmaker(
    engine, expire_on_commit=False, class_=AsyncSession
)


session = async_session()
Base = declarative_base()
