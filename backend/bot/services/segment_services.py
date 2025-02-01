import asyncio
import re
from datetime import datetime, timedelta, time
from functools import partial
from html import escape
from typing import List

from aiogram.exceptions import TelegramForbiddenError, TelegramBadRequest
from db.database import SessionLocal
from db.models import Contract, User, ContractStatusType, SchedulerTask, RoleType, UserSegment, Subscription, \
    SubscriptionStatusType, Task, TaskStatusType, Segment

from db.crud import CommonCRUDOperations

from bot.services.scheduler.scheduler_services import SchedulerServices
from bot.services.user_services import UserServices
import pytz

import loader

from bot.keyboards.contract_keyboard import contract_executor_keyboard

from bot.services.utils_services import UtilsServices
from sqlalchemy import and_, func


class SegmentService:
    def __init__(self, scheduler_services: SchedulerServices):
        self.scheduler_services = scheduler_services
        self.bot = loader.bot
        self.moscow_tz = pytz.timezone("Europe/Moscow")
        self.crud = CommonCRUDOperations()

    async def parse_segments(self):
        """
        Парсит сегменты по таблицам users, subscriptions, contracts
        """
        await self._parse_segments()
        await self.compare_segments()
        # await self.prepare_task()

    async def _parse_segments(self):
        print("parsing segments")
        with SessionLocal() as session:
            search_regex = '[a-zA-Z\.\-\#\+]+'
            users = session.query(User).filter(
                User.is_blocked == False,
                User.is_registered == True,
                User.is_dead == False
            ).all()
            for user in users:
                if not RoleType.FREELANCER in user.roles:
                    continue
                segments = set()
                if user.segments_processed == False:
                    segments = segments.union({i.strip().lower() for i in user.skills})
                    segments = segments.union({i.group().lower() for i in re.finditer(search_regex, user.bio)})
                    session.query(User).where(User.id == user.id).update({"segments_processed": True})
                subscriptions = session.query(Subscription).filter(
                    Subscription.user_id == user.id,
                    Subscription.segments_processed == False,
                    Subscription.status == SubscriptionStatusType.SEND,
                ).all()

                for subscription in subscriptions:
                    segments = segments.union({i.lower() for i in subscription.tags})
                    session.query(Subscription).where(Subscription.id == subscription.id).update({"segments_processed": True})
                current_segments = session.query(UserSegment).filter(
                    UserSegment.user_id == user.id,
                )
                session.add_all([UserSegment(user_id=user.id, segment=i) for i in segments if
                                 i not in [a.segment for a in current_segments]])
                del segments
                contracts = session.query(Contract).filter(
                    Contract.freelancer_id == user.id,
                    Contract.segments_processed == False).all()
                for contract in contracts:
                    contract_segments = set()
                    contract_segments = contract_segments.union(
                        {i.group().lower() for i in re.finditer(search_regex, contract.task.description)})
                    contract_segments = contract_segments.union({i.lower() for i in contract.task.tags})
                    session.query(Contract).where(Contract.id == contract.id).update({"segments_processed": True})
                    for segment in contract_segments:
                        session.query(UserSegment).filter(UserSegment.segment == segment, UserSegment.user_id == user.id).update({"claimed_tasks": UserSegment.claimed_tasks + 1})
                        if contract.status == ContractStatusType.COMPLETED:
                            session.query(UserSegment).filter(UserSegment.segment == segment, UserSegment.user_id == user.id).update({"completed_tasks": UserSegment.completed_tasks + 1})
            session.commit()

    async def compare_segments(self):
        with SessionLocal() as session:
            overall_segments = set(session.query(UserSegment.segment).group_by(UserSegment.segment).having(
                func.count(UserSegment.segment) >= 10).all())
            existing_segments = set(session.query(Segment.name).all())
            diff = overall_segments.difference(existing_segments)
            if diff:
                for segment in diff:
                    session.add(Segment(name=segment[0]))
                session.commit()
                await self.notify_admins([i[0] for i in diff])

    async def notify_admins(self, diff):
        for admin in loader.ADMINS:
                await self.bot.send_message(
                    admin,
                    "Обнаружены новые сегменты\n" + '\n'.join(diff), )

    async def prepare_task(self):
        await self.scheduler_services.add_job(
            object_id=0,
            task_name="segment parsing",
            run_date=self.current_date + timedelta(seconds=60),
            method=self.parse_segments,
            method_name="parse_segments",
            interval=None,
        )

    @property
    def current_date(self):
        """Текущая дата"""
        return datetime.now()
