import datetime
from decimal import Decimal

from .converter import (DecimalFloatMismatchError, RatesNotAvailableError,
                        _Cache, _fetch_json, _is_future, _to_number)


class NanoConverter(object):
    """
    Get Nano (XNO) rates and conversion. CoinGecko only gives free access to
    prices from the last 365 days.
    """
    _LATEST_URL = 'https://api.coingecko.com/api/v3/simple/price'
    _HISTORY_URL = 'https://api.coingecko.com/api/v3/coins/nano/history'
    _RANGE_URL = 'https://api.coingecko.com/api/v3/coins/nano/market_chart/range'

    def __init__(self, force_decimal=False, cache_seconds=0):
        self._force_decimal = force_decimal
        self._cache = _Cache(cache_seconds)

    def _price(self, currency, date_obj, use_decimal):
        date_str = date_obj and date_obj.strftime('%Y-%m-%d')
        return self._cache.get(
            (currency, use_decimal, date_str),
            lambda: self._ask_price(currency, date_obj, use_decimal))

    def _ask_price(self, currency, date_obj, use_decimal):
        """Return the price, or None if CoinGecko does not have it"""
        currency = currency.lower()
        if date_obj is None:
            data = _fetch_json(self._LATEST_URL, {
                'ids': 'nano', 'vs_currencies': currency}, use_decimal) or {}
            prices = data.get('nano', {})
        elif _is_future(date_obj.strftime('%Y-%m-%d')):
            return None
        else:
            data = _fetch_json(self._HISTORY_URL, {
                'date': date_obj.strftime('%d-%m-%Y'),
                'localization': 'false'}, use_decimal) or {}
            prices = data.get('market_data', {}).get('current_price', {})
        price = prices.get(currency)
        return None if price is None else _to_number(price, use_decimal)

    def get_latest_price(self, currency):
        """Get latest price of one Nano (XNO) in a valid currency"""
        return self._price(currency, None, self._force_decimal)

    def get_previous_price(self, currency, date_obj):
        """Get price of one Nano (XNO) on a given date"""
        price = self._price(currency, date_obj, self._force_decimal)
        if price is None:
            raise RatesNotAvailableError(
                "Nano rates source not ready for given date")
        return price

    def get_previous_price_list(self, currency, start_date, end_date):
        """Get list of Nano (XNO) prices between two dates"""
        epoch = datetime.date(1970, 1, 1)
        day = 24 * 60 * 60
        start = datetime.date(start_date.year, start_date.month, start_date.day)
        end = datetime.date(end_date.year, end_date.month, end_date.day)
        data = _fetch_json(self._RANGE_URL, {
            'vs_currency': currency.lower(),
            'from': (start - epoch).days * day,
            'to': ((end - epoch).days + 1) * day - 1}, self._force_decimal) or {}
        # Prices are in time order, so the last one of each day is kept
        return {
            (epoch + datetime.timedelta(milliseconds=int(timestamp))).strftime('%Y-%m-%d'):
            _to_number(price, self._force_decimal)
            for timestamp, price in data.get('prices', [])}

    def _convert(self, amount, currency, date_obj, to_coin):
        use_decimal = isinstance(amount, Decimal) or self._force_decimal
        price = self._price(currency, date_obj, use_decimal)
        if not price:
            raise RatesNotAvailableError(
                "Nano rates source not ready for given date")
        try:
            return amount / price if to_coin else amount * price
        except TypeError:
            raise DecimalFloatMismatchError(
                "Nano conversion requires amount of type Decimal "
                "when force_decimal=True")

    def convert_to_xno(self, amount, currency):
        """Convert X amount to Nano (XNO)"""
        return self._convert(amount, currency, None, True)

    def convert_xno_to_cur(self, coins, currency):
        """Convert X Nano (XNO) to a valid currency amount"""
        return self._convert(coins, currency, None, False)

    def convert_to_xno_on(self, amount, currency, date_obj):
        """Convert X amount to Nano (XNO) based on a given date's rate"""
        return self._convert(amount, currency, date_obj, True)

    def convert_xno_to_cur_on(self, coins, currency, date_obj):
        """Convert X Nano (XNO) to a valid currency amount on a given date"""
        return self._convert(coins, currency, date_obj, False)

    def get_symbol(self):
        """Unicode symbol for Nano (XNO)"""
        return "\u04FE"


_Nano_Converter = NanoConverter()

get_xno_symbol = _Nano_Converter.get_symbol
convert_xno_to_cur_on = _Nano_Converter.convert_xno_to_cur_on
convert_to_xno_on = _Nano_Converter.convert_to_xno_on
convert_xno_to_cur = _Nano_Converter.convert_xno_to_cur
convert_to_xno = _Nano_Converter.convert_to_xno
get_latest_price = _Nano_Converter.get_latest_price
get_previous_price = _Nano_Converter.get_previous_price
get_previous_price_list = _Nano_Converter.get_previous_price_list
