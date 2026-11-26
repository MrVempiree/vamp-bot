import unittest

from vamp_bot.adapters import (
    discord_to_message,
    reply_to_discord,
    reply_to_telegram,
    telegram_to_message,
)
from vamp_bot.core import Reply


class TelegramAdapterTests(unittest.TestCase):
    def test_update_payload_maps_to_message(self):
        payload = {
            "update_id": 1,
            "message": {
                "message_id": 5,
                "from": {"id": 42, "username": "lavish"},
                "chat": {"id": 99},
                "text": "/echo hi",
            },
        }
        message = telegram_to_message(payload)
        self.assertEqual(message.user_id, "42")
        self.assertEqual(message.chat_id, "99")
        self.assertEqual(message.text, "/echo hi")
        self.assertEqual(message.username, "lavish")

    def test_bare_message_payload_maps_too(self):
        message = telegram_to_message({"from": {"id": 1}, "chat": {"id": 2}, "text": "yo"})
        self.assertEqual(message.text, "yo")
        self.assertEqual(message.chat_id, "2")

    def test_reply_maps_to_send_message_payload(self):
        payload = reply_to_telegram(Reply(text="pong", chat_id="99"))
        self.assertEqual(payload, {"method": "sendMessage", "chat_id": "99", "text": "pong"})


class DiscordAdapterTests(unittest.TestCase):
    def test_message_payload_maps_to_message(self):
        payload = {
            "id": "100",
            "channel_id": "555",
            "content": "/time",
            "author": {"id": "777", "username": "vempire"},
        }
        message = discord_to_message(payload)
        self.assertEqual(message.user_id, "777")
        self.assertEqual(message.chat_id, "555")
        self.assertEqual(message.text, "/time")
        self.assertEqual(message.username, "vempire")

    def test_reply_maps_to_content_payload(self):
        payload = reply_to_discord(Reply(text="pong", chat_id="555"))
        self.assertEqual(payload, {"content": "pong", "channel_id": "555"})

    def test_missing_fields_default_to_empty(self):
        message = discord_to_message({})
        self.assertEqual(message.user_id, "")
        self.assertEqual(message.text, "")


if __name__ == "__main__":
    unittest.main()
