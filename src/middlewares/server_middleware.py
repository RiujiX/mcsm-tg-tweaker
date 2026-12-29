# Codex — проверяем доступность панели после проверки Telegram ID.
# devlog: я конечно дебила кусок попросил Кодекс это добавить до того как сообразил
# что бот будет запускаться на том же VDS что и MCSManager. Зато радует что такого идиота как я ни одна нейросеть не заменит.
from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message

from src.sdk import MCSSDK


class ServerMiddleware(BaseMiddleware):
    async def __call__(self, handler, event: Message | CallbackQuery, data):
        if await MCSSDK.Ping():
            return await handler(event, data)

        text = "😴 Пока спим"
        if isinstance(event, CallbackQuery):
            return await event.answer(text, show_alert=True)
        return await event.answer(text)
