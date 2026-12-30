import asyncio
from urllib.parse import urlsplit
from typing import Literal

import aiohttp

from config import INSTANCE_STRINGS, INSTANCE_WHITELIST_COMMANDS, Settings
from src.logger import wrn, crit
from .mcsdataclass import InstanceDetail


class MCSSDK:
    session: aiohttp.ClientSession | None = None
    instance_strings = INSTANCE_STRINGS
    base_headers = {"Content-Type": "application/json"}

    @classmethod
    async def _getSession(cls):
        if cls.session is None or cls.session.closed:
            cls.session = aiohttp.ClientSession()
        return cls.session

    @classmethod
    async def close(cls):
        if cls.session and not cls.session.closed:
            await cls.session.close()
            cls.session = None

    # Codex — проверяем только доступность TCP-порта панели MCSManager.
    @staticmethod
    async def Ping() -> bool:
        url = urlsplit(Settings.daemon_url)
        try:
            _, writer = await asyncio.wait_for(asyncio.open_connection(url.hostname, url.port or 80), 1.5)
            writer.close()
            return True
        except (OSError, TimeoutError):
            return False

    @staticmethod
    def _auth(endpoint: str) -> str:
        if not Settings.daemon_id:
            crit("Daemon ID is not set!")
            raise ValueError("Daemon ID is not set!")
        return f"{endpoint}/?apikey={Settings.daemon_api_key}"

    # TODO: Сюда можно было и кеш добавить как будто, но я не уверен, что это нужно. В любом случае, если кеш будет нужен, то его можно будет добавить в виде декоратора.
    @staticmethod
    async def GetInstanceList() -> list[InstanceDetail]:
        session = await MCSSDK._getSession()
        url = MCSSDK._auth(f"{Settings.daemon_url}/api/service/remote_service_instances")
        async with session.get(url, headers=MCSSDK.base_headers, params={
            "daemonId": Settings.daemon_id,
            "page": 1,
            "page_size": 100
        }) as response:
            return [InstanceDetail.from_response(instance) for instance in (await response.json(content_type=None)).get("data").get("data", [])]

    @staticmethod
    async def GetInstance(instance_uuid: str) -> InstanceDetail:
        session = await MCSSDK._getSession()
        url = MCSSDK._auth(f"{Settings.daemon_url}/api/instance")
        async with session.get(url, headers=MCSSDK.base_headers, params={
            "daemonId": Settings.daemon_id,
            "uuid": instance_uuid
        }) as response:
            return InstanceDetail.from_response(await response.json(content_type=None))
            # return await response.json(content_type=None)

    @staticmethod
    async def StartInstance(instance_uuid: str):
        session = await MCSSDK._getSession()
        url = MCSSDK._auth(f"{Settings.daemon_url}/api/protected_instance/open")
        async with session.get(url, headers=MCSSDK.base_headers, params={
            "daemonId": Settings.daemon_id,
            "uuid": instance_uuid
        }) as response:
            return await response.json(content_type=None)

    @staticmethod
    async def StopInstance(instance_uuid: str):
        session = await MCSSDK._getSession()
        url = MCSSDK._auth(f"{Settings.daemon_url}/api/protected_instance/stop")
        async with session.get(url, headers=MCSSDK.base_headers, params={
            "daemonId": Settings.daemon_id,
            "uuid": instance_uuid
        }) as response:
            return await response.json(content_type=None)

    @staticmethod
    async def SendCommandToInstance(instance_uuid: str, command: str) -> dict | Literal["BLACKLISTED_COMMAND"]:
        if command.split()[0] not in INSTANCE_WHITELIST_COMMANDS:
            wrn(f"Command '{command}' is not whitelisted. Aborting.")
            return "BLACKLISTED_COMMAND"

        session = await MCSSDK._getSession()
        url = MCSSDK._auth(f"{Settings.daemon_url}/api/protected_instance/command")
        async with session.get(url, headers=MCSSDK.base_headers, params={
            "daemonId": Settings.daemon_id,
            "uuid": instance_uuid,
            "command": command
        }) as response:
            return await response.json(content_type=None)

    @staticmethod
    async def GetConsoleLog(instance_uuid: str, limit: int | str = "1KB") -> dict:
        session = await MCSSDK._getSession()
        url = MCSSDK._auth(f"{Settings.daemon_url}/api/protected_instance/outputlog")
        async with session.get(url, headers=MCSSDK.base_headers, params={
            "daemonId": Settings.daemon_id,
            "uuid": instance_uuid,
            "size": limit
        }) as response:
            return await response.json(content_type=None)
