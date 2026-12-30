from dataclasses import dataclass
from typing import Any, Self

import loc


@dataclass
class InstanceConfig:
    nickname: str


@dataclass
class InstanceDetail:
    config: InstanceConfig
    info: dict[str, Any]  # InstanceInfo
    instanceUuid: str
    started: int  # число запусков.
    autoRestarted: int  # число автоматических перезапусков.
    _status: int  # исходный код статуса из API.
    space: int | None = None
    processInfo: dict[str, Any] | None = None

    @property
    def status(self) -> str:
        return loc.instance_statuses.get(self._status, loc.unknown_instance_status)

    @classmethod
    def from_response(cls, response: dict[str, Any]) -> Self:
        data = response.get("data", response)
        if not isinstance(data, dict):
            raise ValueError("Ожидались данные одного экземпляра MCS")
        fields = data.copy()  # не изменяем ответ API.
        fields["config"] = InstanceConfig(nickname=data["config"]["nickname"])
        fields["_status"] = fields.pop("status")
        return cls(**fields)
