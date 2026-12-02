"""Built-in demo commands: /start, /help, /echo, /time, /remind, /reminders."""

from __future__ import annotations

from datetime import datetime, timedelta

from .core import Bot, Context, LoggingMiddleware, RateLimitMiddleware
from .ratelimit import RateLimiter


class Reminders:
    """In-memory reminder store (per user).

    Each item is ``(due, text, chat_id)``; ``chat_id`` is where the
    reminder must be delivered (see :func:`deliver_due_reminders`).
    """

    def __init__(self) -> None:
        self._items: dict = {}

    def add(self, user_id: str, minutes: int, text: str, now: datetime, chat_id: str = "") -> datetime:
        due = now + timedelta(minutes=minutes)
        self._items.setdefault(str(user_id), []).append((due, text, chat_id))
        return due

    def list_for(self, user_id: str) -> list:
        return list(self._items.get(str(user_id), []))

    def peek_due(self, now: datetime) -> list:
        """Return every reminder due at or before ``now`` without removing it.

        Each item is ``(user_id, due, text, chat_id)`` — the same shape as
        :meth:`pop_due` returns, but the store is left untouched so a
        caller can decide per item whether it was really delivered.
        """
        due_items = []
        for user_id, items in self._items.items():
            for due, text, chat_id in items:
                if due <= now:
                    due_items.append((user_id, due, text, chat_id))
        return due_items

    def discard(self, item) -> bool:
        """Remove one exact reminder ``(user_id, due, text, chat_id)``.

        Returns True when an entry was removed. Used by
        :func:`deliver_due_reminders` to drop a reminder only after its
        send succeeded — a failed send leaves the reminder queued.
        """
        user_id, due, text, chat_id = item
        items = self._items.get(str(user_id))
        if not items:
            return False
        try:
            items.remove((due, text, chat_id))
        except ValueError:
            return False
        if items:
            self._items[str(user_id)] = items
        else:
            del self._items[str(user_id)]
        return True

    def pop_due(self, now: datetime) -> list:
        """Remove and return every reminder due at or before ``now``.

        Each item is ``(user_id, due, text, chat_id)``.
        """
        due_items = []
        for user_id, items in list(self._items.items()):
            keep = []
            for due, text, chat_id in items:
                if due <= now:
                    due_items.append((user_id, due, text, chat_id))
                else:
                    keep.append((due, text, chat_id))
            if keep:
                self._items[user_id] = keep
            else:
                del self._items[user_id]
        return due_items


def deliver_due_reminders(store: Reminders, now: datetime, sender) -> int:
    """Deliver every reminder due at or before ``now`` via ``sender``.

    ``sender`` is the registered adapter: any object with a
    ``send(chat_id, text)`` method (e.g. a wrapper around a platform's
    client). Each due reminder is sent once as ``"⏰ Reminder: <text>"``.
    A reminder is removed from the store only after its send succeeds:
    if ``sender.send`` raises, that reminder stays queued for the next
    delivery pass instead of being lost, and delivery continues with the
    remaining reminders. Returns the number delivered.
    """
    delivered = 0
    for item in store.peek_due(now):
        _user_id, _due, text, chat_id = item
        try:
            sender.send(chat_id, f"⏰ Reminder: {text}")
        except Exception:
            continue
        store.discard(item)
        delivered += 1
    return delivered


def register_demo_commands(bot: Bot, clock=None, reminders: Reminders = None, sender=None) -> Reminders:
    """Register the demo command set on ``bot`` and return the reminder store.

    Pass ``sender`` (an object with a ``send(chat_id, text)`` method) to
    make /remind actually deliver: call ``bot.deliver_reminders(now)``
    (or ``deliver_due_reminders(store, now, sender)``) once the due time
    passes. Without a sender, reminders are stored and listed but never
    sent — vamp-bot ships no live bot client of its own.
    """
    now_fn = clock if clock is not None else datetime.now
    store = reminders if reminders is not None else Reminders()
    bot.reminders = store
    if sender is not None:
        bot.set_sender(sender)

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
        due = store.add(ctx.message.user_id, minutes, text, now_fn(), chat_id=ctx.message.chat_id)
        return f"Reminder set for {minutes} minute(s) from now ({due:%H:%M}): {text}"

    @bot.command("reminders", "List your reminders")
    def list_reminders(ctx: Context) -> str:
        items = store.list_for(ctx.message.user_id)
        if not items:
            return "You have no reminders."
        lines = [f"- {due:%Y-%m-%d %H:%M} — {text}" for due, text, _chat_id in items]
        return "Your reminders:\n" + "\n".join(lines)

    return store


def create_demo_bot(clock=None, rate_limit: RateLimiter = None, sender=None, reminders: Reminders = None) -> Bot:
    """Build a Bot with logging + rate-limit middleware and the demo commands.

    Pass ``sender`` (an object with a ``send(chat_id, text)`` method) to
    enable reminder delivery via ``bot.deliver_reminders(now)``.
    """
    bot = Bot()
    bot.use(LoggingMiddleware())
    bot.use(RateLimitMiddleware(rate_limit or RateLimiter(max_calls=10, window_seconds=60.0)))
    register_demo_commands(bot, clock=clock, reminders=reminders, sender=sender)
    return bot
