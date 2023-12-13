import aio_pika
import asyncio

from sqlalchemy import and_

import loader
from db.database import SessionLocal
from db.models import Task, Subscription, SubscriptionStatusType, SubscriptionType, UserRelation, UserRelationStatusType
from bot.keyboards.new_task_keyboards import *
from loader import bot


# TODO: add check for task status and check for notification type


async def new_task_consumer():
    """
    Консюмер сообщений о новых заказах
    """
    # создаем соединение
    while True:
        try:
            print(loader.RABBIT_HOST)
            connection = await aio_pika.connect_robust(host=loader.RABBIT_HOST, port=5672, timeout=10)
        except:
            await asyncio.sleep(1)
        else:
            break
    async with connection:
        # берем канал
        channel = await connection.channel()

        # берем целевую очередь для принятия сообщений
        queue = await channel.declare_queue('new_task_published', auto_delete=True)

        async with queue.iterator() as queue_iter:
            async for message in queue_iter:
                # обработка поступающих сообщений
                async with message.process():
                    # выводит айди нового заказа
                    print(message.body.decode())
                    # берем сессию из БД
                    session = SessionLocal()
                    # берем объект заказа
                    task = session.query(Task).filter(Task.id == int(message.body.decode())).first()
                    # список пользователей, которым подходит заказ
                    receivers = set()
                    for tag in task.tags:
                        # получение подписок со схожими тегами
                        subscriptions = session.query(Subscription).filter(
                            and_(Subscription.tags.contains([tag]), Subscription.status == SubscriptionStatusType.SEND)).distinct()
                        for sub in subscriptions:
                            if (sub.type == SubscriptionType.AND and set(sub.tags).issubset(task.tags)) or (
                                    sub.type == SubscriptionType.OR):
                                # добавляем пользователя в список получателей, если подписка подходят
                                if not sub.budget_from or (sub.budget_from <= task.budget_to and sub.budget_to >= task.budget_from):
                                    # проверяем не заблокировал ли или не скрыл ли подписчик заказчика
                                    user_relation = session.query(UserRelation).filter(and_(
                                        UserRelation.user_id == sub.user_id, UserRelation.related_user_id == task.author_id)).first()
                                    if not user_relation or (user_relation.status != UserRelationStatusType.BLOCKED and user_relation.status != UserRelationStatusType.HIDE_OFFERS):
                                        receivers.add(sub)
                    # текст сообщения
                    message_text = f"""<b>По вашим подпискам опубликован новый заказ!</b>\n
<b>Разместил:</b> {task.author.full_name + (" @" + task.author.username if task.author.username else "")}\n
<b>Заголовок:</b> {task.title}\n
<b>Описание:</b> {task.description}\n
<b>Бюджета:</b> {str(task.budget_from) + " - " + str(task.budget_to) + "₽" if task.budget_from else "по договору"}\n
<b>Срок в днях:</b> {task.deadline_days}\n
<b>Теги</b>: {", ".join(task.tags)}"""
                    received = set()
                    for sub in receivers:
                        # ну и проходимся по получателям и отправляем сообщения
                        if sub.user.id in received:
                            continue
                        received.add(sub.user.id)
                        await bot.send_message(
                            sub.user.telegram_id,
                            message_text,
                            reply_markup=new_task(task, sub)
                        )
                        await asyncio.sleep(1)


if __name__ == '__main__':
    asyncio.run(new_task_consumer())

