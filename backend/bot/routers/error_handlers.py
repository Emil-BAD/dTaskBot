from aiogram import Router, F
from aiogram.exceptions import TelegramForbiddenError
from aiogram.filters import ExceptionTypeFilter
from aiogram.types import ErrorEvent, Message

from bot.constants.rating import USERS_INVOLVEMENT_RATING_DECREASE, USERS_INVOLVEMENT_RATING_DECREASE_COMMENT
from db.database import SessionLocal
from db.models import User, RaitingChangeDirection
from bot.services.rating_services import RatingService

r = Router()


@r.error(ExceptionTypeFilter(TelegramForbiddenError), F.update.message.as_("message"))
async def error_handler(event: ErrorEvent, message: Message):
    with SessionLocal() as session:
        telegram_id = event.from_user.id
        user = session.query(User).filter(User.telegram_id == telegram_id).first()
        user.is_dead = True
        rating = user.rating
        rating.score = 0
        if user.reff_telegram_id:
            ref_user = session.query(User).filter(User.telegram_id == user.reff_telegram_id).first()
            if ref_user:
                await RatingService.user_rating_change(
                    session=session,
                    users_id=ref_user.id,
                    change_direction=RaitingChangeDirection.MINUS,
                    score=USERS_INVOLVEMENT_RATING_DECREASE,
                    comment=USERS_INVOLVEMENT_RATING_DECREASE_COMMENT

                )
        session.commit()
    pass
