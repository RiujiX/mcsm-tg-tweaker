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


# Codex — выбираем контекст последнего эха команды в общем логе MCSManager.
def command_excerpt(text: str, command: str) -> str:
    lines = []
    for line in clean_console_log(text).splitlines():
        line = re.sub(r"^\s*\[0?m(?=>)", "", line).rstrip()
        if line.strip() and line.strip() not in {">", "> =>", "=>"}:
            lines.append(line)

    echo = re.compile(r">[ \t]*" + re.escape(command.strip()))
    for i in reversed(range(len(lines))):
        if echo.fullmatch(lines[i].strip()):
            excerpt = lines[max(0, i - 3):i + 4]
            break
    else:
        excerpt = lines[-6:]

    # Оставляем место для заголовка Telegram. Длинные строки режем до HTML-экранирования.
    if not excerpt:
        return "Лог пуст"
    if len("\n".join(excerpt).encode("utf-16-le")) > 8000:
        limit = 3900 // len(excerpt)
        for i, line in enumerate(excerpt):
            raw = line.encode("utf-16-le")
            if len(raw) > limit * 2:
                excerpt[i] = raw[:(limit - 1) * 2].decode("utf-16-le", errors="ignore") + "…"
    return "\n".join(excerpt)
