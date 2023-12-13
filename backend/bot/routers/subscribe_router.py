from aiogram import Router, F
from aiogram.filters import Command

import loader
from bot.states.subscription_states import SubscriptionState
from bot.middlewares.default_middleware import DefaultMiddleware
from bot.keyboards.subscription_keyboards import *

from db.models import Subscription, SubscriptionType, SubscriptionStatusType

import aio_pika

r = Router(name='subscribe_router')
r.message.middleware(DefaultMiddleware())
r.callback_query.middleware(DefaultMiddleware())


@r.callback_query(F.data.startswith('turn_off_sub'))
async def turn_off_sub_handler(cb, db_session, user):
    subscription_id = int(cb.data.replace('turn_off_sub:', ''))
    subscription = db_session.query(Subscription).filter(Subscription.id == subscription_id).first()
    subscription.status = SubscriptionStatusType.DONTSEND
    db_session.commit()
    await cb.message.edit_reply_markup(None)
    await cb.answer('⚠️Теперь данная подписка отключена')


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
    await state.set_state(SubscriptionState.budget)
    await msg.answer(
        'Напишите бюджет проекта в формате {от}-{до}. Числа должны быть <b>БЕЗ ПРОБЕЛОВ</b>. '
        'Или выберите один из вариантов ниже👇',
        reply_markup=choose_budget()
    )


@r.message(SubscriptionState.budget)
async def get_budget_msg(msg, state):
    """
    Получает бюджет задачи (через ручное написание), запрашивает срок задачи.
    """
    try:
        budget_from = int(msg.text.split('-')[0])
        budget_to = int(msg.text.split('-')[1])
        assert budget_from <= budget_to
    except:
        await msg.answer(
            'Неправильный формат. Бюджет должен указывать в формате {от}-{до}. БЕЗ ПРОБЕЛОВ. Пример:\n\n'
            '55000-90000'
        )
    else:
        await state.set_state(SubscriptionState.subscription_type)
        await msg.answer(
            'Выберите с каким оператором искать для вас задачи.\n\n'
            'Если выбираете <b>И</b>, то в задаче должны обязательно присутствовать все теги, '
            'если <b>ИЛИ</b>, то любой из тегов.',
            reply_markup=choose_subcription_type()
        )


@r.callback_query(SubscriptionState.budget)
async def get_budget_cb(cb, state):
    if cb.data == 'none':
        await state.update_data(budget_from=None, budget_to=None)
    else:
        budget = [int(i) for i in cb.data.split('-')]
        await state.update_data(budget_from=budget[0], budget_to=budget[1])
    await state.set_state(SubscriptionState.subscription_type)
    await cb.message.delete()
    await cb.bot.send_message(
        cb.from_user.id,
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
    data = await state.get_data()
    subscription = Subscription(
        user_id=user.id,
        type=SubscriptionType[cb.data],
        **data
    )
    # добавление в базу и коммит
    db_session.add(subscription)
    db_session.commit()
    # очищаем состояние и уведомляем об успешном добавлении
    await state.clear()
    await cb.message.delete()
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
