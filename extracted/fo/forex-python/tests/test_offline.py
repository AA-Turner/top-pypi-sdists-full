"""
Tests that never touch the network. FakeWeb answers in the same format as the
real services, so these cover outages and odd data that live tests cannot.
"""
import datetime
import json
from decimal import Decimal
from unittest import TestCase
from unittest.mock import patch

import requests

from forex_python.bitcoin import BtcConverter
from forex_python.converter import (CurrencyCodes, CurrencyRates,
                                    DecimalFloatMismatchError, RatesNotAvailableError,
                                    get_currency_code_from_symbol,
                                    get_currency_name, get_symbol)

DAY = datetime.date(2026, 12, 29)
DOWN = requests.exceptions.ConnectionError('service is down')


def reply(body, status=200):
    response = requests.Response()
    response.status_code = status
    response._content = (body if isinstance(body, str) else json.dumps(body)).encode('utf-8')
    response.encoding = 'utf-8'
    return response


def rows(base, rates, date='2026-12-29'):
    return reply([{'date': date, 'base': base, 'quote': quote, 'rate': rate}
                  for quote, rate in rates.items()])


class FakeWeb(TestCase):
    """
    Set self.main, self.backup and self.coingecko to a response, an exception
    to raise, or a function of the request parameters.
    """

    def setUp(self):
        self.main = self.backup = self.coingecko = DOWN
        self.calls = []
        patcher = patch('requests.get', self._get)
        patcher.start()
        self.addCleanup(patcher.stop)

    def _get(self, url, params=None, **kwargs):
        for name, host in (('main', 'https://theratesapi.com/'),
                           ('backup', 'https://api.frankfurter.dev/'),
                           ('coingecko', 'https://api.coingecko.com/')):
            if url.startswith(host):
                break
        else:
            raise AssertionError('unexpected address ' + url)
        self.calls.append((name, url, params, kwargs))
        answer = getattr(self, name)
        if callable(answer):
            answer = answer(url, params)
        if isinstance(answer, Exception):
            raise answer
        return answer

    def called(self):
        return [call[0] for call in self.calls]


class TestMainSource(FakeWeb):

    def setUp(self):
        super().setUp()
        self.c = CurrencyRates()
        self.main = reply({'date': '2026-12-29', 'base': 'USD',
                           'rates': {'INR': 93.5725, 'IDR': 18522}})

    def test_backup_is_not_called_when_main_source_answers(self):
        self.assertEqual(self.c.get_rate('USD', 'INR'), 93.5725)
        self.assertEqual(self.called(), ['main'])

    def test_every_request_has_a_time_limit(self):
        self.c.get_rate('USD', 'INR')
        self.main = DOWN
        self.assertRaises(RatesNotAvailableError, self.c.get_rate, 'USD', 'INR')
        self.assertEqual(self.called(), ['main', 'main', 'backup'])
        for call in self.calls:
            self.assertTrue(call[3].get('timeout'))

    def test_whole_number_rate_is_a_float(self):
        self.assertIs(type(self.c.get_rate('USD', 'IDR')), float)
        self.assertIs(type(self.c.get_rates('USD')['IDR']), float)

    def test_force_decimal_rates_are_exact_decimals(self):
        c = CurrencyRates(force_decimal=True)
        self.assertEqual(c.get_rate('USD', 'INR'), Decimal('93.5725'))
        self.assertIs(type(c.get_rates('USD')['IDR']), Decimal)

    def test_convert_rejects_float_when_decimal_is_forced(self):
        c = CurrencyRates(force_decimal=True)
        self.assertRaises(DecimalFloatMismatchError, c.convert, 'USD', 'INR', 1.5)

    def test_future_date_is_refused_without_a_request(self):
        tomorrow = datetime.date.today() + datetime.timedelta(days=1)
        self.assertRaises(RatesNotAvailableError, self.c.get_rates, 'USD', tomorrow)
        self.assertRaises(RatesNotAvailableError, self.c.get_rate, 'USD', 'INR', tomorrow)
        self.assertRaises(RatesNotAvailableError, self.c.convert, 'USD', 'INR', 1, tomorrow)
        self.assertEqual(self.calls, [])

    def test_today_is_not_a_future_date(self):
        self.assertEqual(self.c.get_rate('USD', 'INR', datetime.datetime.now()), 93.5725)


