import aiohttp
from yarl import URL

try:
    from blokhus_internal.auth import credentials, handshake_authorization
except ModuleNotFoundError as error:
    if error.name != "blokhus_internal":
        raise

    async def credentials(
        request: aiohttp.ClientRequest, handler: aiohttp.ClientHandlerType
    ) -> aiohttp.ClientResponse:
        return await handler(request)

    async def handshake_authorization(api_origin: str) -> str | None:  # noqa: RUF029
        return None


def origin(url: str | URL) -> str:
    return str(URL(url).origin())
