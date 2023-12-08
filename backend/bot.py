from aiogram import Bot, Dispatcher

from bot.routers.start_router import r as start_router
from bot.routers.create_task_router import r as create_task_router
from bot.routers.subscribe_router import r as subscribe_router

import loader
import asyncio


# Инициализация бота и диспетчера
bot = Bot(loader.TOKEN, parse_mode='HTML')
dp = Dispatcher()


async def main():
    """
    Мейн функция запуска бота.
    Добавляем роутеры в диспетчера и начинаем проверять обновления.
    """
    dp.include_routers(start_router, create_task_router, subscribe_router)
    await dp.start_polling(bot)


if __name__ == '__main__':
    asyncio.run(main())
