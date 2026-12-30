# Проверяем первый запуск и обновления без доступа к настоящему .env.
import os
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import config
from src.routers import master_router
from src.sdk import MCSSDK


class ConfigTests(TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        for name in (".env.example", "config.example.yaml"):
            copyfile(config.ROOT / name, self.root / name)
        self.env = self.root / ".env"
        self.yaml = self.root / "config.yaml"

    def test_create_only_missing_files(self):
        config.init_config(self.root)
        self.assertEqual(self.env.read_bytes(), (self.root / ".env.example").read_bytes())
        users, instances, commands = config.read_config(self.yaml)
        self.assertEqual((users, instances), ([], []))
        self.assertIn("time", commands)
        self.env.write_text("BOT_TOKEN=existing")
        self.yaml.write_text("custom")
        config.init_config(self.root)
        self.assertEqual(self.env.read_text(), "BOT_TOKEN=existing")
        self.assertEqual(self.yaml.read_text(), "custom")

    def test_load_after_router_import(self):
        self.enterContext(patch.dict(os.environ, {"BOT_TOKEN": "override"}, clear=True))
        for items in (config.COOL_GUYS, config.INSTANCE_STRINGS, config.INSTANCE_WHITELIST_COMMANDS):
            self.addCleanup(items.__setitem__, slice(None), items.copy())
        self.env.write_text("BOT_TOKEN=local")
        self.yaml.write_text('COOL_GUYS: [123]\nINSTANCE_STRINGS: ["001"]\nINSTANCE_WHITELIST_COMMANDS: [time]')
        config.load_config(self.root)
        self.assertEqual(config.Settings.bot_token, "override")
        self.assertEqual(master_router.message.outer_middleware[0].wc, [123])
        self.assertEqual(master_router.callback_query.outer_middleware[0].wc, [123])
        self.assertEqual(MCSSDK.instance_strings, ["001"])
        self.assertEqual(config.INSTANCE_WHITELIST_COMMANDS, ["time"])

    def test_invalid_lists(self):
        for value in ("true", "[true]", '["123"]', "[0]", "["):
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.yaml.write_text(f"COOL_GUYS: {value}\nINSTANCE_STRINGS: []\nINSTANCE_WHITELIST_COMMANDS: []")
                config.read_config(self.yaml)
