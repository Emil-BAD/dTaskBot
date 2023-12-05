from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def choose_budget():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text='0₽ - 1000₽', callback_data='0-1000'),
             InlineKeyboardButton(text='1000₽ - 10000₽', callback_data='1000-10000')],
            [InlineKeyboardButton(text='10000₽ - 100000₽', callback_data='10000-100000'),
             InlineKeyboardButton(text='По договору', callback_data='none')]
        ]
    )


def confirm_task():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text='Подтвердить', callback_data='confirm'),
             InlineKeyboardButton(text='Отменить', callback_data='cancel')]
        ]
    )
