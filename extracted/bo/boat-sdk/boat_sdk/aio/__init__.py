
"""The asyncio client of boat. Install it with ``pip install "boat-sdk[async]"``.

    from boat_sdk.aio import AsyncBoat

The models and the exceptions are those of ``boat_sdk``.
"""
try:
    import aiohttp  # noqa: F401
    import aiohttp_retry  # noqa: F401
except ImportError as e:
    raise ImportError('boat_sdk.aio needs aiohttp. Install it with: pip install "boat-sdk[async]"') from e

from boat_sdk._shared import CreateManyError
from boat_sdk.aio.api.boat_api import BoatApi
from boat_sdk.aio.api_client import ApiClient
from boat_sdk.aio.configuration import Configuration
from boat_sdk.aio.helpers import AsyncBoat

__all__ = ["AsyncBoat", "ApiClient", "BoatApi", "Configuration", "CreateManyError"]
