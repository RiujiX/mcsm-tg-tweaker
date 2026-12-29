# too lazy to do yaml
greeting_msg = "Привет, выбирай инстанс"
instance_data = """
<b>Instance: {instanceNickname}</b>
Instance UUID: <code>{instanceUuid}</code>

Статус: <b>{instanceStatus}</b>
"""

instance_statuses = {  # Codex
    -1: "🟣 Технические работы",  # Codex
    0: "🔴 Остановлен",  # Codex
    1: "🟠 Останавливается",  # Codex
    2: "🟡 Запускается",  # Codex
    3: "🟢 Запущен",  # Codex
}  # Codex
unknown_instance_status = "Неизвестный статус"  # Codex