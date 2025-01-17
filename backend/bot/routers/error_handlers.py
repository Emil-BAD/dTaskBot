from aiogram import Router
from aiogram.exceptions import TelegramForbiddenError

from db.database import SessionLocal
from db.models import User

r = Router()

@r.error()
async def error_handler(error: TelegramForbiddenError):
    with SessionLocal() as session:
        telegram_id = error.update.event.from_user.id
        user = session.query(User).filter(User.telegram_id == telegram_id).first()
        user.is_dead = True
        rating = user.rating
        rating.score = 0
        session.commit()
    pass
