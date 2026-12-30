import os
from pathlib import Path

import yaml
from dotenv import load_dotenv

# Локальные настройки всегда лежат рядом с config.py.
ROOT = Path(__file__).resolve().parent
ENV_KEYS = ("BOT_TOKEN", "MCS_DAEMON_HOST", "MCS_DAEMON_API_KEY", "MCS_DAEMON_ID")


def init_config(root: Path = ROOT) -> None:
    """Create missing local files without replacing existing settings."""
    for name, template in ((".env", ".env.example"), ("config.yaml", "config.example.yaml")):
        target = root / name
        if target.exists():
            continue
        content = (root / template).read_bytes()
        try:
            with target.open("xb") as file:
                file.write(content)
        except FileExistsError:
            continue
        if name == ".env":
            target.chmod(0o600)
        print(f"Created {name} from {template}")


def read_config(path: Path) -> tuple[list[int], list[str], list[str]]:
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ValueError(f"{path.name}: invalid YAML") from exc

    fields = {"COOL_GUYS": int, "INSTANCE_STRINGS": str, "INSTANCE_WHITELIST_COMMANDS": str}
    if not isinstance(data, dict) or data.keys() != fields.keys():
        raise ValueError(f"{path.name}: expected exactly {', '.join(fields)}")
    for key, kind in fields.items():
        values = data[key]
        if not isinstance(values, list) or any(type(v) is not kind for v in values):
            raise ValueError(f"{path.name}: {key} must be a list of {kind.__name__} values")
        if kind is str and any(not v or any(c.isspace() for c in v) for v in values):
            raise ValueError(f"{path.name}: empty entries and whitespace in {key} are not allowed")
    if any(user_id <= 0 for user_id in data["COOL_GUYS"]):
        raise ValueError(f"{path.name}: COOL_GUYS must contain positive Telegram user IDs")
    return data["COOL_GUYS"], data["INSTANCE_STRINGS"], data["INSTANCE_WHITELIST_COMMANDS"]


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


# Роутеры и SDK импортируют эти списки до старта polling.
COOL_GUYS: list[int] = []
INSTANCE_STRINGS: list[str] = []
INSTANCE_WHITELIST_COMMANDS: list[str] = []


def load_config(root: Path = ROOT) -> None:
    init_config(root)
    load_dotenv(root / ".env")
    users, instances, commands = read_config(root / "config.yaml")
    # Сохраняем ссылки, которые уже получили middleware, клавиатуры и SDK.
    COOL_GUYS[:] = users
    INSTANCE_STRINGS[:] = instances
    INSTANCE_WHITELIST_COMMANDS[:] = commands


if __name__ == "__main__":
    init_config()
