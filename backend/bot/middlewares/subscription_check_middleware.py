from typing import Any, Awaitable, Callable, Dict
from aiogram import BaseMiddleware, types
from sqlalchemy.orm import Session
from db.models import User
import loader

class SubscriptionCheckMiddleware(BaseMiddleware):
    """Middleware для проверки подписки на канал"""
    
    async def __call__(
        self,
        handler: Callable[[types.Message, Dict[str, Any]], Awaitable[Any]],
        event: types.Message | types.CallbackQuery,
        data: Dict[str, Any]
    ) -> Any:
        db_session: Session = data['db_session']
        user_id = event.from_user.id
        
        user = db_session.query(User).filter(User.telegram_id == user_id).first()
        
        if not user:
            user = User(
                telegram_id=user_id,
                username=event.from_user.username,
                full_name=event.from_user.full_name,
            )
            db_session.add(user)
            db_session.commit()
            data['user'] = user
        
        if isinstance(event, types.Message) and event.text and event.text.startswith('/'):
            data['last_command'] = event.text
        
        if isinstance(event, types.Message):
            chat_type = event.chat.type
        elif isinstance(event, types.CallbackQuery):
            chat_type = event.message.chat.type
        else:
            return await handler(event, data)

        # Проверяем только личные сообщения
        if chat_type != 'private':
            return await handler(event, data)
            
        try:
            required_channel_id = loader.REQUIRED_CHANNEL_ID
            if required_channel_id is None:
                print("REQUIRED_CHANNEL_ID is not set in the environment.")
                await event.answer("Ошибка: ID канала не установлен. Пожалуйста, свяжитесь с администратором.")
                return
                       
            required_channel_id = int(required_channel_id)
            chat_member = await event.bot.get_chat_member(
                chat_id=required_channel_id, 
                user_id=user_id
            )
            
            # Если пользователь не подписан или вышел из канала
            if chat_member.status in ['left', 'kicked', 'banned']:
                await event.answer(
                    f"Подпишись на <a href='https://t.me/{loader.REQUIRED_CHANNEL_USERNAME}'>моего основателя в телеграм</a>.\n\n"
                    "Рушан делает единую безопасную экосистему для современного рынка удаленных вакансий.\n\n"
                    "отписка от канала ведёт к обраной блокировке функционала",
                    reply_markup=types.InlineKeyboardMarkup(
                        inline_keyboard=[
                            [
                                types.InlineKeyboardButton(
                                    text="ОТКРЫТЬ КАНАЛ",
                                    url=f"https://t.me/{loader.REQUIRED_CHANNEL_USERNAME}"
                                )
                            ],
                            [
                                types.InlineKeyboardButton(
                                    text="продолжить",
                                    callback_data="continue"
                                )
                            ]
                        ]
                    ),
                    parse_mode='HTML'
                )
                return
                
            # Если пользователь подписан, продолжаем обработку команды
            return await handler(event, data)
            
        except Exception as e:
            print(f"Error checking subscription: {e}")
            # В случае ошибки пропускаем проверку
            return await handler(event, data) 