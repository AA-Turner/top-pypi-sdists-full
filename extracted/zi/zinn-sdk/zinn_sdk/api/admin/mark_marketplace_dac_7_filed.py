from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.dac_7_filing import Dac7Filing
from ...models.dac_7_mark_filed import Dac7MarkFiled
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    year: int,
    *,
    body: Dac7MarkFiled | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/marketplace/dac7/{year}/filed".format(
            year=quote(str(year), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Dac7Filing | Error | None:
    if response.status_code == 200:
        response_200 = Dac7Filing.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Dac7Filing | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    year: int,
    *,
    client: AuthenticatedClient | Client,
    body: Dac7MarkFiled | Unset = UNSET,
) -> Response[Dac7Filing | Error]:
    """Confirm the year's DAC7 report was submitted to HMRC (staff).

     The one action that stops the daily filing reminder. The reminder fires on Telegram, Slack and
    e-mail every day while a reporting year is unfiled, and it stops because the obligation was **met**
    — there is no snooze and no dismissal. The next reporting year opens on 1 January and it starts
    again.

    Records who confirmed it, when, and how many sellers were in the file at that moment.

    Args:
        year (int):
        body (Dac7MarkFiled | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Dac7Filing | Error]
    """

    kwargs = _get_kwargs(
        year=year,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    year: int,
    *,
    client: AuthenticatedClient | Client,
    body: Dac7MarkFiled | Unset = UNSET,
) -> Dac7Filing | Error | None:
    """Confirm the year's DAC7 report was submitted to HMRC (staff).

     The one action that stops the daily filing reminder. The reminder fires on Telegram, Slack and
    e-mail every day while a reporting year is unfiled, and it stops because the obligation was **met**
    — there is no snooze and no dismissal. The next reporting year opens on 1 January and it starts
    again.

    Records who confirmed it, when, and how many sellers were in the file at that moment.

    Args:
        year (int):
        body (Dac7MarkFiled | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Dac7Filing | Error
    """

    return sync_detailed(
        year=year,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    year: int,
    *,
    client: AuthenticatedClient | Client,
    body: Dac7MarkFiled | Unset = UNSET,
) -> Response[Dac7Filing | Error]:
    """Confirm the year's DAC7 report was submitted to HMRC (staff).

     The one action that stops the daily filing reminder. The reminder fires on Telegram, Slack and
    e-mail every day while a reporting year is unfiled, and it stops because the obligation was **met**
    — there is no snooze and no dismissal. The next reporting year opens on 1 January and it starts
    again.

    Records who confirmed it, when, and how many sellers were in the file at that moment.

    Args:
        year (int):
        body (Dac7MarkFiled | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Dac7Filing | Error]
    """

    kwargs = _get_kwargs(
        year=year,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    year: int,
    *,
    client: AuthenticatedClient | Client,
    body: Dac7MarkFiled | Unset = UNSET,
) -> Dac7Filing | Error | None:
    """Confirm the year's DAC7 report was submitted to HMRC (staff).

     The one action that stops the daily filing reminder. The reminder fires on Telegram, Slack and
    e-mail every day while a reporting year is unfiled, and it stops because the obligation was **met**
    — there is no snooze and no dismissal. The next reporting year opens on 1 January and it starts
    again.

    Records who confirmed it, when, and how many sellers were in the file at that moment.

    Args:
        year (int):
        body (Dac7MarkFiled | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Dac7Filing | Error
    """

    return (
        await asyncio_detailed(
            year=year,
            client=client,
            body=body,
        )
    ).parsed
