from typing import Any, Awaitable, Callable, Dict
from aiogram import BaseMiddleware, types
from sqlalchemy.orm import Session
from db.models import User
import loader
from bot.services.s3_services import S3Services


class UserRegistrationMiddleware(BaseMiddleware):
    """Middleware для регистрации пользователей и обработки входящих сообщений"""

    async def __call__(
            self,
            handler: Callable[[types.Message, Dict[str, Any]], Awaitable[Any]],
            event: types.Message | types.CallbackQuery,
            data: Dict[str, Any]
    ) -> Any:
        db_session: Session = data['db_session']
        user_id = event.from_user.id

        # Получаем или создаем пользователя
        user = db_session.query(User).filter(User.telegram_id == user_id).first()

        if not user:
            user = User(
                telegram_id=user_id,
                username=event.from_user.username,
                full_name=event.from_user.full_name,
            )
            # Сохраняем аватарку при создании пользователя
            if isinstance(event, types.Message):
                await self._save_profile_photo(event, user)

            db_session.add(user)
            db_session.commit()
            data['user'] = user

        # Сохраняем последнюю команду
        if isinstance(event, types.Message) and event.text and event.text.startswith('/'):
            data['last_command'] = event.text

        # Проверяем тип чата
        if isinstance(event, types.Message):
            chat_type = event.chat.type
        elif isinstance(event, types.CallbackQuery):
            chat_type = event.message.chat.type
        else:
            return await handler(event, data)

        # Пропускаем только личные сообщения
        if chat_type != 'private':
            return

        return await handler(event, data)

    @staticmethod
    async def _save_profile_photo(event: types.Message, user: User) -> None:
        """Сохраняет фото профиля в S3 хранилище"""
        try:
            photos = await event.from_user.get_profile_photos()
            if photos.photos:
                photo_id = photos.photos[0][-1].file_id
                file_info = await event.bot.get_file(photo_id)
                file = await event.bot.download_file(file_info.file_path)
                object_name = f'profile-photo.{file_info.file_path.split(".")[-1]}'
                s3_client = S3Services()
                user.profile_photo_url = await s3_client.upload_file(
                    object_name=object_name,
                    file=file,
                    user_id=user.telegram_id
                )
        except Exception as e:
            print(f"Error saving profile photo: {e}")
