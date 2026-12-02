import datetime
from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.xero_export_preview import XeroExportPreview
from ...types import UNSET, Response


def _get_kwargs(
    *,
    from_: datetime.date,
    to: datetime.date,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_from_ = from_.isoformat()
    params["from"] = json_from_

    json_to = to.isoformat()
    params["to"] = json_to

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/accounting/xero/preview",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | XeroExportPreview | None:
    if response.status_code == 200:
        response_200 = XeroExportPreview.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | XeroExportPreview]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    from_: datetime.date,
    to: datetime.date,
) -> Response[Error | XeroExportPreview]:
    """What the Xero files would contain, without downloading them (staff).

     docs/76 §3.4. Row counts for all four kinds over one period, without downloading anything.

    ⛔ **This endpoint exists because a browser download cannot read a response.** The admin screen
    downloads each file with an anchor, so the browser hands the response to its download manager and
    the page never sees it — a count returned only by `exportXero` would reach no operator.

    Reports `over_limit` per kind, so the screen can say the period is too large **before** the operator
    clicks and gets a 422 from `exportXero`.

    Args:
        from_ (datetime.date):
        to (datetime.date):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | XeroExportPreview]
    """

    kwargs = _get_kwargs(
        from_=from_,
        to=to,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    from_: datetime.date,
    to: datetime.date,
) -> Error | XeroExportPreview | None:
    """What the Xero files would contain, without downloading them (staff).

     docs/76 §3.4. Row counts for all four kinds over one period, without downloading anything.

    ⛔ **This endpoint exists because a browser download cannot read a response.** The admin screen
    downloads each file with an anchor, so the browser hands the response to its download manager and
    the page never sees it — a count returned only by `exportXero` would reach no operator.

    Reports `over_limit` per kind, so the screen can say the period is too large **before** the operator
    clicks and gets a 422 from `exportXero`.

    Args:
        from_ (datetime.date):
        to (datetime.date):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | XeroExportPreview
    """

    return sync_detailed(
        client=client,
        from_=from_,
        to=to,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    from_: datetime.date,
    to: datetime.date,
) -> Response[Error | XeroExportPreview]:
    """What the Xero files would contain, without downloading them (staff).

     docs/76 §3.4. Row counts for all four kinds over one period, without downloading anything.

    ⛔ **This endpoint exists because a browser download cannot read a response.** The admin screen
    downloads each file with an anchor, so the browser hands the response to its download manager and
    the page never sees it — a count returned only by `exportXero` would reach no operator.

    Reports `over_limit` per kind, so the screen can say the period is too large **before** the operator
    clicks and gets a 422 from `exportXero`.

    Args:
        from_ (datetime.date):
        to (datetime.date):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | XeroExportPreview]
    """

    kwargs = _get_kwargs(
        from_=from_,
        to=to,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    from_: datetime.date,
    to: datetime.date,
) -> Error | XeroExportPreview | None:
    """What the Xero files would contain, without downloading them (staff).

     docs/76 §3.4. Row counts for all four kinds over one period, without downloading anything.

    ⛔ **This endpoint exists because a browser download cannot read a response.** The admin screen
    downloads each file with an anchor, so the browser hands the response to its download manager and
    the page never sees it — a count returned only by `exportXero` would reach no operator.

    Reports `over_limit` per kind, so the screen can say the period is too large **before** the operator
    clicks and gets a 422 from `exportXero`.

    Args:
        from_ (datetime.date):
        to (datetime.date):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | XeroExportPreview
    """

    return (
        await asyncio_detailed(
            client=client,
            from_=from_,
            to=to,
        )
    ).parsed
