from aiogram import Router
from aiogram.filters import Command

from bot.states.create_task_states import CreateTaskState
from bot.keyboards.create_task_keyboards import *
from db.models import User, Task

import aio_pika
import loader

r = Router(name='create_task_router')


@r.message(Command('newtask'))
async def newtask_handler(msg, state, db_session):
    """
    Триггер на команду /newtask. Начинает форму заполнения нового заказа с заголовка.
    """
    context = 'chat' if msg.chat.type == 'group' else 'private'
    user = db_session.query(User).filter(User.telegram_id == msg.from_user.id, User.context == context).first()

    if not user or not user.is_registered:
        await msg.answer('Пожалуйста, зарегистрируйтесь, чтобы создать новую задачу.')
        return

    await state.set_state(CreateTaskState.title)
    await msg.answer(
        'Дайте заголовок вашей задаче.'
    )


@r.message(CreateTaskState.title)
async def title_handler(msg, state):
    """
    Получает заголовок, запрашивает описание задачи.
    """
    await state.update_data(title=msg.text)
    await state.set_state(CreateTaskState.description)
    await msg.answer(
        'Максимально подробно опишите вашу задачу без внешних ссылок (кроме Notion, Google, Behance, Pinterest)'
    )


@r.message(CreateTaskState.description)
async def description_handler(msg, state):
    """
    Получает описание, запрашивает теги задачи.
    """
    await state.update_data(description=msg.text)
    await state.set_state(CreateTaskState.tags)
    await msg.answer(
        'Теперь отправьте теги для данной задачи (технологии, требования) через запятую. Пример:\n\n'
        '<b>figma, python, design, javascript</b>'
    )


@r.message(CreateTaskState.tags)
async def tags_handler(msg, state):
    """
    Получает теги, запрашивает бюджет задачи.
    """
    await state.update_data(tags=[tag.strip().lower() for tag in msg.text.split(',')])
    await state.set_state(CreateTaskState.price)
    await msg.answer(
        'Напишите бюджет проекта в формате {от}-{до}. Числа должны быть <b>БЕЗ ПРОБЕЛОВ</b>. '
        'Или выберите один из вариантов ниже👇',
        reply_markup=choose_budget()
    )


@r.message(CreateTaskState.price)
async def price_message_handler(msg, state):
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
        await state.update_data(budget_from=budget_from, budget_to=budget_to)
        await state.set_state(CreateTaskState.deadline)
        await msg.answer('Отправьте срок задачи в днях.')


@r.callback_query(CreateTaskState.price)
async def price_handler(cb, state):
    """
    Получает бюджет задачи (из предложенных вариантов), запрашивает срок задачи.
    """
    if cb.data == 'none':
        await state.update_data(budget_from=None, budget_to=None)
    else:
        budget = [int(i) for i in cb.data.split('-')]
        await state.update_data(budget_from=budget[0], budget_to=budget[1])
    await cb.message.delete()
    await state.set_state(CreateTaskState.deadline)
    await cb.message.answer('Напишите срок задачи в днях')


@r.message(CreateTaskState.deadline)
async def deadline_handler(msg, state):
    """
    Получает срок задачи, запрашивает подтверждение данных заказа.
    """
    try:
        int(msg.text)
    except:
        await msg.answer('Неправильный формат. Число дней должно быть ЦЕЛЫМ, БЕЗ ПРОБЕЛОВ.')
    else:
        await state.update_data(deadline_days=int(msg.text))
        await confirm_task_sender(msg, state)


async def confirm_task_sender(event, state):
    """
    Метод для запроса подтверждения. Отправляет список параметров и предлагает вариант "подтвердить" и "сбросить"
    """
    task_data = await state.get_data()
    budget = f'от {task_data["budget_from"]}₽ до {task_data["budget_to"]}₽' if task_data["budget_from"] else 'по договору'
    await state.set_state(CreateTaskState.confirm)
    await event.bot.send_message(
        event.chat.id,
        f'Подтвердите данные вашего заказа перед его публикацией:\n\n'
        f'<b>Заголовок:</b>\n'
        f'{task_data["title"]}\n\n'
        f'<b>Описание:</b>\n'
        f'{task_data["description"]}\n\n'
        f'<b>Бюджет:</b>\n'
        f'{budget}\n\n'
        f'<b>Срок в днях:</b>\n'
        f'{task_data["deadline_days"]}\n\n'
        f'<b>Теги:</b>\n'
        f'{", ".join(task_data["tags"])}',
        reply_markup=confirm_task()
    )


@r.callback_query(CreateTaskState.confirm)
async def confirm_task_handler(cb, state, db_session, user):
    """
    Метод для обработки подтверждения. В случае подтверждения заказа создает заказ и отправляет на рассылку. В случае сброса, сбрасывает
    """
    context = 'chat' if cb.message.chat.type == 'group' else 'private'
    user = db_session.query(User).filter(User.telegram_id == cb.from_user.id, User.context == context).first()

    if cb.data == 'confirm':
        await state.update_data(chat_id=cb.message.chat.id, context=context)
        state_data = await state.get_data()
        task = Task(
            author_id=user.id,
            **state_data
        )
        db_session.add(task)
        db_session.commit()
        await publish_new_task(task)
        await cb.message.edit_text(
            f'Ваша задача успешно создана и опубликована. Она доступна в боте по ссылке {loader.BOT_ADDRESS}?start=task{task.id}',
            reply_markup=None
        )
    else:
        await cb.message.edit_text(
            'Ваша задача сброшена. Создать заново: /newtask',
            reply_markup=None
        )
    await state.clear()


async def publish_new_task(task):
    """
    Продюсер, отправляющий сообщение в консюмер для новых заказов
    """
    # устанавливаем соединение
    connection = await aio_pika.connect_robust(host=loader.RABBIT_HOST, port=5672, timeout=10)
    async with connection:
        # название очереди, вроде как
        routing_key = 'new_task_published'
        # получаем канал
        channel = await connection.channel()
        # публикуем сообщение о новом заказе
        await channel.default_exchange.publish(
            aio_pika.Message(body=str(task.id).encode()),
            routing_key=routing_key
        )