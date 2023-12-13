import aio_pika
import asyncio
import loader

from sqlalchemy import and_

from db.database import SessionLocal
from db.models import Task, Subscription, SubscriptionStatusType, SubscriptionType, UserRelationStatusType, UserRelation
from bot.keyboards.new_task_keyboards import *
from loader import bot


# TODO: add check for task status and check for notification type


async def search_tasks_consumer():
    """
    Консюмер принимающий сообщения о поиске заказов по подписке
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
        # создаем канал
        channel = await connection.channel()

        # берем очередь, от которой нужно смотреть сообщения
        queue = await channel.declare_queue('search_tasks', auto_delete=True)

        async with queue.iterator() as queue_iter:
            async for message in queue_iter:
                # обработка сообщений
                async with message.process():
                    # берем сессию БД
                    session = SessionLocal()
                    # берем подписку
                    subscription = session.query(Subscription).filter(Subscription.id == int(message.body.decode())).first()
                    # список актуальных заказов, подходящих подписке
                    tasks = set()
                    # фильтруем заказы
                    filtered = session.query(Task).filter(Task.archived == False).filter(Task.freelancer_id == None)
                    if subscription.type == SubscriptionType.OR:
                        for tag in subscription.tags:
                            tasks.update(filtered.filter(Task.tags.contains([tag])).distinct())
                    else:
                        tasks.update(filtered.filter(Task.tags.contains([subscription.tags])).distinct())
                    if subscription.budget_from:
                        tasks = [task for task in tasks if subscription.budget_from <= task.budget_to and subscription.budget_to >= task.budget_from]
                    final_tasks = []
                    # еще раз фильтруем на предмет блока со стороны подписчиком заказчика
                    for task in tasks:
                        user_relation = session.query(UserRelation).filter(and_(
                            UserRelation.user_id == subscription.user_id,
                            UserRelation.related_user_id == task.author_id)).first()
                        if not user_relation or (
                                user_relation.status != UserRelationStatusType.BLOCKED and user_relation.status != UserRelationStatusType.HIDE_OFFERS):
                            final_tasks.append(task)
                    if not final_tasks:
                        # если заказов нема, уведомляем об этом
                        await bot.send_message(
                            subscription.user.telegram_id,
                            'На данный момент нет заказов, подходящих вашей подписке.'
                        )
                    else:
                        # если есть, отправляем пользователю все найденные заказы
                        message_text = f"""<b>По вашим подпискам опубликован новый заказ!</b>\n
<b>Разместил:</b> %AUTHOR%\n
<b>Заголовок:</b> %TITLE%\n
<b>Описание:</b> %DESCRIPTION%\n
<b>Бюджета:</b> %BUDGET%\n
<b>Срок в днях:</b> %DEADLINE%\n
<b>Теги</b>: %TAGS%"""
                        for task in final_tasks:
                            await bot.send_message(
                                subscription.user.telegram_id,
                                message_text.replace(
                                    '%AUTHOR%',
                                    task.author.full_name + (" @" + task.author.username if task.author.username else "")
                                ).replace(
                                    '%TITLE%',
                                    task.title
                                ).replace(
                                    '%DESCRIPTION%',
                                    task.description
                                ).replace(
                                    '%BUDGET%',
                                    str(task.budget_from) + " - " + str(task.budget_to) + "₽" if task.budget_from else "по договору"
                                ).replace(
                                    '%DEADLINE%',
                                    str(task.deadline_days)
                                ).replace(
                                    '%TAGS%',
                                    ', '.join(task.tags)
                                ),
                                reply_markup=new_task(task, subscription)
                            )
                            await asyncio.sleep(1)


if __name__ == '__main__':
    asyncio.run(search_tasks_consumer())

