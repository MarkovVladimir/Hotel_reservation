import os
from dotenv import load_dotenv
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import declarative_base

load_dotenv()
engine = create_async_engine(
    f"postgresql+psycopg://{os.getenv('user_name')}:{os.getenv('database_password')}"
    f"@{os.getenv('database_location')}:{os.getenv('database_port')}"
    f"/{os.getenv('database_name')}",
    pool_recycle=3600,
    echo=True,
)
SessionLocal = async_sessionmaker(autoflush=False, bind=engine, expire_on_commit=False)

Base = declarative_base()


async def get_db():
    async with SessionLocal() as db:
        yield db
