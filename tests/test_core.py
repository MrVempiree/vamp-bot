import unittest

from vamp_bot.core import (
    AllowlistMiddleware,
    Bot,
    LoggingMiddleware,
    Message,
    RateLimitMiddleware,
    Router,
    parse_command,
)
from vamp_bot.ratelimit import RateLimiter


class ParseCommandTests(unittest.TestCase):
    def test_plain_command(self):
        self.assertEqual(parse_command("/echo hi"), ("echo", ["hi"], "hi"))

    def test_quoted_arguments(self):
        name, args, _ = parse_command('/echo "hello world" again')
        self.assertEqual(name, "echo")
        self.assertEqual(args, ["hello world", "again"])

    def test_command_name_is_lowercased(self):
        self.assertEqual(parse_command("/ECHO hi")[0], "echo")

    def test_non_command_returns_none(self):
        self.assertIsNone(parse_command("hello there"))
        self.assertIsNone(parse_command(""))
        self.assertIsNone(parse_command("/"))


class RouterTests(unittest.TestCase):
    def setUp(self):
        self.router = Router()
        self.router.register("ping", lambda ctx: "pong", "Reply with pong")

    def test_dispatch_known_command(self):
        reply = self.router.dispatch(Message(user_id="1", text="/ping"))
        self.assertEqual(reply.text, "pong")

    def test_dispatch_unknown_command(self):
        reply = self.router.dispatch(Message(user_id="1", text="/nope"))
        self.assertIn("Unknown command", reply.text)

    def test_dispatch_non_command_is_none(self):
        self.assertIsNone(self.router.dispatch(Message(user_id="1", text="hi")))

    def test_help_lines(self):
        self.assertIn("/ping — Reply with pong", self.router.help_lines())


class BotMiddlewareTests(unittest.TestCase):
    def make_bot(self):
        bot = Bot()
        bot.command("ping", "Reply with pong")(lambda ctx: "pong")
        return bot

    def test_middleware_runs_in_registration_order(self):
        order = []

        def first(ctx, nxt):
            order.append("first")
            return nxt()

        def second(ctx, nxt):
            order.append("second")
            return nxt()

        bot = self.make_bot()
        bot.use(first).use(second)
        reply = bot.handle(Message(user_id="1", text="/ping"))
        self.assertEqual(reply.text, "pong")
        self.assertEqual(order, ["first", "second"])

    def test_logging_middleware_records_messages(self):
        logger = LoggingMiddleware()
        bot = self.make_bot()
        bot.use(logger)
        bot.handle(Message(user_id="7", text="/ping"))
        self.assertEqual(logger.records, [("7", "/ping")])

    def test_allowlist_blocks_strangers(self):
        bot = self.make_bot()
        bot.use(AllowlistMiddleware({"42"}))
        blocked = bot.handle(Message(user_id="9", text="/ping"))
        allowed = bot.handle(Message(user_id="42", text="/ping"))
        self.assertIn("allowlist", blocked.text)
        self.assertEqual(allowed.text, "pong")

    def test_rate_limit_middleware_blocks_after_budget(self):
        bot = self.make_bot()
        bot.use(RateLimitMiddleware(RateLimiter(max_calls=2, window_seconds=60)))
        self.assertEqual(bot.handle(Message(user_id="1", text="/ping")).text, "pong")
        self.assertEqual(bot.handle(Message(user_id="1", text="/ping")).text, "pong")
        self.assertIn("rate limit", bot.handle(Message(user_id="1", text="/ping")).text)
        # A different user still has budget.
        self.assertEqual(bot.handle(Message(user_id="2", text="/ping")).text, "pong")

    def test_non_command_message_gets_no_reply(self):
        bot = self.make_bot()
        self.assertIsNone(bot.handle(Message(user_id="1", text="hello")))


if __name__ == "__main__":
    unittest.main()
