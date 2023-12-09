from aiogram import Router
from aiogram.filters import Command

import loader
from bot.states.subscription_states import SubscriptionState
from bot.middlewares.default_middleware import DefaultMiddleware
from bot.keyboards.subscription_keyboards import *

from db.models import Subscription, SubscriptionType

import aio_pika

r = Router(name='subscribe_router')
r.message.middleware(DefaultMiddleware())
r.callback_query.middleware(DefaultMiddleware())


@r.message(Command('sub'))
async def set_subscription(cb, state):
    """
    Триггер на команду /sub, запускает форму для создания новой подписки. Сперва запрашивает список тегов
    """
    await state.set_state(SubscriptionState.tags)
    await cb.bot.send_message(
        cb.from_user.id,
        'Давайте настроим вашу первую подписку. Перечислите направления которые вас интересуют, через запятую. '
        'Пример: <b>figma, design, python, fastapi</b>.'
    )


@r.message(SubscriptionState.tags)
async def get_tags(msg, state):
    """
    Получение тегов и предложение выбора типа подписки (И, ИЛИ)
    """
    await state.update_data(tags=[tag.strip().lower() for tag in msg.text.split(',')])
    await state.set_state(SubscriptionState.subscription_type)
    await msg.answer(
        'Выберите с каким оператором искать для вас задачи.\n\n'
        'Если выбираете <b>И</b>, то в задаче должны обязательно присутствовать все теги, '
        'если <b>ИЛИ</b>, то любой из тегов.',
        reply_markup=choose_subcription_type()
    )


@r.callback_query(SubscriptionState.subscription_type)
async def get_subscription_type(cb, state, db_session, user):
    """
    Получаем тип подписки и создаем подписку в базе. Потом отправляем сообщение в консюмер поиска заказов
    """
    # создание экземпляра подписки
    subscription = Subscription(
        user_id=user.id,
        tags=(await state.get_data())['tags'],
        type=SubscriptionType[cb.data]
    )
    # добавление в базу и коммит
    db_session.add(subscription)
    db_session.commit()
    # очищаем состояние и уведомляем об успешном добавлении
    await state.clear()
    await cb.bot.send_message(
        cb.from_user.id,
        'Ваша подписка успешно добавлена. Скоро отправим вам наиболее подходящие заказы.'
    )
    # вызываем продюсер, публикующий сообщение для консюмера по поиску заказов
    await publish_search_task_message(subscription)


async def publish_search_task_message(subscription):
    """
    Продюсер, отправляющий сообщение о создании подписки и необходимости поиска подходящих заказов
    """
    connection = await aio_pika.connect_robust(host=loader.RABBIT_HOST, port=5672, timeout=10)
    async with connection:
        routing_key = 'search_tasks'
        channel = await connection.channel()
        await channel.default_exchange.publish(
            aio_pika.Message(body=str(subscription.id).encode()),
            routing_key=routing_key
        )
