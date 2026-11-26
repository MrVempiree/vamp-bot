import unittest

from vamp_bot.ratelimit import RateLimiter


class FakeClock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


class RateLimiterTests(unittest.TestCase):
    def test_allows_up_to_max_then_blocks(self):
        limiter = RateLimiter(max_calls=3, window_seconds=60, clock=FakeClock())
        self.assertTrue(limiter.allow("u1"))
        self.assertTrue(limiter.allow("u1"))
        self.assertTrue(limiter.allow("u1"))
        self.assertFalse(limiter.allow("u1"))

    def test_budget_is_per_key(self):
        limiter = RateLimiter(max_calls=1, window_seconds=60, clock=FakeClock())
        self.assertTrue(limiter.allow("u1"))
        self.assertTrue(limiter.allow("u2"))
        self.assertFalse(limiter.allow("u1"))

    def test_window_expiry_restores_budget(self):
        clock = FakeClock()
        limiter = RateLimiter(max_calls=1, window_seconds=60, clock=clock)
        self.assertTrue(limiter.allow("u1"))
        self.assertFalse(limiter.allow("u1"))
        clock.advance(61)
        self.assertTrue(limiter.allow("u1"))

    def test_reset_clears_budget(self):
        limiter = RateLimiter(max_calls=1, window_seconds=60, clock=FakeClock())
        self.assertTrue(limiter.allow("u1"))
        limiter.reset("u1")
        self.assertTrue(limiter.allow("u1"))

    def test_invalid_configuration_raises(self):
        with self.assertRaises(ValueError):
            RateLimiter(max_calls=0)
        with self.assertRaises(ValueError):
            RateLimiter(window_seconds=0)


if __name__ == "__main__":
    unittest.main()
