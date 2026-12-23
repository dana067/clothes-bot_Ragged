import asyncio

from aiogram import Bot, Dispatcher

from config import BOT_TOKEN
from database import init_db
from handlers_admin import router as admin_router
from handlers_info import router as info_router
from handlers_order import router as order_router
from handlers_user import router as user_router

dp = Dispatcher()
dp.include_router(user_router)
dp.include_router(order_router)
dp.include_router(info_router)
dp.include_router(admin_router)


async def main():
    await init_db()
    bot = Bot(token=BOT_TOKEN)
    print("Бот запущен. Для остановки нажмите Ctrl+C")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
