from aiogram import Router, F
from aiogram.filters import Command

from db.models import Offer

r = Router()


@r.callback_query(F.data.startswith('make_offer'))
async def make_offer_handler(cb, state):
    pass
