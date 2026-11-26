import contextlib
import io
import unittest

from vamp_bot.commands import create_demo_bot
from vamp_bot.simulator import SAMPLE_MESSAGES, main, run_simulation


class SimulatorTests(unittest.TestCase):
    def test_run_simulation_prints_replies(self):
        lines = run_simulation(create_demo_bot(), [("alice", "/echo hi")])
        self.assertEqual(lines[0], "alice> /echo hi")
        self.assertEqual(lines[1], "bot> hi")

    def test_non_command_gets_no_reply_marker(self):
        lines = run_simulation(create_demo_bot(), [("alice", "hello")])
        self.assertEqual(lines[1], "bot> (no reply)")

    def test_demo_main_returns_zero(self):
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = main(["simulate", "--demo"])
        self.assertEqual(code, 0)
        self.assertIn("bot>", buffer.getvalue())

    def test_sample_messages_cover_demo_commands(self):
        texts = " ".join(text for _, text in SAMPLE_MESSAGES)
        for command in ("/start", "/help", "/echo", "/time", "/remind"):
            self.assertIn(command, texts)


if __name__ == "__main__":
    unittest.main()
