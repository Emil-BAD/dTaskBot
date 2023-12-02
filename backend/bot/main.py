from aiogram import Bot, Dispatcher
from aiogram import F
from aiogram import types

from db.database import SessionLocal
from db.models import User

import loader
import asyncio


bot = Bot(loader.TOKEN)
dp = Dispatcher()


@dp.message(F.text == '/start')
async def start_handler(msg: types.Message):
    user_id = msg.from_user.id
    session = SessionLocal()
    user = session.query(User).filter(User.telegram_id == user_id).first()
    if user:
        await msg.answer('You already exist in DB!')
    else:
        user = User(telegram_id=user_id)
        session.add(user)
        session.commit()
        await msg.answer('You now added to DB!')


async def main():
    await dp.start_polling(bot)


if __name__ == '__main__':
    asyncio.run(main())
