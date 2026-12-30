# Codex — проверка выборки консольного вывода без подключения к MCSManager.
from unittest import TestCase

from src.console_log import command_excerpt


class ConsoleLogTests(TestCase):
    def test_latest_exact_echo(self):
        log = "old\n> say hi\na\nb\nc\nd\n> say hi\ne\nf\ng\n> say hi!\nh"
        self.assertEqual(command_excerpt(log, "say hi"), "b\nc\nd\n> say hi\ne\nf\ng")

    def test_terminal_noise_and_literal_characters(self):
        log = "before\r\n\x1b[m> say [a]+\r\n\n > =>\n\x1b[32m<ok>\x1b[m\nb\nc\nd"
        self.assertEqual(command_excerpt(log, "say [a]+"), "before\n> say [a]+\n<ok>\nb\nc")

    def test_missing_command(self):
        log = "> time set daylight\n1\n2\n3\n4\n5\n6\n7"
        self.assertEqual(command_excerpt(log, "time set day"), "2\n3\n4\n5\n6\n7")

    def test_edges(self):
        self.assertEqual(command_excerpt(" [m> stop\nok", "stop"), "> stop\nok")
        self.assertEqual(command_excerpt("1\n2\n3\n4\n> stop", "stop"), "2\n3\n4\n> stop")
        self.assertEqual(command_excerpt("\n> =>\n>", "stop"), "Лог пуст")

    def test_long_lines(self):
        excerpt = command_excerpt("😀" * 2000 + "\n> stop\n" + "x" * 2000, "stop")
        self.assertLessEqual(len(excerpt.encode("utf-16-le")), 8000)
        self.assertIn("\n> stop\n", excerpt)
