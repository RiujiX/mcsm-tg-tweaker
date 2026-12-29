from collections.abc import Awaitable
from typing import Any, Callable, Dict

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject

class WhiteList(BaseMiddleware):
    def __init__(self, whitelisted: list[int] = []):
        self.wc: list[int] = whitelisted
        super().__init__()

    async def __call__(
        self,
        handler: Callable[[Message, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any]
    ):
        if isinstance(event, CallbackQuery):
            if event.from_user.id in self.wc:
                return await handler(event, data)
            else:
                return await event.message.delete()
        else:
            if event.from_user.id in self.wc:
                return await handler(event, data)
            else:
                return await event.answer("Кто такой вообще?")