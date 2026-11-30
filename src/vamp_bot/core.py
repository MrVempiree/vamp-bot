"""Core types, command router, and middleware chain for vamp-bot.

Everything here is platform-neutral: a chat platform only has to turn its
own payloads into :class:`Message` objects and turn :class:`Reply` objects
back into platform calls. No network access happens in this package.
"""

from __future__ import annotations

import shlex
from dataclasses import dataclass, field
from typing import Callable, Optional

from .ratelimit import RateLimiter


@dataclass
class Message:
    """A platform-neutral incoming chat message."""

    user_id: str
    text: str
    chat_id: str = ""
    username: str = ""


@dataclass
class Reply:
    """A platform-neutral outgoing reply."""

    text: str
    chat_id: str = ""


@dataclass
class Context:
    """Everything a command handler needs about one incoming message."""

    message: Message
    command: str = ""
    args: list = field(default_factory=list)
    raw_args: str = ""
    bot: object = None
    data: dict = field(default_factory=dict)


Handler = Callable[[Context], Optional[object]]
NextCall = Callable[[], Optional[Reply]]
Middleware = Callable[[Context, NextCall], Optional[Reply]]


def parse_command(text: str, prefix: str = "/"):
    """Split ``/name arg1 "arg two"`` into (name, args, raw_args).

    Returns ``None`` when the text is not a command for ``prefix``.
    """
    if not text or not text.startswith(prefix):
        return None
    body = text[len(prefix):].strip()
    if not body:
        return None
    parts = body.split(None, 1)
    name = parts[0].lower()
    raw_args = parts[1] if len(parts) > 1 else ""
    try:
        args = shlex.split(raw_args)
    except ValueError:
        args = raw_args.split()
    return name, args, raw_args


def _normalize(result, message: Message) -> Optional[Reply]:
    if result is None:
        return None
    if isinstance(result, Reply):
        if not result.chat_id:
            result.chat_id = message.chat_id
        return result
    return Reply(text=str(result), chat_id=message.chat_id)


class Router:
    """Maps command names to handlers."""

    def __init__(self, prefix: str = "/") -> None:
        self.prefix = prefix
        self._handlers: dict = {}
        self._help: dict = {}

    def register(self, name: str, handler: Handler, help_text: str = "") -> Handler:
        key = name.lower().lstrip(self.prefix)
        self._handlers[key] = handler
        self._help[key] = help_text
        return handler

    def command(self, name: str, help_text: str = ""):
        """Decorator form of :meth:`register`."""

        def decorator(func: Handler) -> Handler:
            self.register(name, func, help_text)
            return func

        return decorator

    def names(self) -> list:
        return sorted(self._handlers)

    def help_lines(self) -> list:
        lines = []
        for name in self.names():
            text = self._help.get(name, "")
            lines.append(f"{self.prefix}{name} — {text}" if text else f"{self.prefix}{name}")
        return lines

    def dispatch_ctx(self, ctx: Context) -> Optional[Reply]:
        handler = self._handlers.get(ctx.command)
        if handler is None:
            return Reply(
                text=f"Unknown command: {self.prefix}{ctx.command}. Try {self.prefix}help.",
                chat_id=ctx.message.chat_id,
            )
        return _normalize(handler(ctx), ctx.message)

    def dispatch(self, message: Message) -> Optional[Reply]:
        parsed = parse_command(message.text, self.prefix)
        if parsed is None:
            return None
        name, args, raw_args = parsed
        ctx = Context(message=message, command=name, args=args, raw_args=raw_args)
        return self.dispatch_ctx(ctx)


class LoggingMiddleware:
    """Records every handled message (in memory; plug in your own sink)."""

    def __init__(self, sink: Optional[list] = None) -> None:
        self.records = sink if sink is not None else []

    def __call__(self, ctx: Context, nxt: NextCall) -> Optional[Reply]:
        self.records.append((ctx.message.user_id, ctx.message.text))
        return nxt()


class AllowlistMiddleware:
    """Only lets listed user ids through. An empty allowlist allows everyone."""

    def __init__(self, allowed_user_ids) -> None:
        self.allowed = {str(u) for u in allowed_user_ids}

    def __call__(self, ctx: Context, nxt: NextCall) -> Optional[Reply]:
        if self.allowed and str(ctx.message.user_id) not in self.allowed:
            return Reply(
                text="Sorry, you are not on the allowlist for this bot.",
                chat_id=ctx.message.chat_id,
            )
        return nxt()


class RateLimitMiddleware:
    """Per-user rate limiting backed by :class:`RateLimiter`."""

    def __init__(self, limiter: RateLimiter) -> None:
        self.limiter = limiter

    def __call__(self, ctx: Context, nxt: NextCall) -> Optional[Reply]:
        if not self.limiter.allow(str(ctx.message.user_id)):
            return Reply(
                text="Slow down — rate limit reached. Try again in a moment.",
                chat_id=ctx.message.chat_id,
            )
        return nxt()


class Bot:
    """A router plus an ordered middleware chain."""

    def __init__(self, prefix: str = "/") -> None:
        self.router = Router(prefix=prefix)
        self.middlewares: list = []
        self.sender = None
        self.reminders = None

    def set_sender(self, sender) -> "Bot":
        """Register the adapter that delivers outbound messages.

        ``sender`` is any object with a ``send(chat_id, text)`` method —
        typically a thin wrapper around a platform's own client. Reminders
        (see :mod:`vamp_bot.commands`) are delivered through it; without a
        registered sender they stay queued. Returns self for chaining.
        """
        self.sender = sender
        return self

    def deliver_reminders(self, now) -> int:
        """Deliver due reminders through the registered sender.

        Returns the number delivered: 0 when no sender is registered or
        no reminder store is attached (see ``register_demo_commands``).
        """
        if self.sender is None or self.reminders is None:
            return 0
        from .commands import deliver_due_reminders

        return deliver_due_reminders(self.reminders, now, self.sender)

    def use(self, middleware: Middleware) -> "Bot":
        self.middlewares.append(middleware)
        return self

    def command(self, name: str, help_text: str = ""):
        return self.router.command(name, help_text)

    def handle(self, message: Message) -> Optional[Reply]:
        parsed = parse_command(message.text, self.router.prefix)
        if parsed is None:
            return None
        name, args, raw_args = parsed
        ctx = Context(
            message=message, command=name, args=args, raw_args=raw_args, bot=self
        )

        def endpoint() -> Optional[Reply]:
            return self.router.dispatch_ctx(ctx)

        call = endpoint
        for middleware in reversed(self.middlewares):
            previous = call

            def call(mw=middleware, nxt=previous):  # noqa: B023 - bound via defaults
                return mw(ctx, nxt)

        return call()
