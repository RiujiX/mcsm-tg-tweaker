# Codex — обновление одной карточки инстанса до завершения запуска или остановки.
import asyncio
import logging

from aiogram import html
from aiogram.exceptions import (
    TelegramBadRequest, TelegramForbiddenError, TelegramNetworkError,
    TelegramRetryAfter, TelegramServerError,
)
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, Message
from aiohttp import ClientError

import loc
from src.keyboards.base import BuildInstanceManagerKeyboard
from src.sdk import InstanceDetail, MCSSDK

_TIMEOUT = 15 * 60
_tasks: dict[tuple[int, int], asyncio.Task] = {}
_log = logging.getLogger(__name__)


def card_text(instance: InstanceDetail) -> str:
    return loc.instance_data.format(
        instanceNickname=html.quote(instance.config.nickname),
        instanceUuid=html.quote(instance.instanceUuid),
        instanceStatus=instance.status,
    )


async def cancel_watch(message: Message):
    task = _tasks.pop((message.chat.id, message.message_id), None)
    if task:
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)


async def shutdown_watches(**kwargs):
    tasks = list(_tasks.values())
    for task in tasks:
        task.cancel()
    await asyncio.gather(*tasks, return_exceptions=True)


def watch(message: Message, uuid: str, action: str | None = None):
    key = message.chat.id, message.message_id
    if key in _tasks and not _tasks[key].done():
        return

    def finished(task):
        if _tasks.get(key) is task:
            del _tasks[key]
        if not task.cancelled() and (error := task.exception()):
            # Не выводим URL запроса с API-ключом в лог.
            _log.warning("Instance monitor stopped: %s", type(error).__name__)

    task = asyncio.create_task(_monitor(message, uuid, action))
    _tasks[key] = task
    task.add_done_callback(finished)


async def _edit(message, text, markup):
    try:
        await message.edit_text(text, reply_markup=markup)
    except TelegramBadRequest as exc:
        if "message is not modified" not in exc.message.lower():
            raise


async def _monitor(message: Message, uuid: str, action: str | None):
    try:
        async with asyncio.timeout(_TIMEOUT):
            await _track(message, uuid, action)
        return
    except (TelegramBadRequest, TelegramForbiddenError) as exc:
        _log.warning("Не удалось обновить карточку %s: %s", message.message_id, exc.message)
        return
    except TimeoutError:
        reason = "Автообновление завершено через 15 минут. Проверь статус ещё раз."
    except (ClientError, ValueError, KeyError, TypeError) as exc:
        _log.warning("Ошибка MCS для карточки %s: %s", message.message_id, type(exc).__name__)
        reason = "Не удалось подтвердить состояние сервера. Проверь статус ещё раз."

    markup = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔄 Обновить", callback_data=f"instance:{uuid}")],
        [InlineKeyboardButton(text="Назад", callback_data="start")],
    ])
    await _edit(message, f"<code>{html.quote(uuid)}</code>\n{reason}", markup)


async def _read_instance(uuid: str) -> InstanceDetail:
    # Codex — повторять безопасно только чтение статуса.
    for attempt in range(4):
        try:
            async with asyncio.timeout(5):
                return await MCSSDK.GetInstance(uuid)
        except (ClientError, TimeoutError, ValueError, KeyError, TypeError) as exc:
            _log.warning("Ошибка чтения статуса MCS: %s", type(exc).__name__)
            if attempt == 3:
                raise ValueError("MCS unavailable") from None
            await asyncio.sleep(2)


async def _track(message: Message, uuid: str, action: str | None):
    clock = asyncio.get_running_loop().time
    instance = await _read_instance(uuid)
    operation = None
    if action == "start" and instance._status == 0:
        operation = MCSSDK.StartInstance
    elif action == "stop" and instance._status == 3:
        operation = MCSSDK.StopInstance

    if operation:
        try:
            async with asyncio.timeout(15):
                response = await operation(uuid)
        except TimeoutError:
            raise ValueError("MCS command timeout") from None
        if not isinstance(response, dict) or response.get("status") != 200 or response.get("data") is False:
            raise ValueError("MCS command rejected")
        instance = await _read_instance(uuid)

    started = clock()
    previous = None
    while True:
        elapsed = int(clock() - started)
        # Сразу после команды API иногда ещё возвращает исходное состояние.
        waiting = operation and instance._status == (0 if action == "start" else 3)
        if waiting and elapsed < 10:
            await asyncio.sleep(1)
            instance = await _read_instance(uuid)
            continue
        operation = None

        text = card_text(instance)
        if instance._status == 1 and elapsed >= 10:
            minutes, seconds = divmod(elapsed // 10 * 10, 60)
            text += f"\n⏱ Ожидание: {minutes}:{seconds:02d}"
        if text != previous:
            try:
                async with asyncio.timeout(8):
                    await _edit(message, text, await BuildInstanceManagerKeyboard(instance))
            except TelegramRetryAfter as exc:
                await asyncio.sleep(exc.retry_after)
                continue
            except (TimeoutError, TelegramNetworkError, TelegramServerError) as exc:
                _log.warning("Повтор обновления Telegram: %s", type(exc).__name__)
                await asyncio.sleep(2)
                continue
            previous = text
        if instance._status not in (1, 2):
            return
        await asyncio.sleep(2 if elapsed < 60 else 5)
        instance = await _read_instance(uuid)
