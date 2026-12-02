from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.send_ads_word_press_refunds_body import SendAdsWordPressRefundsBody
from ...models.send_ads_word_press_refunds_response_200 import SendAdsWordPressRefundsResponse200
from ...types import Response


def _get_kwargs(
    *,
    body: SendAdsWordPressRefundsBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/ads-wordpress/refunds",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SendAdsWordPressRefundsResponse200 | None:
    if response.status_code == 200:
        response_200 = SendAdsWordPressRefundsResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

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
) -> Response[Error | SendAdsWordPressRefundsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    body: SendAdsWordPressRefundsBody,
) -> Response[Error | SendAdsWordPressRefundsResponse200]:
    """The plugin withdraws or restates orders cancelled, failed or refunded after they were reported.

     Site token only (WPPAID). An order the plugin reported (only once PAID) and that was then cancelled,
    failed or refunded in full is withdrawn exactly as the events API's retraction does: not uploaded
    yet, it never goes; uploaded, the network gets ONE retraction. Refunded in part (`refunded_minor` =
    refunded so far, with `currency`), the sale is restated to what was kept. The reference is forced
    into the site's own namespace, so a site can withdraw only its own orders. `not_found` counts
    references the pipeline does not have yet (the plugin tries again later). Idempotent. Audit action
    `ads.outcomes_retracted` when something changed.

    Args:
        body (SendAdsWordPressRefundsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SendAdsWordPressRefundsResponse200]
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
    client: AuthenticatedClient,
    body: SendAdsWordPressRefundsBody,
) -> Error | SendAdsWordPressRefundsResponse200 | None:
    """The plugin withdraws or restates orders cancelled, failed or refunded after they were reported.

     Site token only (WPPAID). An order the plugin reported (only once PAID) and that was then cancelled,
    failed or refunded in full is withdrawn exactly as the events API's retraction does: not uploaded
    yet, it never goes; uploaded, the network gets ONE retraction. Refunded in part (`refunded_minor` =
    refunded so far, with `currency`), the sale is restated to what was kept. The reference is forced
    into the site's own namespace, so a site can withdraw only its own orders. `not_found` counts
    references the pipeline does not have yet (the plugin tries again later). Idempotent. Audit action
    `ads.outcomes_retracted` when something changed.

    Args:
        body (SendAdsWordPressRefundsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SendAdsWordPressRefundsResponse200
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    body: SendAdsWordPressRefundsBody,
) -> Response[Error | SendAdsWordPressRefundsResponse200]:
    """The plugin withdraws or restates orders cancelled, failed or refunded after they were reported.

     Site token only (WPPAID). An order the plugin reported (only once PAID) and that was then cancelled,
    failed or refunded in full is withdrawn exactly as the events API's retraction does: not uploaded
    yet, it never goes; uploaded, the network gets ONE retraction. Refunded in part (`refunded_minor` =
    refunded so far, with `currency`), the sale is restated to what was kept. The reference is forced
    into the site's own namespace, so a site can withdraw only its own orders. `not_found` counts
    references the pipeline does not have yet (the plugin tries again later). Idempotent. Audit action
    `ads.outcomes_retracted` when something changed.

    Args:
        body (SendAdsWordPressRefundsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SendAdsWordPressRefundsResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    body: SendAdsWordPressRefundsBody,
) -> Error | SendAdsWordPressRefundsResponse200 | None:
    """The plugin withdraws or restates orders cancelled, failed or refunded after they were reported.

     Site token only (WPPAID). An order the plugin reported (only once PAID) and that was then cancelled,
    failed or refunded in full is withdrawn exactly as the events API's retraction does: not uploaded
    yet, it never goes; uploaded, the network gets ONE retraction. Refunded in part (`refunded_minor` =
    refunded so far, with `currency`), the sale is restated to what was kept. The reference is forced
    into the site's own namespace, so a site can withdraw only its own orders. `not_found` counts
    references the pipeline does not have yet (the plugin tries again later). Idempotent. Audit action
    `ads.outcomes_retracted` when something changed.

    Args:
        body (SendAdsWordPressRefundsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SendAdsWordPressRefundsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
