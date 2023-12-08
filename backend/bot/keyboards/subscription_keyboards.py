from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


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
