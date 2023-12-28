from aiogram import Router, filters, F

from bot.keyboards import profile_keyboards as kb

import loader

r = Router()


@r.message(filters.Command('referral'))
async def get_referral(msg):
    """
    Команда для получения собственной реферальной ссылки
    :param msg: объект сообщения
    """
    await msg.answer(
        f'Ваша уникальная ссылка для приглашения в телеграм-бота: {loader.BOT_ADDRESS}?start={msg.from_user.id}\n\n'
        f'С каждого исполнителя и заказчика вы будете получать бонусы на платформе!'
    )


async def get_push(event):
    """
    Метод для запуска режима настройки оповещений
    :param event: событие (сообщение, колбек)
    """
    await event.bot.send_message(
        event.from_user.id,
        'Вы запустили режим перенастройки оповещений',
        reply_markup=kb.push_keyboard()
    )


@r.callback_query(F.data == 'push_menu')
async def get_push_callback(cb):
    """
    Запуск режима настройки оповещений с коллбека
    :param cb: коллбек
    """
    await get_push(cb)
    await cb.message.delete()


@r.message(filters.Command('push'))
async def get_push_message(msg):
    """
    Запуск режима настройки оповещений с команды
    :param msg: сообщение
    """
    await get_push(msg)


@r.message(filters.Command('settings'))
async def get_settings(msg):
    pass
