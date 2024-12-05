from html import escape

from db.models import *
from loader import bot
from bot.keyboards.new_task_keyboards import new_task
from distributors.common_filters import filter_task_notif_by_relations

from sqlalchemy import and_, or_
from aiogram.exceptions import TelegramForbiddenError

import asyncio


async def filter_by_relations(task, subs_query, session):
    return [sub for sub in subs_query.distinct() if filter_task_notif_by_relations(task, sub, session)]


async def filter_tags(task, subs_query):
    return subs_query.filter(
        or_(
            and_(
                Subscription.type == SubscriptionType.AND,
                Subscription.tags.contained_by(task.tags)
            ).self_group(),
            and_(
                Subscription.type == SubscriptionType.OR,
                or_(
                    *[Subscription.tags.contains([t]) for t in task.tags]
                ).self_group()
            ).self_group()
        )
    )


async def filter_budget(task, subs_query):
    if task.budget_from is None:
        return subs_query
    return subs_query.filter(
        or_(
            and_(
                Subscription.budget_from <= task.budget_to,
                Subscription.budget_to >= task.budget_from
            ).self_group(),
            Subscription.budget_from == None
        )
    )


async def send_new_task(task, session):
    # получение подписок со схожими тегами
    subscriptions = session.query(Subscription).filter(Subscription.status == SubscriptionStatusType.SEND)
    subscriptions = await filter_tags(task, subscriptions)
    subscriptions = await filter_budget(task, subscriptions)
    subscriptions = await filter_by_relations(task, subscriptions, session)
    subscriptions = [sub for sub in subscriptions if NotificationType.NEWTASKS in sub.user.notification_types]
    # текст сообщения
    message_text = f"""<b>По вашим подпискам опубликован новый заказ!</b>\n
    <b>Разместил:</b> {task.author.full_name + (" @" + task.author.username if task.author.username else "")}\n
    <b>Заголовок:</b> {escape(task.title)}\n
    <b>Описание:</b> {escape(task.description) if task.description else 'Это быстрая задача'}\n
    <b>Бюджета:</b> {str(task.budget_from) + " - " + str(task.budget_to) + "₽" if task.budget_from else "По договору"}\n
    <b>Срок в днях:</b> {task.deadline_days if task.deadline_days else 'По договору'}\n
    <b>Теги</b>: {", ".join(task.tags)}"""
    received = set()
    for sub in subscriptions:
        # ну и проходимся по получателям и отправляем сообщения
        if sub.user.id in received:
            continue
        received.add(sub.user.id)
        try:
            await bot.send_message(
                sub.user.telegram_id,
                message_text,
                reply_markup=new_task(task, sub)
            )
        except TelegramForbiddenError:
            user = session.query(User).filter(User.id == sub.user.id).first()
            user.is_dead = True
            session.commit()
        await asyncio.sleep(1)
    session.close()
