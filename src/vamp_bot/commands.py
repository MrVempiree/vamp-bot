"""Built-in demo commands: /start, /help, /echo, /time, /remind, /reminders."""

from __future__ import annotations

from datetime import datetime, timedelta

from .core import Bot, Context, LoggingMiddleware, RateLimitMiddleware
from .ratelimit import RateLimiter


class Reminders:
    """In-memory reminder store (per user)."""

    def __init__(self) -> None:
        self._items: dict = {}

    def add(self, user_id: str, minutes: int, text: str, now: datetime) -> datetime:
        due = now + timedelta(minutes=minutes)
        self._items.setdefault(str(user_id), []).append((due, text))
        return due

    def list_for(self, user_id: str) -> list:
        return list(self._items.get(str(user_id), []))


def register_demo_commands(bot: Bot, clock=None, reminders: Reminders = None) -> Reminders:
    """Register the demo command set on ``bot`` and return the reminder store."""
    now_fn = clock if clock is not None else datetime.now
    store = reminders if reminders is not None else Reminders()

    @bot.command("start", "Say hello")
    def start(ctx: Context) -> str:
        return "Welcome! I am vamp-bot. Send /help to see what I can do."

    @bot.command("help", "List available commands")
    def help_command(ctx: Context) -> str:
        lines = bot.router.help_lines()
        return "Available commands:\n" + "\n".join(lines)

    @bot.command("echo", "Repeat your text back: /echo <text>")
    def echo(ctx: Context) -> str:
        if not ctx.args:
            return "Usage: /echo <text>"
        return " ".join(ctx.args)

    @bot.command("time", "Show the current time")
    def time_command(ctx: Context) -> str:
        return now_fn().strftime("%Y-%m-%d %H:%M:%S")

    @bot.command("remind", "Set a reminder: /remind <minutes> <text>")
    def remind(ctx: Context) -> str:
        if len(ctx.args) < 2:
            return "Usage: /remind <minutes> <text>"
        try:
            minutes = int(ctx.args[0])
        except ValueError:
            return "Usage: /remind <minutes> <text> (minutes must be a whole number)"
        if minutes <= 0:
            return "Usage: /remind <minutes> <text> (minutes must be positive)"
        text = " ".join(ctx.args[1:])
        due = store.add(ctx.message.user_id, minutes, text, now_fn())
        return f"Reminder set for {minutes} minute(s) from now ({due:%H:%M}): {text}"

    @bot.command("reminders", "List your reminders")
    def list_reminders(ctx: Context) -> str:
        items = store.list_for(ctx.message.user_id)
        if not items:
            return "You have no reminders."
        lines = [f"- {due:%Y-%m-%d %H:%M} — {text}" for due, text in items]
        return "Your reminders:\n" + "\n".join(lines)

    return store


def create_demo_bot(clock=None, rate_limit: RateLimiter = None) -> Bot:
    """Build a Bot with logging + rate-limit middleware and the demo commands."""
    bot = Bot()
    bot.use(LoggingMiddleware())
    bot.use(RateLimitMiddleware(rate_limit or RateLimiter(max_calls=10, window_seconds=60.0)))
    register_demo_commands(bot, clock=clock)
    return bot
