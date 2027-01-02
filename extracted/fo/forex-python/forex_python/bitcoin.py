from decimal import Decimal

from .converter import (DecimalFloatMismatchError, RatesNotAvailableError,
                        _Cache, _fetch_backup, _fetch_json, _is_future, _to_number)

LATEST_PRICE_URL = 'https://api.coingecko.com/api/v3/simple/price'


class BtcConverter(object):
    """
    Get Bitcoin rates and conversion
    """
    def __init__(self, force_decimal=False, cache_seconds=0):
        self._force_decimal = force_decimal
        self._cache = _Cache(cache_seconds)

    def _latest_price(self, currency, use_decimal):
        return self._cache.get(
            (currency, use_decimal), lambda: self._ask_latest_price(currency, use_decimal))

    def _ask_latest_price(self, currency, use_decimal):
        """
        Return the live price, or the newest daily price if that is not
        available, or None if neither source knows the currency
        """
        try:
            data = _fetch_json(LATEST_PRICE_URL, {
                'ids': 'bitcoin', 'vs_currencies': currency.lower()}, use_decimal) or {}
        except RatesNotAvailableError:
            data = {}
        price = data.get('bitcoin', {}).get(currency.lower())
        if price:
            return _to_number(price, use_decimal)
        rows = _fetch_backup('BTC', use_decimal, quotes=currency)
        return rows[0]['rate'] if rows else None

    def _price_on(self, currency, date_obj, use_decimal):
        """
        Return the price on the given date, or None if there is none
        """
        date_str = date_obj.strftime('%Y-%m-%d')
        if _is_future(date_str):
            return None

        def ask():
            rows = _fetch_backup('BTC', use_decimal, quotes=currency, date=date_str)
            return rows[0]['rate'] if rows else None

        return self._cache.get((currency, use_decimal, date_str), ask)

    def get_latest_price(self, currency):
        """
        Get latest price of one Bitcoin to valid currency 1BTC => X USD
        """
        return self._latest_price(currency, self._force_decimal)

    def get_previous_price(self, currency, date_obj):
        """
        Get price for one Bitcoin on given date
        """
        price = self._price_on(currency, date_obj, self._force_decimal)
        if not price:
            raise RatesNotAvailableError("BitCoin Rates Source Not Ready For Given date")
        return price

    def get_previous_price_list(self, currency, start_date, end_date):
        """
        Get list of Bitcoin prices between two dates
        """
        rows = _fetch_backup('BTC', self._force_decimal, **{
            'quotes': currency,
            'from': start_date.strftime('%Y-%m-%d'),
            'to': end_date.strftime('%Y-%m-%d')})
        return {row['date']: row['rate'] for row in rows}

    def convert_to_btc(self, amount, currency):
        """
        Convert X amount to Bitcoin
        """
        use_decimal = self._force_decimal or isinstance(amount, Decimal)
        price = self._latest_price(currency, use_decimal)
        if not price:
            raise RatesNotAvailableError("BitCoin Rates Source Not Ready For Given date")
        try:
            return amount / price
        except TypeError:
            raise DecimalFloatMismatchError(
                "convert_to_btc requires amount parameter is of type Decimal when force_decimal=True")

    def convert_btc_to_cur(self, coins, currency):
        """
        Convert X Bitcoin to valid currency amount
        """
        use_decimal = self._force_decimal or isinstance(coins, Decimal)
        price = self._latest_price(currency, use_decimal)
        if not price:
            raise RatesNotAvailableError("BitCoin Rates Source Not Ready For Given date")
        try:
            return coins * price
        except TypeError:
            raise DecimalFloatMismatchError(
                "convert_btc_to_cur requires coins parameter is of type Decimal when force_decimal=True")

    def convert_to_btc_on(self, amount, currency, date_obj):
        """
        Convert X amount to Bitcoin based on a given date's rate
        """
        use_decimal = self._force_decimal or isinstance(amount, Decimal)
        price = self._price_on(currency, date_obj, use_decimal)
        if not price:
            raise RatesNotAvailableError("BitCoin Rates Source Not Ready For Given date")
        try:
            return amount / price
        except TypeError:
            raise DecimalFloatMismatchError(
                "convert_to_btc_on requires amount parameter is of type Decimal when force_decimal=True")

    def convert_btc_to_cur_on(self, coins, currency, date_obj):
        """
        Convert X Bitcoin to valid currency amount based on given's date rate
        """
        use_decimal = self._force_decimal or isinstance(coins, Decimal)
        price = self._price_on(currency, date_obj, use_decimal)
        if not price:
            raise RatesNotAvailableError("BitCoin Rates Source Not Ready For Given date")
        try:
            return coins * price
        except TypeError:
            raise DecimalFloatMismatchError(
                "convert_btc_to_cur_on requires coins parameter is of type Decimal when force_decimal=True")

    def get_symbol(self):
        """
        Here is the Unicode symbol for Bitcoin:
        """
        return "\u0E3F"

_Btc_Converter = BtcConverter()

get_btc_symbol = _Btc_Converter.get_symbol
convert_btc_to_cur_on = _Btc_Converter.convert_btc_to_cur_on
convert_to_btc_on = _Btc_Converter.convert_to_btc_on
convert_btc_to_cur = _Btc_Converter.convert_btc_to_cur
convert_to_btc = _Btc_Converter.convert_to_btc
get_latest_price = _Btc_Converter.get_latest_price
get_previous_price = _Btc_Converter.get_previous_price
get_previous_price_list = _Btc_Converter.get_previous_price_list