class TestSmallRates(FakeWeb):
    """
    The main source rounds to 6 decimals, which ruins rates like VND to USD.
    """

    def setUp(self):
        super().setUp()
        self.main = self.answer
        self.euro = reply({'date': '2026-12-29', 'base': 'EUR',
                           'rates': {'USD': 1.0662, 'VND': 27692}})

    def answer(self, url, params):
        if params['base'] == 'EUR':
            self.assertTrue(url.endswith('/2026-12-29'), url)
            return self.euro
        return reply({'date': '2026-12-29', 'base': 'VND',
                      'rates': {'USD': 0.000039, 'EUR': 0.000036}})

    def test_get_rate(self):
        self.assertAlmostEqual(CurrencyRates().get_rate('VND', 'USD'), 1.0662 / 27692, places=12)

    def test_get_rate_to_euro(self):
        self.assertAlmostEqual(CurrencyRates().get_rate('VND', 'EUR'), 1.0 / 27692, places=12)

    def test_get_rates(self):
        rates = CurrencyRates().get_rates('VND')
        self.assertAlmostEqual(rates['USD'], 1.0662 / 27692, places=12)
        self.assertAlmostEqual(rates['EUR'], 1.0 / 27692, places=12)

    def test_convert_decimal(self):
        amount = CurrencyRates().convert('VND', 'USD', Decimal(27692))
        self.assertAlmostEqual(amount, Decimal('1.0662'), places=12)

    def test_rounded_rate_is_kept_if_the_second_request_fails(self):
        self.euro = DOWN
        self.assertEqual(CurrencyRates().get_rate('VND', 'USD'), 0.000039)


class TestBackupSource(FakeWeb):

    def setUp(self):
        super().setUp()
        self.c = CurrencyRates()
        self.backup = rows('USD', {'AED': 3.6725, 'INR': 94})

    def test_used_when_main_source_is_down(self):
        self.assertEqual(self.c.get_rate('USD', 'INR'), 94.0)
        self.assertIs(type(self.c.get_rate('USD', 'INR')), float)

    def test_used_when_main_source_returns_an_error_page(self):
        self.main = reply('<html>Gateway Timeout</html>', 504)
        self.assertEqual(self.c.get_rate('USD', 'INR'), 94.0)

    def test_used_when_main_source_returns_something_other_than_json(self):
        self.main = reply('<html>Maintenance</html>')
        self.assertEqual(self.c.get_rate('USD', 'INR'), 94.0)

    def test_used_when_main_source_lacks_the_currency(self):
        self.main = reply({'date': '2026-12-31', 'base': 'USD', 'rates': {}})
        self.assertEqual(self.c.get_rate('USD', 'AED'), 3.6725)
        self.assertEqual(self.c.convert('USD', 'AED', 2), 7.345)

    def test_receives_the_requested_date(self):
        self.c.get_rate('USD', 'AED', DAY)
        self.assertEqual(self.calls[-1][2],
                         {'base': 'USD', 'quotes': 'AED', 'date': '2026-12-29'})

    def test_decimal(self):
        c = CurrencyRates(force_decimal=True)
        self.assertEqual(c.get_rate('USD', 'AED'), Decimal('3.6725'))
        self.assertIs(type(c.get_rate('USD', 'INR')), Decimal)

    def test_get_rates_lists_only_real_currencies(self):
        self.backup = rows('USD', {'AED': 3.6725, 'INR': 94, 'BTC': 0.00002, 'AAVE': 0.01})
        self.assertEqual(self.c.get_rates('USD'), {'AED': 3.6725, 'INR': 94.0})

    def test_unknown_currency_raises(self):
        self.main = reply({'error': 'Invalid base or symbols'}, 400)
        self.backup = reply({'status': 422, 'message': 'invalid currency: XYZ'}, 422)
        self.assertRaises(RatesNotAvailableError, self.c.get_rates, 'XYZ')
        self.assertRaises(RatesNotAvailableError, self.c.get_rate, 'USD', 'XYZ')
        self.assertRaises(RatesNotAvailableError, self.c.convert, 'USD', 'XYZ', 1)

    def test_everything_down_raises_the_library_error(self):
        self.backup = DOWN
        self.assertRaises(RatesNotAvailableError, self.c.get_rates, 'USD')
        self.assertRaises(RatesNotAvailableError, self.c.get_rate, 'USD', 'INR')
        self.assertRaises(RatesNotAvailableError, self.c.convert, 'USD', 'INR', 1)


