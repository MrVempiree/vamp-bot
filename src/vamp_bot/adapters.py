"""Payload mappers between chat platforms and the neutral Message/Reply types.

These are pure dict conversions — no network calls. A real deployment wires
``*_to_message`` to its webhook/polling input and sends the dict returned by
``reply_to_*`` through the platform's own client.
"""

from __future__ import annotations

from .core import Message, Reply


def telegram_to_message(payload: dict) -> Message:
    """Convert a Telegram-style update/message dict into a Message."""
    msg = payload.get("message", payload) if isinstance(payload, dict) else {}
    sender = msg.get("from", {}) or {}
    chat = msg.get("chat", {}) or {}
    return Message(
        user_id=str(sender.get("id", "")),
        text=msg.get("text", "") or "",
        chat_id=str(chat.get("id", "")),
        username=sender.get("username", "") or "",
    )


def reply_to_telegram(reply: Reply) -> dict:
    """Convert a Reply into a Telegram-style sendMessage payload."""
    return {"method": "sendMessage", "chat_id": reply.chat_id, "text": reply.text}


def discord_to_message(payload: dict) -> Message:
    """Convert a Discord-style message dict into a Message."""
    author = payload.get("author", {}) or {}
    return Message(
        user_id=str(author.get("id", "")),
        text=payload.get("content", "") or "",
        chat_id=str(payload.get("channel_id", "")),
        username=author.get("username", "") or "",
    )


def reply_to_discord(reply: Reply) -> dict:
    """Convert a Reply into a Discord-style message payload."""
    return {"content": reply.text, "channel_id": reply.chat_id}


class ConsoleSender:
    """A sender that prints deliveries to stdout (simulator/demo use).

    Real deployments replace this with a thin wrapper around the
    platform's own client — ``send`` is where the platform call goes.
    ``chat_id`` is the destination a real adapter would send to.
    """

    def send(self, chat_id: str, text: str) -> None:
        print(f"bot> {text}")
