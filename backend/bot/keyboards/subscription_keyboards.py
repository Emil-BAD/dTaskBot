from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def choose_budget():
    """
    Создает клавиатуру для выбора бюджета задачи.
    :return: Клавиатура с вариантами бюджета
    """
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text='0₽ - 1000₽', callback_data='0-1000'),
             InlineKeyboardButton(text='1000₽ - 10000₽', callback_data='1000-10000')],
            [InlineKeyboardButton(text='10000₽ - 100000₽', callback_data='10000-100000'),
             InlineKeyboardButton(text='Любой', callback_data='none')]
        ]
    )


def choose_subcription_type():
    """
    Создает клавиатуру для выбора типа подписки
    :return: Клавиатура с вариантами для типа подписки
    """
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text='И', callback_data='AND')],
            [InlineKeyboardButton(text='ИЛИ', callback_data='OR')]
        ]
    )