class TestIncompleteList(FakeWeb):
    """
    Until its second bank has published, the main source lists about 30
    currencies for the day instead of about 150.
    """

    def setUp(self):
        super().setUp()
        self.c = CurrencyRates()
        self.main = reply({'date': '2026-12-31', 'base': 'USD', 'rates': {'INR': 93.5}})
        self.backup = rows('USD', {'INR': 94, 'AED': 3.6725, 'BTC': 0.00002})

    def test_missing_currencies_come_from_the_backup(self):
        self.assertEqual(self.c.get_rates('USD'), {'INR': 93.5, 'AED': 3.6725})

    def test_backup_is_asked_for_the_same_date(self):
        self.c.get_rates('USD', DAY)
        self.assertEqual(self.calls[-1][2], {'base': 'USD', 'date': '2026-12-29'})

    def test_main_rates_are_kept_when_the_backup_is_down(self):
        self.backup = DOWN
        self.assertEqual(self.c.get_rates('USD'), {'INR': 93.5})

    def test_zero_rate_from_main_does_not_overwrite_backup_rate(self):
        self.main = reply({'date': '2026-12-31', 'base': 'VND', 'rates': {'USD': 0.0}})
        self.backup = rows('VND', {'USD': 0.000039, 'AED': 0.00014})
        self.assertEqual(self.c.get_rate('VND', 'USD'), 0.000039)
        self.assertEqual(self.c.get_rates('VND'), {'USD': 0.000039, 'AED': 0.00014})

    def test_zero_decimal_rate_from_main_does_not_overwrite_backup_rate(self):
        c = CurrencyRates(force_decimal=True)
        self.main = reply({'date': '2026-12-31', 'base': 'VND', 'rates': {'USD': 0}})
        self.backup = rows('VND', {'USD': '0.000039'})
        self.assertEqual(c.get_rate('VND', 'USD'), Decimal('0.000039'))

    def test_backup_is_not_called_for_a_complete_list(self):
        codes = ['C%02d' % number for number in range(150)]
        self.main = reply({'date': '2026-12-29', 'base': 'USD',
                           'rates': dict.fromkeys(codes, 2.5)})
        self.assertEqual(len(self.c.get_rates('USD')), 150)
        self.assertEqual(self.called(), ['main'])


