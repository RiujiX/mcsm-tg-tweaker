from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message

from src.sdk import MCSSDK


# Проверяем доступность панели после проверки Telegram ID.
class ServerMiddleware(BaseMiddleware):
    async def __call__(self, handler, event: Message | CallbackQuery, data):
        if await MCSSDK.Ping():
            return await handler(event, data)

        text = "😴 Пока спим"
        if isinstance(event, CallbackQuery):
            return await event.answer(text, show_alert=True)
        return await event.answer(text)
