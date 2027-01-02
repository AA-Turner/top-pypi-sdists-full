import datetime
from decimal import Decimal

from forex_python.nano import (NanoConverter, get_xno_symbol, get_latest_price,
                               get_previous_price, get_previous_price_list,
                               convert_to_xno, convert_xno_to_cur)
from forex_python.converter import DecimalFloatMismatchError, RatesNotAvailableError
from tests.test_offline import DAY, DOWN, FakeWeb, reply

DAY_BEFORE = DAY - datetime.timedelta(days=1)


def milliseconds(*args):
    moment = datetime.datetime(*args, tzinfo=datetime.timezone.utc)
    return int(moment.timestamp() * 1000)


class NanoTest(FakeWeb):
    """
    CoinGecko limits free use, so these tests use copies of its answers
    """

    def setUp(self):
        super().setUp()
        self.n = NanoConverter()
        self.d = NanoConverter(force_decimal=True)
        self.coingecko = self.answer

    def answer(self, url, params):
        if url.endswith('/simple/price'):
            self.assertEqual(params['ids'], 'nano')
            return reply({'nano': {'usd': 0.5} if params['vs_currencies'] == 'usd' else {}})
        if url.endswith('/coins/nano/history'):
            self.assertEqual(params['date'], '29-12-2026')
            return reply({'id': 'nano', 'market_data': {'current_price': {'usd': 0.25}}})
        if url.endswith('/coins/nano/market_chart/range'):
            if params['vs_currency'] != 'usd':
                return reply({'error': 'invalid vs_currency'}, 400)
            return reply({'prices': [[milliseconds(2026, 12, 28, 1), 0.1],
                                     [milliseconds(2026, 12, 28, 23), 0.2],
                                     [milliseconds(2026, 12, 29, 23), 1]]})
        raise AssertionError('unexpected address ' + url)


class TestNano(NanoTest):

    def test_symbol(self):
        self.assertEqual(self.n.get_symbol(), "\u04FE")
        self.assertEqual(get_xno_symbol(), "\u04FE")

    def test_latest_price(self):
        self.assertEqual(get_latest_price('USD'), 0.5)
        self.assertEqual(get_latest_price('usd'), 0.5)
        self.assertEqual(self.d.get_latest_price('USD'), Decimal('0.5'))

    def test_latest_price_of_unknown_currency_is_none(self):
        self.assertIsNone(self.n.get_latest_price('XYZ'))

    def test_previous_price(self):
        self.assertEqual(get_previous_price('USD', DAY), 0.25)
        self.assertEqual(self.d.get_previous_price('USD', DAY), Decimal('0.25'))

    def test_previous_price_of_unknown_currency_raises(self):
        self.assertRaises(RatesNotAvailableError, get_previous_price, 'XYZ', DAY)

    def test_price_list_has_the_last_price_of_each_day(self):
        prices = get_previous_price_list('USD', DAY_BEFORE, DAY)
        self.assertEqual(prices, {'2026-12-28': 0.2, '2026-12-29': 1.0})
        self.assertIs(type(prices['2026-12-29']), float)

    def test_price_list_covers_whole_days_for_dates_and_datetimes(self):
        get_previous_price_list('USD', DAY_BEFORE, DAY)
        get_previous_price_list('USD', datetime.datetime(2026, 12, 28, 18, 30),
                                datetime.datetime(2026, 12, 29, 9, 15))
        for call in self.calls:
            self.assertEqual(call[2], {
                'vs_currency': 'usd',
                'from': milliseconds(2026, 12, 28) // 1000,
                'to': milliseconds(2026, 12, 29, 23, 59, 59) // 1000})

    def test_price_list_of_unknown_currency_is_empty(self):
        self.assertEqual(get_previous_price_list('XYZ', DAY_BEFORE, DAY), {})

    def test_conversions(self):
        self.assertEqual(convert_to_xno(250, 'USD'), 500.0)
        self.assertEqual(convert_xno_to_cur(2, 'USD'), 1.0)
        self.assertEqual(self.n.convert_to_xno_on(1, 'USD', DAY), 4.0)
        self.assertEqual(self.n.convert_xno_to_cur_on(4, 'USD', DAY), 1.0)
        self.assertEqual(self.n.convert_to_xno(Decimal(1), 'USD'), Decimal(2))

    def test_conversion_with_unknown_currency_raises(self):
        self.assertRaises(RatesNotAvailableError, convert_to_xno, 250, 'XYZ')

    def test_float_is_rejected_when_decimal_is_forced(self):
        self.assertRaises(DecimalFloatMismatchError, self.d.convert_to_xno, 1.5, 'USD')

    def test_future_date_is_refused_without_a_request(self):
        tomorrow = datetime.date.today() + datetime.timedelta(days=1)
        self.assertRaises(RatesNotAvailableError, self.n.get_previous_price, 'USD', tomorrow)
        self.assertRaises(RatesNotAvailableError, self.n.convert_to_xno_on, 1, 'USD', tomorrow)
        self.assertEqual(self.calls, [])

    def test_every_request_has_a_time_limit(self):
        self.n.get_latest_price('USD')
        self.n.get_previous_price('USD', DAY)
        self.n.get_previous_price_list('USD', datetime.datetime(2026, 12, 28),
                                       datetime.datetime(2026, 12, 29))
        self.assertEqual(len(self.calls), 3)
        for call in self.calls:
            self.assertTrue(call[3].get('timeout'))

    def test_outage_raises_the_library_error(self):
        self.coingecko = DOWN
        self.assertRaises(RatesNotAvailableError, self.n.get_latest_price, 'USD')
        self.assertRaises(RatesNotAvailableError, self.n.get_previous_price, 'USD', DAY)
        self.assertRaises(RatesNotAvailableError, self.n.get_previous_price_list,
                          'USD', datetime.datetime(2026, 12, 28), datetime.datetime(2026, 12, 29))
