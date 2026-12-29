import asyncio

from dotenv import load_dotenv  # Codex
from config import Settings
from src.routers import master_router

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.methods import DeleteWebhook

async def run():
    load_dotenv()  # Codex — загружает .env, сохраняя уже заданные переменные.
    bot = Bot(token=Settings.bot_token, default=DefaultBotProperties(parse_mode="HTML"))
    dp = Dispatcher()
    dp.include_router(master_router)
    await bot(DeleteWebhook(drop_pending_updates=True))
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(run())  # Codex
