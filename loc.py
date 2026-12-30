# too lazy to do yaml
greeting_msg = "Привет, выбирай инстанс"
instance_data = """
<b>Instance: {instanceNickname}</b>
Instance UUID: <code>{instanceUuid}</code>

Статус: <b>{instanceStatus}</b>
"""

instance_statuses = {
    -1: "🟣 Технические работы",
    0: "🔴 Остановлен",
    1: "🟠 Останавливается",
    2: "🟡 Запускается",
    3: "🟢 Запущен",
}
unknown_instance_status = "Неизвестный статус"