from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.send_ads_saved_view_now_response_200 import SendAdsSavedViewNowResponse200
from ...types import Response


def _get_kwargs(
    view_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/analytics/views/{view_id}/send".format(
            view_id=quote(str(view_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SendAdsSavedViewNowResponse200 | None:
    if response.status_code == 200:
        response_200 = SendAdsSavedViewNowResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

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
) -> Response[Error | SendAdsSavedViewNowResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    view_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SendAdsSavedViewNowResponse200]:
    """E-mail a saved view to its recipients now (za-286).

     Gated on `ads.manage`; audit action `ads.saved_view.send`. Does not move the schedule. Refused (`422
    notInGoodStanding`) when the organisation is not in good standing, `422 viewRecipients` when the
    view has no recipient, `422 mailRefused` when the mail service refused. Throttled per caller
    (`ads_report_send`, 300 per hour).

    Args:
        view_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SendAdsSavedViewNowResponse200]
    """

    kwargs = _get_kwargs(
        view_id=view_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    view_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SendAdsSavedViewNowResponse200 | None:
    """E-mail a saved view to its recipients now (za-286).

     Gated on `ads.manage`; audit action `ads.saved_view.send`. Does not move the schedule. Refused (`422
    notInGoodStanding`) when the organisation is not in good standing, `422 viewRecipients` when the
    view has no recipient, `422 mailRefused` when the mail service refused. Throttled per caller
    (`ads_report_send`, 300 per hour).

    Args:
        view_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SendAdsSavedViewNowResponse200
    """

    return sync_detailed(
        view_id=view_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    view_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SendAdsSavedViewNowResponse200]:
    """E-mail a saved view to its recipients now (za-286).

     Gated on `ads.manage`; audit action `ads.saved_view.send`. Does not move the schedule. Refused (`422
    notInGoodStanding`) when the organisation is not in good standing, `422 viewRecipients` when the
    view has no recipient, `422 mailRefused` when the mail service refused. Throttled per caller
    (`ads_report_send`, 300 per hour).

    Args:
        view_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SendAdsSavedViewNowResponse200]
    """

    kwargs = _get_kwargs(
        view_id=view_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    view_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SendAdsSavedViewNowResponse200 | None:
    """E-mail a saved view to its recipients now (za-286).

     Gated on `ads.manage`; audit action `ads.saved_view.send`. Does not move the schedule. Refused (`422
    notInGoodStanding`) when the organisation is not in good standing, `422 viewRecipients` when the
    view has no recipient, `422 mailRefused` when the mail service refused. Throttled per caller
    (`ads_report_send`, 300 per hour).

    Args:
        view_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SendAdsSavedViewNowResponse200
    """

    return (
        await asyncio_detailed(
            view_id=view_id,
            client=client,
        )
    ).parsed
