from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def unban_contract_keyboard(contract_id: int) -> InlineKeyboardMarkup:
    """_summary_
    Клавиатура заказщика для разблокировки исполнителя
    Args:
        contract_id (int): contract ID
    """
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Разблокировать", callback_data=f"unban_event:{contract_id}:unban")],
            [InlineKeyboardButton(text="Пропустить", callback_data=f"unban_event:{contract_id}:skip")]
        ]
    )


def myblocks_unban_contract_keyboard(contract_id: int) -> InlineKeyboardMarkup:
    """_summary_
    Клавиатура заказщика для разблокировки исполнителя
    Args:
        contract_id (int): contract ID
    """
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Разблокировать", 
                                  callback_data=f"myblocks_unban_event:{contract_id}"
                                  )]
        ]
    )
