from aiogram import BaseMiddleware
from db.database import SessionLocal
from db.models import User


class DefaultMiddleware(BaseMiddleware):
    """
    Данный мидлвар предназначен для того, чтобы предварительно создавать сессию в БД для каждого хендлера.\n
    Так же предоставляет готовый объект User пользователя, от которого поступило обновление
    """
    async def __call__(self, handler, event, data):
        """
        Срабатывание мидлваря

        :param handler: вызываемый хендлер
        :param event: событие обновления
        :param data: данные передаваемые в хендлер
        :return: None
        """
        db_session = SessionLocal()
        user = db_session.query(User).filter(User.telegram_id == event.from_user.id).first()
        data['db_session'] = db_session
        data['user'] = user
        await handler(event, data)
        db_session.close()
