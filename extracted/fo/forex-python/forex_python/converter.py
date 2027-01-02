import datetime
import time
from decimal import Decimal
from pathlib import Path

import requests
import simplejson as json

# Seconds to wait for a rates service before giving up on it.
REQUEST_TIMEOUT = 10
BACKUP_URL = 'https://api.frankfurter.dev/v2/rates'
# The main source rounds to 6 decimals, so rates below this lose accuracy.
SMALL_RATE = 0.01
# The main source lists about 150 currencies, or about 30 until its second bank
# has published for the day.
COMPLETE_LIST = 100
# Most answers that one object keeps when cache_seconds is set.
CACHE_SIZE = 1000


class RatesNotAvailableError(Exception):
    """
    Raised when no source can provide the requested rate
    """
    pass


class DecimalFloatMismatchError(Exception):
    """
    A float has been supplied when force_decimal was set to True
    """
    pass


def _to_number(value, use_decimal):
    if use_decimal:
        return value if isinstance(value, Decimal) else Decimal(str(value))
    return float(value)


def _fetch_json(url, params, use_decimal=False):
    """
    Return the decoded answer, or None if the service answered with an error.
    Raise RatesNotAvailableError if the service could not be reached.
    """
    try:
        response = requests.get(url, params=params, timeout=REQUEST_TIMEOUT)
    except requests.exceptions.RequestException as error:
        raise RatesNotAvailableError("Currency Rates Source Not Ready: {0}".format(error))
    if response.status_code != 200:
        return None
    try:
        return json.loads(response.text, use_decimal=use_decimal)
    except ValueError:
        return None


def _fetch_backup(base_cur, use_decimal=False, **params):
    """
    Return the backup source's rows: [{'date', 'base', 'quote', 'rate'}, ...]
    """
    rows = _fetch_json(BACKUP_URL, dict(params, base=base_cur), use_decimal) or []
    for row in rows:
        row['rate'] = _to_number(row['rate'], use_decimal)
    return rows


def _is_future(date_str):
    return date_str != 'latest' and date_str > datetime.date.today().strftime('%Y-%m-%d')


class _Cache:
    """
    Keeps answers for a number of seconds, or not at all if that is 0
    """

    def __init__(self, seconds):
        self._seconds = seconds
        self._answers = {}

    def __len__(self):
        return len(self._answers)

    def get(self, key, fetch):
        if not self._seconds:
            return fetch()
        now = time.monotonic()
        kept = self._answers.get(key)
        if kept and now - kept[0] < self._seconds:
            return kept[1]
        answer = fetch()
        if answer:
            if len(self._answers) >= CACHE_SIZE:
                self._answers.clear()
            self._answers[key] = (now, answer)
        return answer


class Common:

    def __init__(self, force_decimal=False, cache_seconds=0):
        self._force_decimal = force_decimal
        self._cache = _Cache(cache_seconds)

    def _source_url(self):
        return "https://theratesapi.com/api/"

    def _get_date_string(self, date_obj):
        if date_obj is None:
            return 'latest'
        date_str = date_obj.strftime('%Y-%m-%d')
        return date_str

    def _fetch_main(self, date_str, use_decimal, **params):
        """
        Return (date, rates) from the main source; rates is empty if it has none
        """
        try:
            data = _fetch_json(self._source_url() + date_str,
                               dict(params, rtype='fpy'), use_decimal) or {}
        except RatesNotAvailableError:
            data = {}
        rates = data.get('rates') or {}
        return data.get('date'), {
            code: _to_number(rate, use_decimal) for code, rate in rates.items()}

    def _restore_small_rates(self, base_cur, date_str, rates, use_decimal):
        """
        Recalculate heavily rounded rates from the euro rates of the same day,
        which the main source publishes unrounded
        """
        small = [code for code, rate in rates.items() if rate < SMALL_RATE]
        if not small or not date_str or base_cur == 'EUR':
            return rates
        symbols = ','.join([base_cur] + [code for code in small if code != 'EUR'])
        _, euro = self._fetch_main(date_str, use_decimal, base='EUR', symbols=symbols)
        euro['EUR'] = _to_number(1, use_decimal)
        if euro.get(base_cur):
            for code in small:
                if euro.get(code):
                    rates[code] = euro[code] / euro[base_cur]
        return rates

    def _find_rates(self, base_cur, date_obj, use_decimal, dest_cur=None):
        """
        Return rates that were kept, or ask the sources for them
        """
        key = (base_cur, self._get_date_string(date_obj), use_decimal, dest_cur)
        return dict(self._cache.get(
            key, lambda: self._ask_sources(base_cur, date_obj, use_decimal, dest_cur)))

    def _ask_sources(self, base_cur, date_obj, use_decimal, dest_cur):
        """
        Return rates from the main source. The backup source is used if the
        main one is down, does not have dest_cur, or has an incomplete list
        """
        date_str = self._get_date_string(date_obj)
        if _is_future(date_str):
            raise RatesNotAvailableError(
                "Currency rates are not available for the future date {0}".format(date_str))

        params = {'base': base_cur}
        if dest_cur:
            params['symbols'] = dest_cur
        rate_date, rates = self._fetch_main(date_str, use_decimal, **params)
        rates = self._restore_small_rates(base_cur, rate_date, rates, use_decimal)
        if rates.get(dest_cur) if dest_cur else len(rates) >= COMPLETE_LIST:
            return rates

        params = {}
        if dest_cur:
            params['quotes'] = dest_cur
        if date_obj is not None:
            params['date'] = date_str
        try:
            rows = _fetch_backup(base_cur, use_decimal, **params)
        except RatesNotAvailableError:
            if not rates:
                raise
            return rates
        backup = {row['quote']: row['rate'] for row in rows}
        if not dest_cur:
            # The backup also lists metals and crypto coins
            backup = {code: rate for code, rate in backup.items()
                      if code not in ('BTC', base_cur) and get_currency_name(code)}
        backup.update({code: rate for code, rate in rates.items() if rate})
        return backup


