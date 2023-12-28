from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def push_keyboard():
    """
    Создает клавиатуру для меню настройки оповещений
    :return: клавиатура для меню оповещений
    """
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text='Мои подписки', callback_data='my_subs')]
        ]
    )
