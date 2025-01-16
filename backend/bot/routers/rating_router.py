from datetime import datetime, timedelta

from aiogram import Router, F, types

from bot.services.rating_services import RatingService

from db.models import User, RaitingChangeDirection

from bot.constants.rating import *

r = Router(name='rating_router')


@r.callback_query(F.data.startswith("bonus_"))
async def rating_query(callback: types.CallbackQuery, db_session):
    message_datetime = callback.data.split("_")[1]
    await callback.message.delete_reply_markup()
    if message_datetime < str(datetime.now() - timedelta(hours=1)):
        await callback.answer("Срок действия предложения истек")
    else:
        user = db_session.query(User).where(User.telegram_id == callback.from_user.id).first()
        await RatingService.user_rating_change(
            db_session,
            user.id,
            RaitingChangeDirection.PLUS,
            MONTHLY_RATING_BONUS,
            MONTHLY_RATING_BONUS_COMMENT
        )