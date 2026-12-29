from dataclasses import dataclass  # Codex
from typing import Any, Self  # Codex

import loc  # Codex


@dataclass
class InstanceConfig:
    nickname: str


@dataclass
class InstanceDetail:
    config: InstanceConfig
    info: dict[str, Any]  # Codex — InstanceInfo
    instanceUuid: str  # Codex
    started: int  # Codex — число запусков.
    autoRestarted: int  # Codex — число автоматических перезапусков.
    _status: int  # Codex — исходный код статуса из API.
    space: int | None = None
    processInfo: dict[str, Any] | None = None

    @property  # Codex
    def status(self) -> str:  # Codex
        return loc.instance_statuses.get(self._status, loc.unknown_instance_status)  # Codex

    @classmethod  # Codex
    def from_response(cls, response: dict[str, Any]) -> Self:  # Codex
        data = response.get("data", response)  # Codex
        if not isinstance(data, dict):  # Codex
            raise ValueError("Ожидались данные одного экземпляра MCS")  # Codex
        fields = data.copy()  # Codex — не изменяем ответ API.
        fields["config"] = InstanceConfig(nickname=data["config"]["nickname"])
        fields["_status"] = fields.pop("status")  # Codex
        return cls(**fields)  # Codex
