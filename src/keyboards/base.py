from aiogram.types import InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
from src.sdk.mcssdk import MCSSDK, InstanceDetail
from config import INSTANCE_STRINGS

async def BuildInstanceKeyboard():
    keyboard = InlineKeyboardBuilder()
    for Instance in await MCSSDK.GetInstanceList():
        if Instance.instanceUuid in INSTANCE_STRINGS:
            keyboard.row(InlineKeyboardButton(
                text=Instance.config.nickname, 
                callback_data=f"instance:{Instance.instanceUuid}", 
                style="success" if Instance._status == 3 else "danger"
            )
        )

    return keyboard.as_markup()

async def BuildInstanceManagerKeyboard(instance: InstanceDetail):
    keyboard = InlineKeyboardBuilder()
    match instance._status:
        case 3:
            keyboard.row(InlineKeyboardButton(text="🔴 Остановить", callback_data=f"exec:{instance.instanceUuid}:stop"))
        # Codex — переходные кнопки повторно запрашивают статус без команды управления.
        case 2:
            keyboard.row(InlineKeyboardButton(text="🟡 Запуск... 🔄", callback_data=f"instance:{instance.instanceUuid}"))
        case 1:
            keyboard.row(InlineKeyboardButton(text="🟠 Остановка... 🔄", callback_data=f"instance:{instance.instanceUuid}"))
        case 0:
            keyboard.row(InlineKeyboardButton(text="🟢 Запустить", callback_data=f"exec:{instance.instanceUuid}:start"))
        case -1:
            keyboard.row(InlineKeyboardButton(text="🟣 Технические работы", callback_data="nothing"))

    keyboard.row(InlineKeyboardButton(text="👾 Выполнить команду", callback_data=f"exec:{instance.instanceUuid}:command"))
    keyboard.row(InlineKeyboardButton(text="Назад", callback_data="start"))
    return keyboard.as_markup()
