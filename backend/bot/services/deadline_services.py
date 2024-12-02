import asyncio
from datetime import datetime, timedelta
from functools import partial

from db.database import SessionLocal
from db.models import Contract, User, ContractStatusType, SchedulerTask

from db.crud import CommonCRUDOperations

from bot.services.scheduler.scheduler_services import SchedulerServices
from bot.services.user_services import UserServices


class DeadlineServices:
    def __init__(self, user_services: UserServices, scheduler_services: SchedulerServices):
        self.user_services = user_services
        self.scheduler_services = scheduler_services
        self.crud = CommonCRUDOperations()

    async def check_deadline(self, contract_id: int):
        """
        Проверяем, не прощел ли срок дедлайна, если прошел, блокируем юзера
        :param contract_id: Айди пользователя
        """
        with SessionLocal() as session:
            contract = self.crud.get_contract_by_id(session, contract_id)
            if contract.status == ContractStatusType.ATWORK:
                await self.user_services.auto_block_user(contract.freelancer_id)

            task = session.query(SchedulerTask).filter_by(contract_id=contract_id).first()
            if task:
                task.is_completed = True
                session.commit()


    async def create_deadline(self, contract_id: int, task_name:str, deadline_date: datetime):
        """
        Создание самого дедлайна через шедулер
        :param contract_id: Айди контракта
        :param deadline_date: Дата дедлайна, после этой дады сработает шедулер
        :param task_name:
        """
        def async_wrapper(_contract_id):
            # Обертка для асинхронного метода, так как шедулера не поддерживает асинхронность
            asyncio.run(self.check_deadline(_contract_id))

        method = partial(async_wrapper, contract_id)
        await self.scheduler_services.add_task(
            contract_id=contract_id,
            task_name=task_name,
            deadline_date=deadline_date,
            method=method,
        )



    @property
    def current_date(self):
        """Текущая дата"""
        return datetime.now()