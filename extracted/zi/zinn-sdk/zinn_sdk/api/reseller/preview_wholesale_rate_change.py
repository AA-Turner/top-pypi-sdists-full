from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.wholesale_rate import WholesaleRate
from ...models.wholesale_rate_preview import WholesaleRatePreview
from ...types import Response


def _get_kwargs(
    *,
    body: WholesaleRate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/reseller/wholesale-rates/preview",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | WholesaleRatePreview | None:
    if response.status_code == 200:
        response_200 = WholesaleRatePreview.from_dict(response.json())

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
) -> Response[Error | WholesaleRatePreview]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: WholesaleRate,
) -> Response[Error | WholesaleRatePreview]:
    """Who would this wholesale rate change actually hit?

     ⚖️ Owner ruling (`docs/99` §7.1): *"a preview of who is affected before the row is saved"*. "Who
    does this hit" is a question an operator **cannot** answer by reading a rate table — most-specific-
    wins means a platform change reaches only the resellers who have no narrower row of their own, so a
    grandfathered reseller is untouched. ⛔ Writes nothing: the candidate row is inserted inside a
    savepoint that is rolled back, so the answer comes from the real resolver rather than a second copy
    of the precedence rules. `notice_error` reports — rather than refuses — an increase scheduled inside
    the 30-day window, so the operator can see why their date is wrong. Requires staff
    `reseller.wholesale.manage`.

    Args:
        body (WholesaleRate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WholesaleRatePreview]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: WholesaleRate,
) -> Error | WholesaleRatePreview | None:
    """Who would this wholesale rate change actually hit?

     ⚖️ Owner ruling (`docs/99` §7.1): *"a preview of who is affected before the row is saved"*. "Who
    does this hit" is a question an operator **cannot** answer by reading a rate table — most-specific-
    wins means a platform change reaches only the resellers who have no narrower row of their own, so a
    grandfathered reseller is untouched. ⛔ Writes nothing: the candidate row is inserted inside a
    savepoint that is rolled back, so the answer comes from the real resolver rather than a second copy
    of the precedence rules. `notice_error` reports — rather than refuses — an increase scheduled inside
    the 30-day window, so the operator can see why their date is wrong. Requires staff
    `reseller.wholesale.manage`.

    Args:
        body (WholesaleRate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WholesaleRatePreview
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: WholesaleRate,
) -> Response[Error | WholesaleRatePreview]:
    """Who would this wholesale rate change actually hit?

     ⚖️ Owner ruling (`docs/99` §7.1): *"a preview of who is affected before the row is saved"*. "Who
    does this hit" is a question an operator **cannot** answer by reading a rate table — most-specific-
    wins means a platform change reaches only the resellers who have no narrower row of their own, so a
    grandfathered reseller is untouched. ⛔ Writes nothing: the candidate row is inserted inside a
    savepoint that is rolled back, so the answer comes from the real resolver rather than a second copy
    of the precedence rules. `notice_error` reports — rather than refuses — an increase scheduled inside
    the 30-day window, so the operator can see why their date is wrong. Requires staff
    `reseller.wholesale.manage`.

    Args:
        body (WholesaleRate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WholesaleRatePreview]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: WholesaleRate,
) -> Error | WholesaleRatePreview | None:
    """Who would this wholesale rate change actually hit?

     ⚖️ Owner ruling (`docs/99` §7.1): *"a preview of who is affected before the row is saved"*. "Who
    does this hit" is a question an operator **cannot** answer by reading a rate table — most-specific-
    wins means a platform change reaches only the resellers who have no narrower row of their own, so a
    grandfathered reseller is untouched. ⛔ Writes nothing: the candidate row is inserted inside a
    savepoint that is rolled back, so the answer comes from the real resolver rather than a second copy
    of the precedence rules. `notice_error` reports — rather than refuses — an increase scheduled inside
    the 30-day window, so the operator can see why their date is wrong. Requires staff
    `reseller.wholesale.manage`.

    Args:
        body (WholesaleRate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WholesaleRatePreview
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
