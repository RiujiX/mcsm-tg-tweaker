import asyncio  # Codex — стандартная библиотека Python.

from aiogram import F, Bot, Router, html
from aiogram.filters import Command, StateFilter
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from aiogram.fsm.context import FSMContext
from aiogram.utils.keyboard import InlineKeyboardBuilder
from src.sdk import MCSSDK

from config import INSTANCE_STRINGS
from . import instance_status  # Codex — фоновые обновления карточек.
from src.console_log import clean_console_log
from src.keyboards.base import BuildInstanceKeyboard, BuildInstanceManagerKeyboard
from src.routers.states import BaseStates

import loc

router = Router()
router.shutdown.register(instance_status.shutdown_watches)

@router.message(Command("start"), StateFilter("*"))
@router.callback_query(F.data == "start", StateFilter("*"))
async def entry(handle: Message | CallbackQuery, state: FSMContext):
    if isinstance(handle, CallbackQuery):
        await instance_status.cancel_watch(handle.message)
        await handle.answer()
    await state.clear()
    instance_keyboard: InlineKeyboardMarkup = await BuildInstanceKeyboard()
    if isinstance(handle, Message):
        await handle.answer(loc.greeting_msg, reply_markup=instance_keyboard)
    else:
        await handle.message.edit_text(loc.greeting_msg, reply_markup=instance_keyboard)

@router.callback_query(F.data.startswith("instance:"), StateFilter(None, BaseStates.HandleConsoleCommand))
async def instance_callback(call: CallbackQuery, state: FSMContext):
    instance_uuid = call.data.removeprefix("instance:")
    if instance_uuid not in INSTANCE_STRINGS:
        return await call.answer("Инстанс недоступен")
    await call.answer()
    await state.clear()
    await instance_status.cancel_watch(call.message)
    instance_status.watch(call.message, instance_uuid)


@router.callback_query(F.data == "nothing")
async def status_hint(call: CallbackQuery):
    await call.answer("Операция пока недоступна")


@router.callback_query(F.data.startswith("exec:"))
async def exec_callback(call: CallbackQuery, state: FSMContext):
    instance_uuid, _, action = call.data.removeprefix("exec:").partition(":")
    if instance_uuid not in INSTANCE_STRINGS or action not in {"start", "stop", "command"}:
        return await call.answer("Инстанс недоступен")
    await call.answer()
    match action:
        case "start" | "stop":
            instance_status.watch(call.message, instance_uuid, action)
        case "command":
            await instance_status.cancel_watch(call.message)
            keyboard = InlineKeyboardBuilder()
            keyboard.add(InlineKeyboardButton(text="Назад", callback_data=f"instance:{instance_uuid}"))
            msg = await call.message.edit_text("👾 Введи команду для выполнения на сервере:", reply_markup=keyboard.as_markup())
            await state.set_state(BaseStates.HandleConsoleCommand)
            await state.update_data(instance_uuid=instance_uuid)
            await state.update_data(msg=msg)

@router.message(StateFilter(BaseStates.HandleConsoleCommand))
async def handle_console_command(message: Message, state: FSMContext, bot: Bot):
    data = await state.get_data()
    instance_uuid = data.get("instance_uuid")
    old_msg = data.get("msg")
    await old_msg.delete()
    await state.clear()

    keyboard = InlineKeyboardBuilder()
    keyboard.add(InlineKeyboardButton(text="Назад", callback_data=f"instance:{instance_uuid}"))

    if not instance_uuid:
        await message.answer("Ошибка: не удалось определить инстанс.", reply_markup=keyboard.as_markup())
        return
    
    command = message.text
    result = await MCSSDK.SendCommandToInstance(instance_uuid, command)
    if result == "BLACKLISTED_COMMAND":
        await message.answer("Ошибка: команда запрещена.", reply_markup=keyboard.as_markup())
        return

    # Колхоз? - да. Работает всегда? - нет конечно. Но нормальное решение слишком сложное для этого мини проекта# Колхоз? - да. Работает всегда? - нет конечно. 
    # Но нормальное решение слишком сложное для этого мини проекта, там идет разброс от доступа по RCON, что сильно идет в разрез задуманной простоты этого инструмента,
    # вплоть до sendRichMessageDraft и MiniApp на вебсокетах реализации с стримингом консоли. Зачем? Чтобы опку выдать? ахвахв.
    await asyncio.sleep(0.15)
    shortlog = await MCSSDK.GetConsoleLog(instance_uuid, limit="512B")
    # Codex добавил очистку лога и его вывод в копируемом блоке кода.
    log = clean_console_log(shortlog.get("data") or "") or "Лог пуст"
    
    Instance = await MCSSDK.GetInstance(instance_uuid)
    await message.answer(
        f"Команда отправлена на сервер.\n"
        f'<pre><code class="language-log">{html.quote(log)}</code></pre>'
    )
    card = await bot.send_message(
        message.chat.id, instance_status.card_text(Instance),
        reply_markup=await BuildInstanceManagerKeyboard(Instance),
    )
    if Instance._status in (1, 2):
        instance_status.watch(card, instance_uuid)