class TestBitcoin(FakeWeb):

    def setUp(self):
        super().setUp()
        self.b = BtcConverter()
        self.d = BtcConverter(force_decimal=True)
        self.coingecko = reply({'bitcoin': {'usd': 50000}})
        self.backup = rows('BTC', {'USD': 40000})

    def test_latest_price(self):
        self.assertEqual(self.b.get_latest_price('USD'), 50000.0)
        self.assertIs(type(self.b.get_latest_price('USD')), float)
        self.assertIs(type(self.d.get_latest_price('USD')), Decimal)

    def test_latest_price_uses_backup_when_rate_limited(self):
        self.coingecko = reply({'status': {'error_code': 429}}, 429)
        self.assertEqual(self.b.get_latest_price('USD'), 40000.0)

    def test_latest_price_uses_backup_when_down(self):
        self.coingecko = DOWN
        self.assertEqual(self.b.get_latest_price('USD'), 40000.0)

    def test_latest_price_of_unknown_currency_is_none(self):
        self.coingecko = reply({'bitcoin': {}})
        self.backup = reply({'status': 422}, 422)
        self.assertIsNone(self.b.get_latest_price('XYZ'))
        self.assertIsNone(self.d.get_latest_price('XYZ'))
        self.assertRaises(RatesNotAvailableError, self.b.convert_to_btc, 1, 'XYZ')
        self.assertRaises(RatesNotAvailableError, self.b.convert_btc_to_cur, 1, 'XYZ')

    def test_everything_down_raises_the_library_error(self):
        self.coingecko = self.backup = DOWN
        self.assertRaises(RatesNotAvailableError, self.b.get_latest_price, 'USD')
        self.assertRaises(RatesNotAvailableError, self.b.get_previous_price, 'USD', DAY)
        self.assertRaises(RatesNotAvailableError, self.b.get_previous_price_list, 'USD', DAY, DAY)

    def test_previous_price(self):
        self.assertEqual(self.b.get_previous_price('USD', DAY), 40000.0)
        self.assertIs(type(self.d.get_previous_price('USD', DAY)), Decimal)
        self.assertEqual(self.calls[0][2],
                         {'base': 'BTC', 'quotes': 'USD', 'date': '2026-12-29'})

    def test_previous_price_missing_raises(self):
        self.backup = reply([])
        self.assertRaises(RatesNotAvailableError, self.b.get_previous_price, 'USD', DAY)

    def test_previous_price_in_future_raises(self):
        tomorrow = datetime.date.today() + datetime.timedelta(days=1)
        self.assertRaises(RatesNotAvailableError, self.b.get_previous_price, 'USD', tomorrow)

    def test_previous_price_list(self):
        self.backup = reply([
            {'date': '2026-12-28', 'base': 'BTC', 'quote': 'USD', 'rate': 48529},
            {'date': '2026-12-29', 'base': 'BTC', 'quote': 'USD', 'rate': 48109.5}])
        start = datetime.date(2026, 12, 28)
        prices = self.b.get_previous_price_list('USD', start, DAY)
        self.assertEqual(prices, {'2026-12-28': 48529.0, '2026-12-29': 48109.5})
        self.assertIs(type(prices['2026-12-28']), float)
        self.assertEqual(self.calls[-1][2], {'base': 'BTC', 'quotes': 'USD',
                                             'from': '2026-12-28', 'to': '2026-12-29'})
        self.assertIs(type(self.d.get_previous_price_list('USD', start, DAY)['2026-12-28']),
                      Decimal)

    def test_previous_price_list_of_unknown_currency_is_empty(self):
        self.backup = reply({'status': 422}, 422)
        self.assertEqual(self.b.get_previous_price_list('XYZ', DAY, DAY), {})

    def test_conversions(self):
        self.assertEqual(self.b.convert_to_btc(100000, 'USD'), 2.0)
        self.assertEqual(self.b.convert_btc_to_cur(2, 'USD'), 100000.0)
        self.assertEqual(self.b.convert_to_btc_on(100000, 'USD', DAY), 2.5)
        self.assertEqual(self.b.convert_btc_to_cur_on(2, 'USD', DAY), 80000.0)

    def test_decimal_amount_gives_decimal_result(self):
        two = Decimal(2)
        self.assertEqual(self.b.convert_btc_to_cur(two, 'USD'), Decimal(100000))
        self.assertIs(type(self.b.convert_to_btc(two, 'USD')), Decimal)
        self.assertIs(type(self.b.convert_to_btc_on(two, 'USD', DAY)), Decimal)
        self.assertIs(type(self.b.convert_btc_to_cur_on(two, 'USD', DAY)), Decimal)

    def test_float_is_rejected_when_decimal_is_forced(self):
        self.assertRaises(DecimalFloatMismatchError, self.d.convert_to_btc, 1.5, 'USD')
        self.assertRaises(DecimalFloatMismatchError, self.d.convert_btc_to_cur, 1.5, 'USD')
        self.assertRaises(DecimalFloatMismatchError, self.d.convert_to_btc_on, 1.5, 'USD', DAY)
        self.assertRaises(DecimalFloatMismatchError, self.d.convert_btc_to_cur_on, 1.5, 'USD', DAY)


class TestCurrencyCodes(TestCase):

    def test_cfa_symbol_gives_a_currency_in_use(self):
        self.assertEqual(get_currency_code_from_symbol('CFA'), 'XAF')

    def test_loops_over_the_same_object_are_independent(self):
        codes = CurrencyCodes()
        total = len(list(codes))
        self.assertGreater(total, 100)
        self.assertEqual(sum(1 for _ in codes for _ in codes), total * total)

    def test_newer_currencies_have_a_name_and_a_symbol(self):
        for code in ('BYN', 'CUP', 'MRU', 'SLE', 'SSP', 'SVC', 'VES', 'XCG', 'ZWG'):
            self.assertTrue(get_currency_name(code), code)
            self.assertTrue(get_symbol(code), code)

    def test_symbol_gives_the_newer_currency_and_not_the_one_it_replaced(self):
        for symbol, code in (('Br', 'BYN'), ('UM', 'MRU'), ('Le', 'SLE'), ('Db', 'STN')):
            self.assertEqual(get_currency_code_from_symbol(symbol), code)

    def test_each_code_is_listed_once(self):
        codes = [currency['cc'] for currency in CurrencyCodes()]
        self.assertEqual(len(codes), len(set(codes)))
