```
██╗   ██╗ █████╗ ███╗   ███╗██████╗      ██████╗  ██████╗ ████████╗
██║   ██║██╔══██╗████╗ ████║██╔══██╗    ██╔══██╗██╔═══██╗╚══██╔══╝
██║   ██║███████║██╔████╔██║██████╔╝    ██████╔╝██║   ██║   ██║
╚██╗ ██╔╝██╔══██║██║╚██╔╝██║██╔═══╝     ██╔══██╗██║   ██║   ██║
 ╚████╔╝ ██║  ██║██║ ╚═╝ ██║██║         ██████╔╝╚██████╔╝   ██║
  ╚═══╝  ╚═╝  ╚═╝╚═╝     ╚═╝╚═╝         ╚═════╝  ╚═════╝    ╚═╝
```

# vamp-bot

A platform-agnostic chat-bot framework core in pure Python (3.11+, standard
library only). Write your commands once, then run them on any chat platform by
plugging in a small payload adapter. Everything is testable offline — no bot
token and no network needed.

**Features**

- Command router with prefix commands and quoted-argument parsing
- Middleware chain: logging, per-user rate limiting, allowlist
- Platform-neutral `Message` / `Reply` types
- Built-in demo commands: `/start`, `/help`, `/echo`, `/time`, `/remind`, `/reminders`
- Offline simulator CLI for trying the bot in your terminal
- Telegram-style and Discord-style payload adapters (pure dict mapping)

## Architecture

```
 platform payload (dict)
        │
        ▼
 ┌─────────────┐   Message    ┌──────────────────────────────┐
 │   adapter   │ ───────────▶ │  Bot.handle()                │
 │  (mapping)  │              │   ├─ middleware chain        │
 └─────────────┘              │   │    logging → rate limit  │
        ▲                     │   │    → allowlist → …       │
        │ Reply               │   └─ Router.dispatch()       │
 ┌─────────────┐              │        └─ command handler    │
 │   adapter   │ ◀─────────── │                              │
 └─────────────┘              └──────────────────────────────┘
```

- `src/vamp_bot/core.py` — `Message`, `Reply`, `Context`, `Router`, `Bot`,
  and the built-in middleware.
- `src/vamp_bot/ratelimit.py` — sliding-window rate limiter with an
  injectable clock (easy to test).
- `src/vamp_bot/commands.py` — the demo command set and an in-memory
  reminder store.
- `src/vamp_bot/adapters.py` — Telegram-style and Discord-style payload
  mappers. They only convert dicts; they never touch the network.
- `src/vamp_bot/simulator.py` — the offline `vamp-bot simulate` CLI.

## Quickstart

No installation needed — run the simulator straight from the repo:

```bash
PYTHONPATH=src python3 -m vamp_bot.simulator simulate --demo
```

Or install it and use the console script:

```bash
pip install .
vamp-bot simulate --demo
```

You can also pipe your own messages in (`user: text` per line):

```bash
printf 'alice: /echo hello\nbob: /remind 5 stretch\n' | vamp-bot simulate
```

Sample output:

```
alice> /start
bot> Welcome! I am vamp-bot. Send /help to see what I can do.
bob> /echo hello from the simulator
bot> hello from the simulator
```

## Writing a command

```python
from vamp_bot import Bot, LoggingMiddleware, Message, RateLimitMiddleware, RateLimiter

bot = Bot()
bot.use(LoggingMiddleware())
bot.use(RateLimitMiddleware(RateLimiter(max_calls=10, window_seconds=60)))

@bot.command("shout", "Shout your text back: /shout <text>")
def shout(ctx):
    if not ctx.args:
        return "Usage: /shout <text>"
    return " ".join(ctx.args).upper() + "!"

reply = bot.handle(Message(user_id="1", text="/shout hello there"))
print(reply.text)  # HELLO THERE!
```

Handlers receive a `Context` with the parsed `command`, `args` list,
`raw_args` string, and the original `message`. Return a string, a `Reply`,
or `None` for silence.

Middleware is any callable `(ctx, next_call) -> Reply | None`. Call
`next_call()` to continue the chain, or return a `Reply` early to
short-circuit (that is how the allowlist and rate limiter block users).

## Adapters

Adapters translate between a platform's payload dicts and the neutral types:

```python
from vamp_bot import telegram_to_message, reply_to_telegram

message = telegram_to_message(update_dict)   # platform -> neutral
reply = bot.handle(message)
payload = reply_to_telegram(reply)           # neutral -> platform
# send `payload` with the platform's own client
```

Discord-style mapping works the same way with `discord_to_message` and
`reply_to_discord`. To support another platform, write two small functions
like these — the router and commands stay unchanged.

## Reminders

`/remind <minutes> <text>` stores a reminder; `/reminders` lists yours. A
reminder is only *delivered* when you call `bot.deliver_reminders(now)` —
or `deliver_due_reminders(store, now, sender)` directly — with a registered
sender: any object with a `send(chat_id, text)` method, typically a thin
wrapper around your platform's client:

```python
from datetime import datetime, timedelta
from vamp_bot import ConsoleSender, Message, create_demo_bot

bot = create_demo_bot(sender=ConsoleSender())  # prints deliveries; swap in your own sender
bot.handle(Message(user_id="1", text="/remind 5 drink water", chat_id="chat-1"))
bot.deliver_reminders(datetime.now() + timedelta(minutes=6))
# bot> ⏰ Reminder: drink water
```

Without a registered sender, reminders stay queued and are never sent:
vamp-bot ships no live bot client and makes no network calls — you bring
the sender, the framework brings the scheduling. The offline simulator
demonstrates this end to end: `vamp-bot simulate --demo` jumps 6 minutes
after the sample conversation and delivers the sample reminder.

Reminders are **in-memory only**: they live in the `Reminders` store for
the lifetime of the process and vanish on restart — there is no file or
database backing them. If the sender fails to deliver a due reminder
(network error, bad chat), the reminder stays queued and is retried on the
next `deliver_reminders(now)` call instead of being lost.

## Tests

```bash
PYTHONPATH=src python3 -m unittest discover -s tests
```

The suite covers routing, argument parsing, middleware order, rate limiting,
adapter mapping, the demo commands, reminder delivery through a fake
adapter, and the simulator.

## License

MIT — see [LICENSE](LICENSE).

Built by Lavish Gangwar.
