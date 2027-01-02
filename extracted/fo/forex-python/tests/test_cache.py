"""
Tests for cache_seconds, which keeps answers for a while. They never touch the
network.
"""
import datetime
from decimal import Decimal
from unittest.mock import patch

from forex_python.bitcoin import BtcConverter
from forex_python.converter import CurrencyRates, RatesNotAvailableError
from forex_python.nano import NanoConverter
from tests.test_offline import DAY, DOWN, FakeWeb, reply, rows

RATES = dict({'C%02d' % number: 2.5 for number in range(150)}, INR=90.5, EUR=0.5)


class CacheTest(FakeWeb):

    def setUp(self):
        super().setUp()
        self.now = 1000.0
        patcher = patch('time.monotonic', lambda: self.now)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.main = reply({'date': '2026-12-29', 'base': 'USD', 'rates': RATES})
        self.backup = rows('BTC', {'USD': 40000})
        self.coingecko = reply({'bitcoin': {'usd': 50000}, 'nano': {'usd': 0.5}})


class TestCurrencyRatesCache(CacheTest):

    def setUp(self):
        super().setUp()
        self.c = CurrencyRates(cache_seconds=60)

    def test_nothing_is_kept_by_default(self):
        c = CurrencyRates()
        c.get_rate('USD', 'INR')
        c.get_rate('USD', 'INR')
        self.assertEqual(len(self.calls), 2)

    def test_repeated_call_uses_the_kept_rate(self):
        self.assertEqual(self.c.get_rate('USD', 'INR'), 90.5)
        self.now += 59
        self.assertEqual(self.c.get_rate('USD', 'INR'), 90.5)
        self.assertEqual(self.c.convert('USD', 'INR', 2), 181.0)
        self.assertEqual(len(self.calls), 1)

    def test_rate_is_fetched_again_when_the_time_is_over(self):
        self.c.get_rate('USD', 'INR')
        self.now += 60
        self.main = reply({'date': '2026-12-30', 'base': 'USD', 'rates': {'INR': 91}})
        self.assertEqual(self.c.get_rate('USD', 'INR'), 91.0)

    def test_different_questions_are_kept_apart(self):
        self.c.get_rate('USD', 'INR')
        self.c.get_rate('USD', 'EUR')
        self.c.get_rate('USD', 'INR', DAY)
        self.c.get_rate('USD', 'INR', DAY - datetime.timedelta(days=1))
        self.c.get_rates('USD')
        self.assertEqual(len(self.calls), 5)

    def test_decimal_and_float_are_kept_apart(self):
        self.c.convert('USD', 'INR', 2)
        self.assertEqual(self.c.convert('USD', 'INR', Decimal(2)), Decimal('181.0'))

    def test_changing_a_result_does_not_change_the_kept_rates(self):
        self.c.get_rates('USD').clear()
        self.assertEqual(self.c.get_rates('USD')['INR'], 90.5)
        self.assertEqual(len(self.calls), 1)

    def test_failure_is_not_kept(self):
        main, self.main, self.backup = self.main, DOWN, DOWN
        self.assertRaises(RatesNotAvailableError, self.c.get_rate, 'USD', 'INR')
        self.main = main
        self.assertEqual(self.c.get_rate('USD', 'INR'), 90.5)

    def test_objects_do_not_share_rates(self):
        self.c.get_rate('USD', 'INR')
        CurrencyRates(cache_seconds=60).get_rate('USD', 'INR')
        self.assertEqual(len(self.calls), 2)

    def test_memory_use_is_limited(self):
        for number in range(1500):
            self.c.get_rate('USD', 'INR', DAY - datetime.timedelta(days=number))
        self.assertLessEqual(len(self.c._cache), 1000)


class TestCoinCache(CacheTest):

    def test_latest_prices(self):
        for coin, price in ((BtcConverter(cache_seconds=60), 50000.0),
                            (NanoConverter(cache_seconds=60), 0.5)):
            self.calls.clear()
            self.assertEqual(coin.get_latest_price('USD'), price)
            self.assertEqual(coin.get_latest_price('USD'), price)
            self.assertEqual(len(self.calls), 1)
            self.now += 60
            coin.get_latest_price('USD')
            self.assertEqual(len(self.calls), 2)

    def test_past_prices(self):
        b = BtcConverter(cache_seconds=60)
        b.get_previous_price('USD', DAY)
        self.assertEqual(b.convert_btc_to_cur_on(2, 'USD', DAY), 80000.0)
        self.assertEqual(len(self.calls), 1)

    def test_missing_price_is_not_kept(self):
        n = NanoConverter(cache_seconds=60)
        good, self.coingecko = self.coingecko, reply({}, 429)
        self.assertIsNone(n.get_latest_price('USD'))
        self.coingecko = good
        self.assertEqual(n.get_latest_price('USD'), 0.5)
