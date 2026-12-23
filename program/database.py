from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from models import Base

# База данных - это один файл shop.db в папке проекта
engine = create_async_engine("sqlite+aiosqlite:///shop.db")
Session = async_sessionmaker(engine, expire_on_commit=False)


async def init_db():
    # Создаёт все таблицы, если их ещё нет
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)