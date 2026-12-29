from aiogram import Router
from src.middlewares import ServerMiddleware, WhiteList
from config import COOL_GUYS

from .base import router as base_router

master_router: Router = Router()
master_router.include_routers(base_router)
# Codex — обрабатываем и события, для которых нет подходящего хендлера.
for observer in (master_router.message, master_router.callback_query):
    observer.outer_middleware(WhiteList(COOL_GUYS))
    observer.outer_middleware(ServerMiddleware())

__all__ = ["master_router"]