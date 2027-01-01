"""Official Python client for the Kite API (https://platform.kite.sa/docs).

    from kite_sa import Kite

    kite = Kite()  # reads KITE_API_KEY
    for listing in kite.listings.search_all(city="riyadh", listing_type="rent"):
        print(listing["id"], listing["price"]["yearly_sar"])
"""

from .client import Kite, KiteError

__all__ = ["Kite", "KiteError"]
__version__ = "1.15.3"
