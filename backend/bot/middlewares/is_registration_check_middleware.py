from aiogram import BaseMiddleware
from db.database import SessionLocal
from db.models import User
import loader

class IsRegistrationCheckMiddleware(BaseMiddleware):
    """
    Данный мидлвар предназначен для того, чтобы проверять регистрацию пользователя.\n
    """

    async def __call__(self, handler, event, data):
        """
        Срабатывание мидлваря

        :param handler: вызываемый хендлер
        :param event: событие обновления
        :param data: данные передаваемые в хендлер
        :return: None
        """
        with SessionLocal() as session:
            user = session.query(User).filter(User.telegram_id == event.from_user.id).first()

            if event.chat.type == 'private':
                return await handler(event, data)
            else:
                if not user or not user.is_registered:
                    await event.answer(
                    f'Для регистрации перейдите в личные сообщения <a href="{loader.BOT_ADDRESS}?start">Запуск</a>',
                    parse_mode='HTML')
                else:
                    return await handler(event, data)