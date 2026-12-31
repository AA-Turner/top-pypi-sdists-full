import datetime
from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.get_app_booking_slots_response_200 import GetAppBookingSlotsResponse200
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
        "url": "/v1/public/app-signin/slots",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | GetAppBookingSlotsResponse200 | None:
    if response.status_code == 200:
        response_200 = GetAppBookingSlotsResponse200.from_dict(response.json())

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Any | GetAppBookingSlotsResponse200]:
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
) -> Response[Any | GetAppBookingSlotsResponse200]:
    """The free times of an app's bookings, as JSON.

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
        Response[Any | GetAppBookingSlotsResponse200]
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
) -> Any | GetAppBookingSlotsResponse200 | None:
    """The free times of an app's bookings, as JSON.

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
        Any | GetAppBookingSlotsResponse200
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
) -> Response[Any | GetAppBookingSlotsResponse200]:
    """The free times of an app's bookings, as JSON.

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
        Response[Any | GetAppBookingSlotsResponse200]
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
) -> Any | GetAppBookingSlotsResponse200 | None:
    """The free times of an app's bookings, as JSON.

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
        Any | GetAppBookingSlotsResponse200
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
