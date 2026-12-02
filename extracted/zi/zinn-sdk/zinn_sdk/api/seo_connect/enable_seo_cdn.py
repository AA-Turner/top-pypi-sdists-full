from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.seo_cdn import SeoCdn
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/seo-connection/cdn",
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SeoCdn | None:
    if response.status_code == 200:
        response_200 = SeoCdn.from_dict(response.json())

        return response_200

    if response.status_code == 201:
        response_201 = SeoCdn.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | SeoCdn]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
) -> Response[Error | SeoCdn]:
    """Switch the Zinn® CDN on for this site, in one click. Idempotent.

     Creates (or finds) the site's pull zone and answers with its hostname (`201` when created, `200`
    when it already existed or was switched back on). ⛔ Nothing is charged at the click: each UTC day's
    traffic is charged afterwards from Zinn® credit at the 2x markup, and each month is topped up to a
    pro-rated minimum. Refused with nothing created: a site hosted with us (`409`, it keeps the Premium
    CDN), a site not on https (`422`), credit below one month's minimum (`422`,
    `refusal.zinnCdn.noCredit`), an account not in good standing (`403`). Audited. Needs `seo.spend`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoCdn]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient,
) -> Error | SeoCdn | None:
    """Switch the Zinn® CDN on for this site, in one click. Idempotent.

     Creates (or finds) the site's pull zone and answers with its hostname (`201` when created, `200`
    when it already existed or was switched back on). ⛔ Nothing is charged at the click: each UTC day's
    traffic is charged afterwards from Zinn® credit at the 2x markup, and each month is topped up to a
    pro-rated minimum. Refused with nothing created: a site hosted with us (`409`, it keeps the Premium
    CDN), a site not on https (`422`), credit below one month's minimum (`422`,
    `refusal.zinnCdn.noCredit`), an account not in good standing (`403`). Audited. Needs `seo.spend`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoCdn
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
) -> Response[Error | SeoCdn]:
    """Switch the Zinn® CDN on for this site, in one click. Idempotent.

     Creates (or finds) the site's pull zone and answers with its hostname (`201` when created, `200`
    when it already existed or was switched back on). ⛔ Nothing is charged at the click: each UTC day's
    traffic is charged afterwards from Zinn® credit at the 2x markup, and each month is topped up to a
    pro-rated minimum. Refused with nothing created: a site hosted with us (`409`, it keeps the Premium
    CDN), a site not on https (`422`), credit below one month's minimum (`422`,
    `refusal.zinnCdn.noCredit`), an account not in good standing (`403`). Audited. Needs `seo.spend`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoCdn]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
) -> Error | SeoCdn | None:
    """Switch the Zinn® CDN on for this site, in one click. Idempotent.

     Creates (or finds) the site's pull zone and answers with its hostname (`201` when created, `200`
    when it already existed or was switched back on). ⛔ Nothing is charged at the click: each UTC day's
    traffic is charged afterwards from Zinn® credit at the 2x markup, and each month is topped up to a
    pro-rated minimum. Refused with nothing created: a site hosted with us (`409`, it keeps the Premium
    CDN), a site not on https (`422`), credit below one month's minimum (`422`,
    `refusal.zinnCdn.noCredit`), an account not in good standing (`403`). Audited. Needs `seo.spend`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoCdn
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
