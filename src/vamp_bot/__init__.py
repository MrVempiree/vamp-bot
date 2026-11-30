"""vamp-bot — a platform-agnostic chat-bot framework core by Lavish Gangwar."""

from .adapters import (
    ConsoleSender,
    discord_to_message,
    reply_to_discord,
    reply_to_telegram,
    telegram_to_message,
)
from .commands import Reminders, create_demo_bot, deliver_due_reminders, register_demo_commands
from .core import (
    AllowlistMiddleware,
    Bot,
    Context,
    LoggingMiddleware,
    Message,
    RateLimitMiddleware,
    Reply,
    Router,
    parse_command,
)
from .ratelimit import RateLimiter

__version__ = "0.1.0"

__all__ = [
    "AllowlistMiddleware",
    "Bot",
    "ConsoleSender",
    "Context",
    "LoggingMiddleware",
    "Message",
    "RateLimitMiddleware",
    "RateLimiter",
    "Reminders",
    "Reply",
    "Router",
    "create_demo_bot",
    "deliver_due_reminders",
    "discord_to_message",
    "parse_command",
    "register_demo_commands",
    "reply_to_discord",
    "reply_to_telegram",
    "telegram_to_message",
]
