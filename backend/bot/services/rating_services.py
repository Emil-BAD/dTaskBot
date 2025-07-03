import calendar
from datetime import timedelta, datetime
from decimal import Decimal
from random import randint
from typing import List

from aiogram.exceptions import TelegramForbiddenError, TelegramBadRequest

from db.crud import CommonCRUDOperations
from db.database import SessionLocal

import loader

from db.models import (
    User,
    Task,
    Contract,
    Rating,
    RatingHistory,
    RaitingChangeDirection,
    SchedulerTask,
)
from sqlalchemy import or_, and_
from sqlalchemy.orm import Session
from bot.constants.rating import *

from bot.services.scheduler.scheduler_services import SchedulerServices

from bot.keyboards.rating_service_keyboards import rating_bonus_button


class RatingService:
    def __init__(self, scheduler_services: SchedulerServices):
        self.crud = CommonCRUDOperations()
        self.scheduler_services = scheduler_services

    @staticmethod
    async def user_rating_change(
        session: Session,
        users_id: int | List[int],
        change_direction: str,
        score: int,
        comment: str,
    ) -> None:
        """
        Изменение рейтинга пользователя
        :session: сессия
        :user_id: id пользователя чей рейтинг должен быть изменен
        :change_direction: направление изменения рейтинга "+" или "-"
        :score: на сколько должен быть инменен рейтинг
        :comment: комментарий к изменению для истории ризменения
        """
        if isinstance(users_id, List):
            for user_id in users_id:
                await RatingService.user_rating_change(
                    session, user_id, change_direction, score, comment
                )
            return
        user_rating = (
            session.query(Rating).where(Rating.user_id == users_id).one_or_none()
        )
        if not user_rating:
            return

        if change_direction == RaitingChangeDirection.PLUS:
            user_rating.score += Decimal(score)
        elif change_direction == RaitingChangeDirection.MINUS:
            user_rating.score = max(user_rating.score - Decimal(score), Decimal("0.0"))

        session.add(
            RatingHistory(
                user_id=users_id,
                change_direction=change_direction,
                score=score,
                comment=comment,
            )
        )
        session.commit()

        user = session.query(User).where(User.id == users_id).one_or_none()
        try:
            await loader.bot.send_message(
                user.telegram_id,
                f"Ваш рейтинг изменен.\n"
                f"{change_direction} {score} - {comment}\n"
                f"Рейтинг - {round(user_rating.score, 2)}",
            )
        except (TelegramForbiddenError, TelegramBadRequest) as e:
            print(
                f"Пользователь {user.full_name} ({user.telegram_id}) заблокировал бота или чат не найден!\n{e}"
            )

    async def rating_weekly_update(self):
        with SessionLocal() as session:
            users = (
                session.query(User)
                .where(
                    and_(
                        User.is_dead == False,
                        User.is_blocked == False,
                        User.owner_id == None,
                    )
                )
                .all()
            )
            for user in users:

                # для исполнителя
                seven_days_ago = datetime.now() - timedelta(days=7)
                if (
                    session.query(Contract)
                    .where(
                        and_(
                            Contract.freelancer_id == user.id,
                            or_(
                                Contract.deadline_at > seven_days_ago,
                                Contract.work_stopped_at > seven_days_ago,
                            ),
                        )
                    )
                    .count()
                    == 0
                    and session.query(Task)
                    .where(
                        and_(
                            Task.author_id == user.id,
                            Task.created_at > seven_days_ago,
                        )
                    )
                    .count()
                    == 0
                ):
                    await self.user_rating_change(
                        session,
                        user.id,
                        RaitingChangeDirection.MINUS,
                        WEEKLY_RATING_DECREASE,
                        WEEKLY_RATING_DECREASE_COMMENT,
                    )

    @staticmethod
    async def complete_job(session: Session, job_id):
        job = (
            session.query(SchedulerTask)
            .where(SchedulerTask.job_id == job_id)
            .one_or_none()
        )
        if job is None:
            return
        job.is_completed = True
        session.commit()
        if job.is_completed:
            try:
                session.query(SchedulerTask).filter(
                    SchedulerTask.job_id == job_id
                ).delete()
                session.commit()
            except Exception as e:
                print(f"Не удалось удалить джоб {e}")

    async def monthly_rating_bonus_message(self, user_id: int, job_id):
        with SessionLocal() as session:
            user = session.query(User).where(User.id == user_id).one_or_none()
            try:
                await loader.bot.send_message(
                    user.telegram_id,
                    f"Забери бонус сейчас и получи {MONTHLY_RATING_BONUS} балл к рейтингу\n"
                    f"Предложение действительно в течении 1 часа",
                    reply_markup=rating_bonus_button(datetime.now()),
                )
            except (TelegramForbiddenError, TelegramBadRequest) as e:
                print(
                    f"Пользователь {user.full_name} ({user.telegram_id}) заблокировал бота или чат не найден!\n{e}"
                )
            await self.complete_job(session, job_id)

    async def monthly_rating_advance_notification(self, user_id: int, job_id):
        with SessionLocal() as session:
            user = session.query(User).where(User.id == user_id).one_or_none()
            try:
                await loader.bot.send_message(
                    user.telegram_id,
                    f"Сегодня Вы получите сообщение с бонусом. Предложение будет активно в течении 1 часа. Не упусти его!!!",
                )
            except (TelegramForbiddenError, TelegramBadRequest) as e:
                print(
                    f"Пользователь {user.full_name} ({user.telegram_id}) заблокировал бота или чат не найден!\n{e}"
                )
            await self.complete_job(session, job_id)

    async def monthly_rating_bonus(self):
        month = datetime.now().month
        year = datetime.now().year
        last_day = calendar.monthrange(year, month)[1]
        with SessionLocal() as session:
            users = (
                session.query(User)
                .where(
                    and_(
                        User.is_dead == False,
                        User.is_blocked == False,
                        User.owner_id == None,
                    )
                )
                .all()
            )
            for user in users:
                day = randint(1, last_day)
                hour = randint(WORKING_HOURS[0], WORKING_HOURS[1])
                minute = randint(0, 59)
                date = datetime(
                    year=year, month=month, day=day, hour=hour, minute=minute
                )
                await self.scheduler_services.add_job(
                    user.id,
                    f"Ежемесячный бонус к рейтингу пользователя {user.id}",
                    date,
                    self.monthly_rating_bonus_message,
                    "monthly_rating_bonus_message",
                )
                notif_date = datetime(
                    year=year, month=month, day=day, hour=WORKING_HOURS[0], minute=0
                )
                await self.scheduler_services.add_job(
                    user.id,
                    f"Предупреждение о ежемесячном бонусе пользователя {user.id}",
                    notif_date,
                    self.monthly_rating_advance_notification,
                    "monthly_rating_advance_notification",
                )
