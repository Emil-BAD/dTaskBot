from db.models import User, Distribution, NotificationType

from sqlalchemy import or_, and_
from aiogram.exceptions import TelegramForbiddenError

import loader


async def deploy_new_distribution(distribution: Distribution, db_session):
    """
    Метод отправки рассылки всем пользователям
    :param distribution: Объект рассылки
    :param db_session: Сессия БД
    """
    # получаем список пользователей, у которых включены уведомления платформы и которые относятся к выбранным ролям
    receivers = db_session.query(User).filter(
        and_(
            or_(
                *[User.roles.contains([role]) for role in distribution.roles]
            ),
            User.notification_types.contains([NotificationType.PLATFORM])
        )
    ).all()
    # ведем учет мертвых
    deads_count = 0
    for receiver in receivers:
        try:
            await loader.bot.copy_message(
                receiver.telegram_id,
                from_chat_id=distribution.message_chat_id,
                message_id=distribution.message_id
            )
        except TelegramForbiddenError:
            # учет мертвого
            receiver.is_dead = True
            db_session.commit()
            deads_count += 1
    # уведомляем о завершении рассылки
    await loader.bot.send_message(
        distribution.author.telegram_id,
        f'Рассылка <b>#{distribution.id}</b> завершена\n\n'
        f'<b>Всего получателей:</b> {len(receivers)}\n'
        f'<b>Успешно отправлено:</b> {len(receivers) - deads_count}\n'
        f'<b>Мертвые души:</b> {deads_count}',
        reply_to_message_id=distribution.message_id
    )
