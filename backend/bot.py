from aiogram import Bot, Dispatcher
from bot.routers.start_router import r as start_router

import loader
import asyncio


# Инициализация бота и диспетчера
bot = Bot(loader.TOKEN)
dp = Dispatcher()


async def main():
    """
    Мейн функция запуска бота.
    Добавляем роутеры в диспетчера и начинаем проверять обновления.
    """
    dp.include_routers(start_router)
    await dp.start_polling(bot)


if __name__ == '__main__':
    asyncio.run(main())
