import asyncio
import re
from collections import defaultdict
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

    async def _parse_segments(self):
        print("parsing segments")
        with SessionLocal() as session:
            overall_segments = defaultdict(int)
            search_regex = '[a-zA-Z\.\-\#\+]+'
            users = session.query(User).filter(
                User.is_blocked == False,
                User.is_registered == True,
                User.is_dead == False
            ).all()
            for user in users:
                if user.roles and not RoleType.FREELANCER in user.roles:
                    continue
                segments = set()
                if user.skills:
                    segments = segments.union({i.strip().lower() for i in user.skills if not i is None})
                if user.bio and user.bio != "":
                    segments = segments.union({i.group().lower() for i in re.finditer(search_regex, user.bio)})
                subscriptions = session.query(Subscription).filter(
                    Subscription.user_id == user.id,
                    Subscription.status == SubscriptionStatusType.SEND,
                ).all()
                for subscription in subscriptions:
                    if subscription.tags:
                        segments = segments.union({i.lower() for i in subscription.tags})

                for segment in segments:
                    if segment not in overall_segments:
                        overall_segments[segment] = 0
                    overall_segments[segment] += 1

                del segments
                contracts = session.query(Contract).filter(
                    Contract.freelancer_id == user.id).all()
                for contract in contracts:
                    contract_segments = set()
                    if contract.task and contract.task.description and contract.task.description != "":
                        contract_segments = contract_segments.union(
                            {i.group().lower() for i in re.finditer(search_regex, contract.task.description)})
                    if contract.task and contract.task.tags:
                        contract_segments = contract_segments.union({i.lower() for i in contract.task.tags})
                    for segment in contract_segments:
                        if segment not in overall_segments:
                            overall_segments[segment] = 0
                        overall_segments[segment] += 1
            await self.compare_segments(overall_segments)
            await self.add_user_segments()
            session.commit()

    async def compare_segments(self, overall_segments):
        with SessionLocal() as session:
            existing_segments = set([i[0] for i in session.query(Segment.name).all()])
            overall_segments = set([i for i in overall_segments.keys() if overall_segments[i] >= 10])
            diff = overall_segments.difference(existing_segments)
            if diff:
                for segment in diff:
                    session.add(Segment(name=segment))
                session.commit()
                await self.notify_admins(diff)

    async def add_user_segments(self):
        with SessionLocal() as session:
            search_regex = '[a-zA-Z\.\-\#\+]+'
            session.query(UserSegment).delete()
            users = session.query(User).filter(
                User.is_blocked == False,
                User.is_registered == True,
                User.is_dead == False
            ).all()
            overall_segments = session.query(Segment).all()
            for user in users:
                if not RoleType.FREELANCER in user.roles:
                    continue
                segments = set()
                if user.skills:
                    segments = segments.union({i.strip().lower() for i in user.skills})
                if user.bio:
                    segments = segments.union({i.group().lower() for i in re.finditer(search_regex, user.bio)})
                subscriptions = session.query(Subscription).filter(
                    Subscription.user_id == user.id,
                    Subscription.status == SubscriptionStatusType.SEND,
                ).all()
                for subscription in subscriptions:
                    if subscription.tags:
                        segments = segments.union({i.lower() for i in subscription.tags})
                user_segments = [i.id for i in overall_segments if i.name in segments]
                user_segments = {i: {"completed_tasks": 0, "claimed_tasks": 0, "segment_id": i} for i in user_segments}
                del segments
                contracts = session.query(Contract).filter(
                    Contract.freelancer_id == user.id).all()
                for contract in contracts:
                    contract_segments = set()
                    if contract.task and contract.task.description and contract.task.description != "":
                        contract_segments = contract_segments.union(
                            {i.group().lower() for i in re.finditer(search_regex, contract.task.description)})
                    if contract.task and contract.task.tags:
                        contract_segments = contract_segments.union({i.lower() for i in contract.task.tags})
                    contract_segments = [i.id for i in overall_segments if i.name in contract_segments]
                    for segment in contract_segments:
                        if segment not in user_segments.keys():
                            user_segments[segment] = ({"completed_tasks": 0, "claimed_tasks": 1, "segment_id": segment})
                        else:
                            user_segments[segment]["claimed_tasks"] += 1
                        if contract.status == ContractStatusType.COMPLETED:
                            user_segments[segment]["completed_tasks"] += 1
                session.add_all([UserSegment(user_id=user.id, segment_id=i["segment_id"],
                                             claimed_tasks=i["claimed_tasks"], completed_tasks=i["completed_tasks"]) for
                                 i in user_segments.values()])
            session.commit()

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
