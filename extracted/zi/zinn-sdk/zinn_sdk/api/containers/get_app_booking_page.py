import datetime
from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    service: str | Unset = UNSET,
    staff: str | Unset = UNSET,
    from_: datetime.date | Unset = UNSET,
    tz: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["service"] = service

    params["staff"] = staff

    json_from_: str | Unset = UNSET
    if not isinstance(from_, Unset):
        json_from_ = from_.isoformat()
    params["from"] = json_from_

    params["tz"] = tz

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/public/app-signin/book",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Any | str | None:
    if response.status_code == 200:
        response_200 = response.text
        return response_200

    if response.status_code == 401:
        response_401 = cast(Any, None)
        return response_401

    if response.status_code == 404:
        response_404 = cast(Any, None)
        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Any | str]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    service: str | Unset = UNSET,
    staff: str | Unset = UNSET,
    from_: datetime.date | Unset = UNSET,
    tz: str | Unset = UNSET,
) -> Response[Any | str]:
    """The page where an app's visitor books a time.

     Answers our own relay only, which serves `/_zinn/*` on the app's address; every other caller gets
    404. Not for API clients.

    Args:
        service (str | Unset):
        staff (str | Unset):
        from_ (datetime.date | Unset):
        tz (str | Unset):  Example: Europe/London.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | str]
    """

    kwargs = _get_kwargs(
        service=service,
        staff=staff,
        from_=from_,
        tz=tz,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    service: str | Unset = UNSET,
    staff: str | Unset = UNSET,
    from_: datetime.date | Unset = UNSET,
    tz: str | Unset = UNSET,
) -> Any | str | None:
    """The page where an app's visitor books a time.

     Answers our own relay only, which serves `/_zinn/*` on the app's address; every other caller gets
    404. Not for API clients.

    Args:
        service (str | Unset):
        staff (str | Unset):
        from_ (datetime.date | Unset):
        tz (str | Unset):  Example: Europe/London.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | str
    """

    return sync_detailed(
        client=client,
        service=service,
        staff=staff,
        from_=from_,
        tz=tz,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    service: str | Unset = UNSET,
    staff: str | Unset = UNSET,
    from_: datetime.date | Unset = UNSET,
    tz: str | Unset = UNSET,
) -> Response[Any | str]:
    """The page where an app's visitor books a time.

     Answers our own relay only, which serves `/_zinn/*` on the app's address; every other caller gets
    404. Not for API clients.

    Args:
        service (str | Unset):
        staff (str | Unset):
        from_ (datetime.date | Unset):
        tz (str | Unset):  Example: Europe/London.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | str]
    """

    kwargs = _get_kwargs(
        service=service,
        staff=staff,
        from_=from_,
        tz=tz,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    service: str | Unset = UNSET,
    staff: str | Unset = UNSET,
    from_: datetime.date | Unset = UNSET,
    tz: str | Unset = UNSET,
) -> Any | str | None:
    """The page where an app's visitor books a time.

     Answers our own relay only, which serves `/_zinn/*` on the app's address; every other caller gets
    404. Not for API clients.

    Args:
        service (str | Unset):
        staff (str | Unset):
        from_ (datetime.date | Unset):
        tz (str | Unset):  Example: Europe/London.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | str
    """

    return (
        await asyncio_detailed(
            client=client,
            service=service,
            staff=staff,
            from_=from_,
            tz=tz,
        )
    ).parsed
