# Codex добавил этот модуль для очистки консольных логов перед отправкой в Telegram.
import re


_ANSI = re.compile(r"(?:\x1b\[|\x9b)[0-?]*[ -/]*[@-~]")
# В некоторых фрагментах лога пропадает ESC, но остаются приглашение и коды цвета.
_PROMPT = re.compile(r"(?m)^[ \t]*(?:\[0?m[ \t]*)?>[ \t]*(?:\[K[ \t]*)?(?:\n|(?=\[\d|$))")
_COLOR = re.compile(r"(?m)^[ \t]*\[[\d;]*m(?=\[\d{2}:\d{2}:\d{2}\])|\[(?:0)?m[ \t]*$")


def clean_console_log(text: str) -> str:
    text = _ANSI.sub("", text).replace("\r\n", "\n").replace("\r", "\n")
    text = _COLOR.sub("", _PROMPT.sub("", text))
    return text.strip()
