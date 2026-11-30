"""Offline simulator CLI: feed sample messages through the bot, print replies.

Usage:
    vamp-bot simulate --demo      # run the built-in sample conversation
    vamp-bot simulate             # read lines from stdin ("user: /echo hi")
    python3 -m vamp_bot.simulator simulate --demo
"""

from __future__ import annotations

import argparse
import sys
from datetime import datetime, timedelta

from .adapters import ConsoleSender
from .commands import create_demo_bot
from .core import Bot, Message

SAMPLE_MESSAGES = [
    ("alice", "/start"),
    ("alice", "/help"),
    ("bob", "/echo hello from the simulator"),
    ("alice", "/time"),
    ("bob", "/remind 5 stretch and drink water"),
    ("bob", "/reminders"),
    ("alice", "just chatting, not a command"),
    ("alice", "/unknown"),
]


def _parse_line(line: str):
    line = line.strip()
    if not line:
        return None
    if ":" in line:
        user, text = line.split(":", 1)
        return user.strip() or "demo", text.strip()
    return "demo", line


def run_simulation(bot: Bot, messages) -> list:
    """Run (user_id, text) pairs through the bot; return printable lines."""
    output = []
    for user_id, text in messages:
        output.append(f"{user_id}> {text}")
        reply = bot.handle(Message(user_id=str(user_id), text=text, chat_id="simulator"))
        output.append(f"bot> {reply.text}" if reply is not None else "bot> (no reply)")
    return output


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="vamp-bot", description="vamp-bot offline simulator")
    sub = parser.add_subparsers(dest="command")
    simulate = sub.add_parser("simulate", help="Feed messages through the bot offline")
    simulate.add_argument("--demo", action="store_true", help="Run the built-in sample conversation")
    args = parser.parse_args(argv)

    if args.command in (None, "simulate") and getattr(args, "demo", False):
        # Demo clock: after the sample conversation, jump 6 minutes so the
        # "/remind 5 stretch and drink water" line is due, then deliver it
        # through the registered sender — end-to-end reminder delivery.
        now_holder = {"now": datetime.now()}
        bot = create_demo_bot(
            clock=lambda: now_holder["now"], sender=ConsoleSender()
        )
        for line in run_simulation(bot, SAMPLE_MESSAGES):
            print(line)
        print("--- 6 minutes later ---")
        now_holder["now"] += timedelta(minutes=6)
        bot.deliver_reminders(now_holder["now"])
        return 0

    bot = create_demo_bot(sender=ConsoleSender())
    if args.command == "simulate":
        messages = [pair for pair in (_parse_line(line) for line in sys.stdin) if pair]
    else:
        parser.print_help()
        return 2

    for line in run_simulation(bot, messages):
        print(line)
    bot.deliver_reminders(datetime.now())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
