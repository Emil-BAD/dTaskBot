from html import escape

from aiogram import Router
from aiogram.filters import Command

from bot.states.create_task_states import CreateTaskState
from bot.keyboards.create_task_keyboards import *
from db.models import User, Task

import aio_pika
import loader

r = Router(name='create_task_router')


@r.message(Command('newtask'))
async def newtask_handler(msg, state):
    """
    Триггер на команду /newtask. Начинает форму заполнения нового заказа с заголовка.
    """
    await state.clear()
    await state.set_state(CreateTaskState.title)
    await msg.answer(
        'Дайте заголовок вашей задаче.'
    )



@r.message(Command('newhardtask'))
async def newhardtask_handler(msg, state):
    """
    Триггер на команду /newtask. Начинает форму заполнения нового заказа с заголовка.
    """
    await state.clear()
    await state.set_state(CreateTaskState.title)
    await state.update_data(is_hard=True)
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
        data = await state.get_data()
        if data.get('is_hard'):
            await state.set_state(CreateTaskState.number_of_reminders)
            await msg.answer('Укажите количество напоминаний для задачи.')
        else:
            await confirm_task_sender(msg, state)


@r.message(CreateTaskState.number_of_reminders)
async def reminder_handler(msg, state):
    try:
        int(msg.text)
    except:
        return await msg.answer('Неправильный формат. Число должно быть ЦЕЛЫМ, БЕЗ ПРОБЕЛОВ.')
    else:
        await state.update_data(number_of_reminders=int(msg.text))
        await state.set_state(CreateTaskState.private_content)
        await msg.answer(
            f'<b>Напиши ваш приватный контент, он будет виден исполнителю только после подписания контракта.</b>'
        )


@r.message(CreateTaskState.private_content)
async def private_content_handler(msg, state):
    private_content = msg.text
    await state.update_data(private_content=private_content)
    await confirm_task_sender(msg, state)

async def confirm_task_sender(event, state):
    """
    Метод для запроса подтверждения. Отправляет список параметров и предлагает вариант "подтвердить" и "сбросить"
    """
    task_data = await state.get_data()
    budget = f'от {task_data["budget_from"]}₽ до {task_data["budget_to"]}₽' if task_data["budget_from"] else 'по договору'

    number_of_reminders = (
        f'<b>Количество напоминаний</b>: {task_data["number_of_reminders"]}\n' if task_data.get('number_of_reminders') else ''
    )

    private_content = (
        f'<b>Приватные данные:</b> {task_data["private_content"]}\n\n' if task_data.get('private_content') else ''
    )
    await state.set_state(CreateTaskState.confirm)
    await event.bot.send_message(
        event.chat.id,
        f'<b>Подтвердите данные вашего заказа перед его публикацией:</b>\n\n'
        f'<b>Заголовок:</b> {escape(task_data.get("title"))}\n\n'
        f'<b>Описание:</b> {escape(task_data["description"])}\n\n'
        f'<b>Бюджет:</b> {budget}\n\n'
        f'<b>Срок в днях:</b> {task_data["deadline_days"]}\n\n'
        f'{number_of_reminders}'
        f'{private_content}'
        f'<b>Теги:</b> {", ".join(task_data["tags"])}\n\n',
        reply_markup=confirm_task()
    )


@r.callback_query(CreateTaskState.confirm)
async def confirm_task_handler(cb, state, db_session, user):
    """
    Метод для обработки подтверждения. В случае подтверждения заказа создает заказ и отправляет на рассылку. В случае сброса, сбрасывает
    """
    if cb.data == 'confirm':
        state_data = await state.get_data()

        task = Task(
            author_id=user.id,
            **state_data,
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
