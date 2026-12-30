<div align="center">

# MCSM Tweaker

**A Telegram bot for managing MCSManager instances**

![Python](https://img.shields.io/badge/Python-3.14-3776AB?logo=python&logoColor=white)
![aiogram](https://img.shields.io/badge/aiogram-3-26A5E4?logo=telegram&logoColor=white)
![uv](https://img.shields.io/badge/uv-DE5FE9?logo=uv&logoColor=white)

[Architecture](#architecture) · [Quick start](#quick-start) · [Usage](#usage) · [Troubleshooting](#troubleshooting) · [Tests](#tests)

</div>

MCSM Tweaker lets server administrators start and stop instances, monitor process status, and send console commands from a Telegram chat. It uses the [MCSManager HTTP API](https://docs.mcsmanager.com/apis/api_instance.html), so each instance can use its existing panel configuration without a separate RCON connection.

One bot manages multiple instances on a single MCSManager daemon. The default command list targets Minecraft servers.

## Architecture

The bot uses aiogram to receive Telegram updates through long polling. Each incoming message or button press passes through two checks before it reaches a handler.

| Component | Responsibility |
| --- | --- |
| [Middleware](src/middlewares/) | Checks the sender's Telegram ID, then tests TCP connectivity to the panel. |
| [Routers](src/routers/base.py) | Handle navigation and use aiogram's finite state machine to associate console input with the selected instance. |
| [MCSManager client](src/sdk/mcssdk.py) | Sends asynchronous HTTP requests with aiohttp and maps instance data to [Python dataclasses](src/sdk/mcsdataclass.py). |
| [Status monitor](src/routers/instance_status.py) | Tracks each active status message in a separate asyncio task and updates its text and buttons in place. |

During a shutdown, the monitor polls every two seconds for the first minute and every five seconds thereafter. It retries failed status checks without repeating the stop command. Monitoring ends when the instance leaves its transitional state, the user navigates back, or the 15-minute timeout expires.

## Quick start

You will need [uv](https://docs.astral.sh/uv/), a Telegram bot token from [@BotFather](https://t.me/BotFather), and an MCSManager account with API access to the target instances.

### 1. Install dependencies

Run these commands from the repository root. The project selects Python 3.14 through [`.python-version`](.python-version).

```bash
uv sync --locked
uv run config.py
```

The second command copies [`.env.example`](.env.example) and [`config.example.yaml`](config.example.yaml) to `.env` and `config.yaml`. Starting the bot also creates missing files. Both local files are ignored by Git. Existing files are never overwritten, so template updates must be applied manually.

### 2. Configure the panel connection

Edit `.env` next to [main.py](main.py). Environment variables set by your shell or service manager take precedence.

```dotenv
BOT_TOKEN=your_telegram_bot_token
MCS_DAEMON_HOST=127.0.0.1:23333
MCS_DAEMON_API_KEY=your_mcsm_api_key
MCS_DAEMON_ID=your_daemon_id
```

| Variable | Value |
| --- | --- |
| `BOT_TOKEN` | Telegram bot token issued by BotFather |
| `MCS_DAEMON_HOST` | **Web panel** host and port, without a URL scheme. The example assumes the bot and panel share a host. |
| `MCS_DAEMON_API_KEY` | API key for the MCSManager account |
| `MCS_DAEMON_ID` | ID of the daemon hosting the instances |

> [!WARNING]
> The client sends the API key in the URL over plain HTTP. Use a loopback connection or an encrypted tunnel. Keep `.env` and full request URLs out of version control and shared logs.

### 3. Configure access

Edit `config.yaml` and keep all three keys. Use integers for Telegram IDs and quoted strings for UUIDs. The example below restricts console access to two commands.

```yaml
COOL_GUYS: [123456789]
INSTANCE_STRINGS: ["0123456789abcdef0123456789abcdef"]
INSTANCE_WHITELIST_COMMANDS: [time, weather]
```

- `COOL_GUYS` contains numeric Telegram user IDs. An empty list denies access to everyone.
- `INSTANCE_STRINGS` contains instance UUIDs from MCSManager. An empty list leaves the instance menu empty.
- `INSTANCE_WHITELIST_COMMANDS` contains permitted console command names. Review the defaults, including `op`, `deop`, and `stop`, before deployment.

> [!IMPORTANT]
> Every authorized user can manage every listed instance. The command filter checks only the first word of each submission. Grant access only to trusted administrators and use private chats to keep console output confidential.

### 4. Start the bot

```bash
uv run main.py
```

Send `/start` in a private chat with the bot. Restart the process after changing `.env` or `config.yaml`.

### Upgrading from a Python configuration

If you customized `config.py` on the server, save a private copy outside the repository **before the first pull**. Stash any uncommitted changes to that file with `git stash push -- config.py`. After updating, run the setup commands above and transfer the three lists from the backup to `config.yaml`. Keep your existing `.env`. Leave `config.py` unchanged on subsequent deployments.

## Usage

The Telegram interface currently uses Russian labels.

| Control | Action |
| --- | --- |
| `/start` | List available instances. |
| 🟢 Запустить / 🔴 Остановить | Start or stop the selected instance. |
| 🔄 Запуск… / Остановка… | Refresh the current status manually. |
| 👾 Выполнить команду | Enter a console command in the next message. |
| Назад | Return to the instance list and stop monitoring the current message. |

For example, select a Minecraft instance, choose **Выполнить команду**, and send `time set day` without a leading slash. The bot displays a recent excerpt from the instance log.

```log
[22:35:29] [Server thread/INFO] [minecraft/MinecraftServer]: Set the time to 1000
```

About 150 ms after sending a command, the bot reads the last 10 KB of the shared log. It shows the most recent matching `> command` line with up to three lines on either side. If the command is missing, it shows the last six lines. The excerpt may contain unrelated events or omit a delayed response. Check the server state before repeating a command.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Access denied | Confirm that `COOL_GUYS` contains the sender's numeric Telegram ID as an integer. |
| The bot reports that the panel is unavailable | Check that the bot host can reach the panel's TCP port within 1.5 seconds. |
| The instance list is empty | Verify the daemon ID, instance UUIDs, and API permissions. The bot requests only the first page of up to 100 instances. |
| The instance is running but players cannot connect yet | MCSManager reports process status. The game may still be loading the world or initializing mods. |

## Tests

```bash
uv run python -m unittest discover -s tests -v
```

The [test suite](tests/test_instance_status.py) simulates Telegram and MCSManager responses to cover long transitions, duplicate button presses, cancellation, timeouts, and recovery from network errors. It runs without live credentials or a game server.
