# Codex — имитация MCSManager и Telegram без реального управления сервером.
import asyncio
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, patch

from src.routers import instance_status as status
from src.sdk import InstanceDetail, InstanceConfig


def instance(code):
    return InstanceDetail(InstanceConfig("A & B"), {}, "uuid", 0, 0, code)


class StatusTests(IsolatedAsyncioTestCase):
    def setUp(self):
        self.message = SimpleNamespace(chat=SimpleNamespace(id=1), message_id=2,
                                       edit_text=AsyncMock())
        self.sdk = self.enterContext(patch.object(status, "MCSSDK", autospec=True))
        self.sdk.StartInstance.return_value = {"status": 200}
        self.sdk.StopInstance.return_value = {"status": 200}
        self.addAsyncCleanup(status.shutdown_watches)

    async def test_long_start(self):
        self.sdk.GetInstance.side_effect = [instance(0), instance(0)] + [instance(2)] * 145 + [instance(3)]
        now = 0

        async def advance(seconds):
            nonlocal now
            now += seconds

        with patch.object(status, "asyncio") as timer:
            timer.get_running_loop.return_value.time.side_effect = lambda: now
            timer.sleep.side_effect = advance
            timer.timeout = asyncio.timeout
            await status._track(self.message, "uuid", "start")
        self.assertGreaterEqual(now, 600)
        self.sdk.StartInstance.assert_awaited_once_with("uuid")
        edits = self.message.edit_text.await_args_list
        self.assertIn("Запускается", edits[0].args[0])
        self.assertIn("A &amp; B", edits[0].args[0])
        self.assertLess(len(edits), 25)
        self.assertEqual(edits[-1].kwargs["reply_markup"].inline_keyboard[0][0].callback_data,
                         "exec:uuid:stop")

    async def test_stop_with_network_error(self):
        self.sdk.GetInstance.side_effect = [instance(3), TimeoutError(), instance(1), instance(0)]
        with patch.object(asyncio, "sleep", new_callable=AsyncMock):
            await status._monitor(self.message, "uuid", "stop")
        self.sdk.StopInstance.assert_awaited_once()
        self.assertEqual(self.message.edit_text.await_count, 2)
        self.assertIn("Остановлен", self.message.edit_text.await_args.args[0])

    async def test_cancel_and_double_click(self):
        self.sdk.GetInstance.return_value = instance(0)
        status.watch(self.message, "uuid", "start")
        status.watch(self.message, "uuid", "start")
        await asyncio.sleep(0)
        await status.cancel_watch(self.message)
        self.sdk.StartInstance.assert_awaited_once()
        self.assertFalse(status._tasks)

    async def test_timeout_offers_refresh(self):
        self.sdk.GetInstance.return_value = instance(2)
        with patch.object(status, "_TIMEOUT", 0):
            await status._monitor(self.message, "uuid", None)
        button = self.message.edit_text.await_args.kwargs["reply_markup"].inline_keyboard[0][0]
        self.assertEqual(button.callback_data, "instance:uuid")

    async def test_failed_start(self):
        self.sdk.GetInstance.side_effect = [instance(0), instance(2), instance(0)]
        with patch.object(asyncio, "sleep", new_callable=AsyncMock):
            await status._monitor(self.message, "uuid", "start")
        self.assertIn("Остановлен", self.message.edit_text.await_args.args[0])
        self.sdk.StartInstance.assert_awaited_once()

    async def test_open_during_shutdown(self):
        self.sdk.GetInstance.side_effect = [instance(1), instance(0)]
        with patch.object(asyncio, "sleep", new_callable=AsyncMock):
            await status._monitor(self.message, "uuid", None)
        self.sdk.StopInstance.assert_not_awaited()
        self.assertIn("Остановлен", self.message.edit_text.await_args.args[0])

    async def test_stop_polls_only_instance(self):
        self.sdk.GetInstance.side_effect = [instance(3)] + [instance(1)] * 4 + [instance(0)]
        with patch.object(status, "asyncio") as timer:
            timer.get_running_loop.return_value.time.side_effect = [0, 0, 2, 4, 6, 8]
            timer.sleep = AsyncMock()
            timer.timeout = asyncio.timeout
            await status._track(self.message, "uuid", "stop")
        self.sdk.StopInstance.assert_awaited_once()
        self.sdk.GetInstanceList.assert_not_awaited()
        edits = self.message.edit_text.await_args_list
        self.assertEqual(edits[0].kwargs["reply_markup"].inline_keyboard[0][0].callback_data,
                         "instance:uuid")
        self.assertEqual(edits[-1].kwargs["reply_markup"].inline_keyboard[0][0].callback_data,
                         "exec:uuid:start")

    async def test_immediate_running(self):
        self.sdk.GetInstance.side_effect = [instance(0), instance(3)]
        await status._track(self.message, "uuid", "start")
        self.message.edit_text.assert_awaited_once()
        self.assertIn("Запущен", self.message.edit_text.await_args.args[0])

    async def test_retry_edit_after_timeout(self):
        self.sdk.GetInstance.side_effect = [instance(3), instance(1), instance(0)]
        self.message.edit_text.side_effect = [None, TimeoutError(), None]
        with patch.object(asyncio, "sleep", new_callable=AsyncMock):
            await status._track(self.message, "uuid", "stop")
        self.sdk.StopInstance.assert_awaited_once()
        self.assertIn("Остановлен", self.message.edit_text.await_args.args[0])
