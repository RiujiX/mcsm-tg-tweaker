import asyncio
import os

from src.sdk import MCSSDK
from config import COOL_GUYS, ENV_KEYS, INSTANCE_STRINGS, Settings, load_config
from src.routers import master_router

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.methods import DeleteWebhook

async def run():
    # Проверяем настройки до обращения к Telegram.
    try:
        load_config()
    except ValueError as exc:
        raise SystemExit(str(exc)) from None
    missing = [key for key in ENV_KEYS if not os.getenv(key, "").strip()]
    if missing:
        raise SystemExit("Set the following variables in .env: " + ", ".join(missing))
    if not COOL_GUYS or not INSTANCE_STRINGS:
        print("Check config.yaml: COOL_GUYS or INSTANCE_STRINGS is empty.")
    bot = Bot(token=Settings.bot_token, default=DefaultBotProperties(parse_mode="HTML"))
    dp = Dispatcher()
    dp.include_router(master_router)
    try:
        await bot(DeleteWebhook(drop_pending_updates=True))
        await dp.start_polling(bot)
    finally:
        await MCSSDK.close()

if __name__ == "__main__":
    asyncio.run(run())