class CurrencyRates(Common):

    def get_rates(self, base_cur, date_obj=None):
        rates = self._find_rates(base_cur, date_obj, self._force_decimal)
        if not rates:
            raise RatesNotAvailableError("Currency Rates Source Not Ready")
        return rates

    def _get_rate(self, base_cur, dest_cur, date_obj, use_decimal):
        rate = self._find_rates(base_cur, date_obj, use_decimal, dest_cur).get(dest_cur)
        if not rate:
            raise RatesNotAvailableError("Currency Rate {0} => {1} not available for Date {2}".format(
                base_cur, dest_cur, self._get_date_string(date_obj)))
        return rate

    def get_rate(self, base_cur, dest_cur, date_obj=None):
        if base_cur == dest_cur:
            if self._force_decimal:
                return Decimal(1)
            return 1.
        return self._get_rate(base_cur, dest_cur, date_obj, self._force_decimal)

    def convert(self, base_cur, dest_cur, amount, date_obj=None):
        if isinstance(amount, Decimal):
            use_decimal = True
        else:
            use_decimal = self._force_decimal

        if base_cur == dest_cur:  # Return same amount if both base_cur, dest_cur are same
            if use_decimal:
                return Decimal(amount)
            return float(amount)

        rate = self._get_rate(base_cur, dest_cur, date_obj, use_decimal)
        try:
            return rate * amount
        except TypeError:
            raise DecimalFloatMismatchError(
                "convert requires amount parameter is of type Decimal when force_decimal=True")


_CURRENCY_FORMATTER = CurrencyRates()

get_rates = _CURRENCY_FORMATTER.get_rates
get_rate = _CURRENCY_FORMATTER.get_rate
convert = _CURRENCY_FORMATTER.convert


class CurrencyCodes:

    def __init__(self):
        self.__currency_data = None

    @property
    def _currency_data(self):
        if self.__currency_data is None:
            currency_codes_file_path = Path(__file__).parent / 'raw_data/currencies.json'
            self.__currency_data = json.loads(currency_codes_file_path.read_text(encoding='utf-8'))
        return self.__currency_data

    def __iter__(self):
        return iter(self._currency_data)

    def _get_data(self, currency_code):
        currency_dict = next((item for item in self._currency_data if item["cc"] == currency_code), None)
        return currency_dict

    def _get_data_from_symbol(self, symbol):
        currency_dict = next((item for item in self._currency_data if item["symbol"] == symbol), None)
        return currency_dict

    def get_symbol(self, currency_code):
        currency_dict = self._get_data(currency_code)
        if currency_dict:
            return currency_dict.get('symbol')
        return None

    def get_currency_name(self, currency_code):
        currency_dict = self._get_data(currency_code)
        if currency_dict:
            return currency_dict.get('name')
        return None

    def get_currency_code_from_symbol(self, symbol):
        currency_dict = self._get_data_from_symbol(symbol)
        if currency_dict:
            return currency_dict.get('cc')
        return None


_CURRENCY_CODES = CurrencyCodes()

get_symbol = _CURRENCY_CODES.get_symbol
get_currency_name = _CURRENCY_CODES.get_currency_name
get_currency_code_from_symbol = _CURRENCY_CODES.get_currency_code_from_symbol
