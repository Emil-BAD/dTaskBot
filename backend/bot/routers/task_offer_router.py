from aiogram import Router, F, types

import loader
from bot.states.task_offer_states import *
from db.models import Offer, Task, Message, MessageContextType, MessageSourceType, MessageType
from db.crud import CommonCRUDOperations as crud

r = Router()


@r.callback_query(F.data.startswith('make_offer'))
async def make_offer_handler(cb, state):
    await state.update_data(task_id=int(cb.data.replace('make_offer:', '')))
    await state.set_state(MakeOfferState.description)
    await cb.message.edit_reply_markup(None)
    await cb.bot.send_message(
        cb.from_user.id,
        'Напишите описание вашему отклику на проект'
    )


@r.message(MakeOfferState.description)
async def get_description(msg, state):
    await state.update_data(description=msg.text)
    await state.set_state(MakeOfferState.budget)
    await msg.answer(
        'Укажите бюджет вашего предложения в рублях. Напишите ЦЕЛОЕ число БЕЗ ПРОБЕЛОВ, ЗАПЯТЫХ И ТОЧЕК.'
    )


@r.message(MakeOfferState.budget)
async def get_budget(msg, state):
    try:
        await state.update_data(budget=int(msg.text))
    except:
        await msg.answer('Неправильный формат. Число должно быть ЦЕЛЫМ, БЕЗ ПРОБЕЛОВ, ЗАПЯТЫХ И ТОЧЕК')
    else:
        await state.set_state(MakeOfferState.deadline)
        await msg.answer('Укажите срок в днях, в течении которого вы собираетесь сделать проект')


@r.message(MakeOfferState.deadline)
async def get_deadline(msg: types.Message, state, db_session, user):
    try:
        await state.update_data(deadline_days=int(msg.text))
    except ValueError:
        await msg.answer('Неправильный формат. Напишите целое число дней.')
    else:
        await msg.answer('Создаем и отправляем ваш отклик...')
        data = await state.get_data()
        offer = crud.create_offer(db_session, author_id=user.id, **data)

        pfp = await msg.from_user.get_profile_photos(limit=1)
        await msg.bot.send_message(
            offer.task.author.telegram_id,
            f'У вас новый отклик на заказ {offer.task.title}\n\n'
            f'Исполнитель: {user.full_name}\n'
            f'Фото: {"есть" if pfp else "нет"}\n'
            f'Дата регистрации: {user.created_at}\n\n'
            f'Отклики по данной задаче: {loader.URL}/offers/client?token={offer.task.author.token}&task_id={offer.task_id}\n\n'
            f'Отклик по всем задачам: <a href="{loader.URL}/offers/client?token={offer.task.author.token}">тут</a>\n'
            f'Все ваши задачи: <a href="{loader.URL}/tasks/client?token={offer.task.author.token}">тут</a>\n'
            f'API-документация: <a href="{loader.URL}/docs">тут</a>\n\n'
            f'Ваш токен: <code>{offer.task.author.token}</code>',
            disable_web_page_preview=True
        )
        await msg.answer('Ваш отклик успешно отправлен.')
        await state.clear()
