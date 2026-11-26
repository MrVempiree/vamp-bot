import unittest
from datetime import datetime

from vamp_bot.commands import create_demo_bot
from vamp_bot.core import Message


def fixed_clock():
    return datetime(2026, 11, 26, 17, 30, 0)


class DemoCommandTests(unittest.TestCase):
    def setUp(self):
        self.bot = create_demo_bot(clock=fixed_clock)

    def send(self, text, user="1"):
        reply = self.bot.handle(Message(user_id=user, text=text))
        return reply.text if reply is not None else None

    def test_start(self):
        self.assertIn("Welcome", self.send("/start"))

    def test_help_lists_commands(self):
        text = self.send("/help")
        for name in ("/start", "/help", "/echo", "/time", "/remind"):
            self.assertIn(name, text)

    def test_echo_repeats_arguments(self):
        self.assertEqual(self.send("/echo hello wide world"), "hello wide world")

    def test_echo_without_arguments_shows_usage(self):
        self.assertIn("Usage", self.send("/echo"))

    def test_time_uses_clock(self):
        self.assertEqual(self.send("/time"), "2026-11-26 17:30:00")

    def test_remind_then_list(self):
        self.assertIn("Reminder set", self.send("/remind 5 drink water"))
        listing = self.send("/reminders")
        self.assertIn("drink water", listing)
        self.assertIn("17:35", listing)

    def test_reminders_are_per_user(self):
        self.send("/remind 5 secret plan", user="1")
        self.assertIn("no reminders", self.send("/reminders", user="2"))

    def test_remind_rejects_bad_minutes(self):
        self.assertIn("Usage", self.send("/remind soon drink water"))
        self.assertIn("Usage", self.send("/remind 0 drink water"))
        self.assertIn("Usage", self.send("/remind 5"))


if __name__ == "__main__":
    unittest.main()
