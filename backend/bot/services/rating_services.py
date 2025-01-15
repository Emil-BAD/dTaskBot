from aiogram import Bot
from db.crud import CommonCRUDOperations
from db.database import SessionLocal

import loader

from db.models import User
from sqlalchemy import or_, and_


class RatingService:
    def __init__(self):
        self.bot: Bot = loader.bot
        self.crud = CommonCRUDOperations()

    async def rating_weekly_update(self):
        with SessionLocal() as session:
            users = session.query(User).where(and_(User.is_dead == False, User.is_blocked == False)).all()
            for user in users:
                await self.bot.send_message(user.telegram_id, "Привет по крону")


    async def rating_monthly_distribution(self):
        pass