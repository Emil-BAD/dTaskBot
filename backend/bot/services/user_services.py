from db.database import SessionLocal
from datetime import datetime, timedelta
from db.crud import CommonCRUDOperations

from bot.services.utils_services import UtilsServices


class UserServices:
    def __init__(self, utils_services: UtilsServices):
        self.crud = CommonCRUDOperations()
        self.utils_services = utils_services

    async def block_user(self, user_id: int, block_time: int):
        """
        Метод блокировки пользователя, устанавливает время блокировки, и статус
        :param user_id: Айди пользователя
        :param block_time: Время на которое нужно заблокировать
        """
        with SessionLocal() as session:
            user = self.crud.get_user_by_id(session, user_id)
            if user:
                user.banned_until = self.current_date + timedelta(days=block_time)
                user.is_blocked = True
                session.commit()
                session.refresh(user)


    async def auto_block_user(self, user_id: int):
        """
        Метод блокировки пользователя, устанавливает время блокировки, и статус
        :param user_id: Айди пользователя
        :param block_time: Время на которое нужно заблокировать
        """
        with SessionLocal() as session:
            user = self.crud.get_user_by_id(session, user_id)
            if user:
                #user.banned_until = self.current_date + timedelta(days=block_time)
                user.is_blocked = True
                session.commit()

    async def unblock_user(self, user_id: int):
        with SessionLocal() as session:
            user = self.crud.get_user_by_id(session, user_id)
            if user:
                session.refresh(user)
                if user.is_blocked:
                    if user.banned_until:
                        if self.current_date > user.banned_until:
                            user.is_blocked = False
                            user.banned_until = None
                            session.commit()

    async def block_time(self, user_id: int):
        with SessionLocal() as session:
            user = self.crud.get_user_by_id(session, user_id)
            if user and user.is_blocked:
                if user.banned_until:
                    time_left = user.banned_until - self.current_date

                    banned_time_end = self.utils_services.time_until(time_left)

                    return banned_time_end

    @property
    def current_date(self):
        """Текущая дата"""
        return datetime.now()
