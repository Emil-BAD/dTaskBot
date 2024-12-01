from db.database import SessionLocal
from datetime import datetime, timedelta
from db.crud import CommonCRUDOperations


class UserServices:
    def __init__(self):
        self.crud = CommonCRUDOperations()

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
                    print(f'{self.current_date} {user.banned_until}')
                    banned_time_end = user.banned_until - self.current_date
                    days_left = banned_time_end.days
                    hours_left, remainder = divmod(banned_time_end.seconds, 3600)
                    minutes_left, seconds_left = divmod(remainder, 60)

                # Окончания для дней
                    day_endings = ["день", "дня", "дней"]

                    # Окончания для часов
                    hour_endings = ["час", "часа", "часов"]

                    # Окончания для минут
                    minute_endings = ["минута", "минуты", "минут"]

                    # Логика вывода в зависимости от оставшегося времени
                    if days_left >= 1:
                        return f"До конца блокировки осталось: {days_left} {self._get_ending(days_left, day_endings)} и {minutes_left} {self._get_ending(minutes_left, minute_endings)}."
                    elif hours_left >= 1:
                        return f"До конца блокировки осталось: {hours_left} {self._get_ending(hours_left, hour_endings)} и {minutes_left} {self._get_ending(minutes_left, minute_endings)}."
                    else:
                        return f"До конца блокировки осталось: {minutes_left} {self._get_ending(minutes_left, minute_endings)}."

    @property
    def current_date(self):
        """Текущая дата"""
        return datetime.now()

    @staticmethod
    def _get_ending(number, endings):
        if 11 <= number % 100 <= 14:
            return endings[2]
        else:
            i = number % 10
            if i == 1:
                return endings[0]
            elif 2 <= i <= 4:
                return endings[1]
            else:
                return endings[2]
