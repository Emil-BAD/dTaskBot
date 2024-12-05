import asyncio
from datetime import datetime, timedelta, time
from functools import partial
from html import escape

from db.database import SessionLocal
from db.models import Contract, User, ContractStatusType, SchedulerTask

from db.crud import CommonCRUDOperations

from bot.services.scheduler.scheduler_services import SchedulerServices
from bot.services.user_services import UserServices
import pytz

import loader

from bot.keyboards.contract_keyboard import contract_executor_keyboard

from bot.services.utils_services import UtilsServices


class DeadlineServices:
    HOURS_IN_DAY = 24

    def __init__(self, user_services: UserServices, scheduler_services: SchedulerServices, utils_services: UtilsServices):
        self.user_services = user_services
        self.scheduler_services = scheduler_services
        self.utils_services = utils_services
        self.bot = loader.bot
        self.moscow_tz = pytz.timezone("Europe/Moscow")
        self.crud = CommonCRUDOperations()

    async def trigger_deadline_actions(self, contract_id: int):
        """
        Проверяем, не прошел ли срок дедлайна, если прошел, блокируем юзера
        :param contract_id: Айди пользователя
        """
        with SessionLocal() as session:
            contract = self.crud.get_contract_by_id(session, contract_id)
            if contract.status == ContractStatusType.ATWORK:
                await self.user_services.auto_block_user(contract.freelancer_id)

            task = session.query(SchedulerTask).filter_by(object_id=contract_id).first()
            if task:
                task.is_completed = True
                session.commit()


    async def set_deadline_notification(self, contract_id: int, task_id: int, task_name: str):
        with SessionLocal() as session:
            contract = self.crud.get_contract_by_id(session, contract_id)
            task = self.crud.get_task_by_id(session, task_id)

            start_time = time(12, 0)  # 9:00 утра
            end_time = time(23, 0)  # 21:00 вечера
            available_hours = 12  # Количество часов в диапазоне (с 9 до 21)

            total_reminders = task.number_of_reminders
            days_to_deadline = contract.deadline_days

            # Время между напоминаниями в пределах всего периода (в часах)
            total_hours = days_to_deadline * available_hours
            interval = total_hours / total_reminders  # Интервал между напоминаниями в часах

            # Устанавливаем начальную дату и время с учетом московского часового пояса
            today = datetime.now(pytz.utc).astimezone(self.moscow_tz)
            current_date = today.replace(hour=start_time.hour, minute=start_time.minute, second=0, microsecond=0)

            # Убедимся, что первое напоминание отправляется не ранее 9 утра
            if current_date < today:
                current_date += timedelta(days=1)
                current_date = current_date.replace(hour=start_time.hour, minute=start_time.minute)

            for _ in range(total_reminders):
                # Добавляем интервал времени к текущему напоминанию
                reminder_time = current_date + timedelta(hours=interval)

                # Если напоминание выходит за пределы текущего дня, переносим на следующий
                while reminder_time.time() > end_time:
                    reminder_time += timedelta(days=1)
                    reminder_time = reminder_time.replace(hour=start_time.hour, minute=start_time.minute)

                # Если напоминание выходит за пределы дедлайна, завершаем процесс
                if (reminder_time - today).days > days_to_deadline:
                    break

                # Убедимся, что напоминание в московском часовом поясе
                reminder_time = reminder_time.astimezone(self.moscow_tz)

                # Добавляем задачу
                await self.scheduler_services.add_task(
                    contract_id,
                    task_name,
                    reminder_time,
                    self.deadline_notification_message
                )

                # Обновляем дату для следующего напоминания
                current_date = reminder_time

    async def deadline_notification_message(self, contract_id):
        with SessionLocal() as session:
            contract = self.crud.get_contract_by_id(session, contract_id)
            if contract:
                deadline_at = datetime.strptime(contract.deadline_at, "%Y-%m-%d %H:%M:%S.%f")
                time_left = deadline_at - self.current_date

                if time_left.total_seconds() <= 0:
                    return "Дедлайн уже истек."

                deadline_time = self.utils_services.time_until(time_left)

                await self.bot.send_message(
                    chat_id=1211718517,
                    text=(
                        f"<b>Текущая задача</b>: {contract.task.title}\n\n"
                        f"<b>Описание задачи</b>: {contract.task.description}\n\n"
                        f"Заказчик: {contract.task.author.full_name} @{contract.task.author.username}\n\n"
                        f"Согласованная сумма договора: {contract.budget} руб.\n\n"
                        f"<b>На выполнение этой задачи осталось:</b> {deadline_time}"
                    ),
                    reply_markup=contract_executor_keyboard(contract),
                )
            await self.scheduler_services.remove_complete_tasks()

    async def set_deadline(self, contract_id: int, task_name:str, deadline_date: datetime):
        """
        Создание самого дедлайна через шедулер
        :param contract_id: Айди контракта
        :param deadline_date: Дата дедлайна, после этой дады сработает шедулер
        :param task_name:
        """
        await self.scheduler_services.add_task(
            object_id=contract_id,
            task_name=task_name,
            run_date=deadline_date,
            method=self.trigger_deadline_actions,
        )


    @property
    def current_date(self):
        """Текущая дата"""
        return datetime.now()