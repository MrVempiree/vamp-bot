import contextlib
import io
import unittest
from datetime import datetime, timedelta

from vamp_bot.adapters import ConsoleSender
from vamp_bot.commands import Reminders, create_demo_bot, deliver_due_reminders
from vamp_bot.core import Message
from vamp_bot.simulator import main


def fixed_clock():
    return datetime(2026, 11, 26, 17, 30, 0)


class RecordingSender:
    """Fake adapter: records every send(chat_id, text) call."""

    def __init__(self):
        self.sent = []

    def send(self, chat_id, text):
        self.sent.append((chat_id, text))


class ReminderDeliveryTests(unittest.TestCase):
    def setUp(self):
        self.sender = RecordingSender()
        self.clock = {"now": fixed_clock()}
        self.bot = create_demo_bot(
            clock=lambda: self.clock["now"], sender=self.sender
        )

    def send(self, text, user="1", chat="chat-1"):
        reply = self.bot.handle(Message(user_id=user, text=text, chat_id=chat))
        return reply.text if reply is not None else None

    def advance(self, minutes):
        self.clock["now"] += timedelta(minutes=minutes)

    def test_reminder_delivered_via_sender_when_due(self):
        self.assertIn("Reminder set", self.send("/remind 5 drink water"))
        self.assertEqual(self.bot.deliver_reminders(self.clock["now"]), 0)
        self.assertEqual(self.sender.sent, [])
        self.advance(6)
        self.assertEqual(self.bot.deliver_reminders(self.clock["now"]), 1)
        self.assertEqual(
            self.sender.sent, [("chat-1", "⏰ Reminder: drink water")]
        )

    def test_reminder_not_delivered_before_due(self):
        self.send("/remind 5 drink water")
        self.advance(4)
        self.assertEqual(self.bot.deliver_reminders(self.clock["now"]), 0)
        self.assertEqual(self.sender.sent, [])

    def test_reminder_delivered_exactly_once(self):
        self.send("/remind 5 drink water")
        self.advance(6)
        self.assertEqual(self.bot.deliver_reminders(self.clock["now"]), 1)
        self.assertEqual(self.bot.deliver_reminders(self.clock["now"]), 0)
        self.assertEqual(len(self.sender.sent), 1)
        self.assertIn("no reminders", self.send("/reminders"))

    def test_reminders_routed_to_the_right_chat(self):
        self.send("/remind 5 alice task", user="1", chat="chat-alice")
        self.send("/remind 5 bob task", user="2", chat="chat-bob")
        self.advance(6)
        self.assertEqual(self.bot.deliver_reminders(self.clock["now"]), 2)
        self.assertEqual(
            [chat for chat, _ in self.sender.sent], ["chat-alice", "chat-bob"]
        )

    def test_no_sender_means_no_delivery_but_reminder_stays_queued(self):
        bot = create_demo_bot(clock=lambda: self.clock["now"])
        reply = bot.handle(
            Message(user_id="1", text="/remind 5 queued", chat_id="chat-1")
        )
        self.assertIn("Reminder set", reply.text)
        self.clock["now"] += timedelta(minutes=6)
        self.assertEqual(bot.deliver_reminders(self.clock["now"]), 0)
        listing = bot.handle(Message(user_id="1", text="/reminders"))
        self.assertIn("queued", listing.text)

    def test_deliver_due_reminders_function(self):
        store = Reminders()
        now = fixed_clock()
        store.add("1", 5, "stretch", now, chat_id="chat-1")
        store.add("2", 60, "later", now, chat_id="chat-2")
        self.assertEqual(
            deliver_due_reminders(store, now + timedelta(minutes=6), self.sender),
            1,
        )
        self.assertEqual(self.sender.sent, [("chat-1", "⏰ Reminder: stretch")])
        self.assertEqual(len(store.list_for("2")), 1)

    def test_demo_simulator_delivers_the_sample_reminder(self):
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = main(["simulate", "--demo"])
        self.assertEqual(code, 0)
        self.assertIn("⏰ Reminder: stretch and drink water", buffer.getvalue())

    def test_console_sender_prints_delivery(self):
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            ConsoleSender().send("chat-1", "⏰ Reminder: hi")
        self.assertIn("bot> ⏰ Reminder: hi", buffer.getvalue())


if __name__ == "__main__":
    unittest.main()
