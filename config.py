import os

from aiogram import Bot
from aiogram.client.default import DefaultBotProperties


class _EnvVar:
    def __init__(self, name: str, prefix: str = ""):
        self.name = name
        self.prefix = prefix

    def __get__(self, instance, owner) -> str:
        return self.prefix + os.environ[self.name]


class Settings:
    bot_token = _EnvVar("BOT_TOKEN")
    daemon_api_key = _EnvVar("MCS_DAEMON_API_KEY")
    daemon_host = _EnvVar("MCS_DAEMON_HOST")
    daemon_id = _EnvVar("MCS_DAEMON_ID")
    daemon_url = _EnvVar("MCS_DAEMON_HOST", prefix="http://")


INSTANCE_STRINGS: list[str] = []
INSTANCE_WHITELIST_COMMANDS: list[str] = [
    "op", "deop", "stop", "time", "weather", "gamemode", "difficulty", "whitelist", "ban", "pardon", "kick",
    "say", "me"
]
COOL_GUYS: list[int] = []