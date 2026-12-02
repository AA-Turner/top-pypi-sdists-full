from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.campaign_test_send import CampaignTestSend
from ...models.error import Error
from ...models.test_send_campaign_body import TestSendCampaignBody
from ...types import Response


def _get_kwargs(
    campaign_id: UUID,
    *,
    body: TestSendCampaignBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/campaigns/{campaign_id}/test".format(
            campaign_id=quote(str(campaign_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> CampaignTestSend | Error | None:
    if response.status_code == 200:
        response_200 = CampaignTestSend.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[CampaignTestSend | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    campaign_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: TestSendCampaignBody,
) -> Response[CampaignTestSend | Error]:
    """Send one real message on the channel the campaign will actually use.

     A real send through the real provider, not a preview. The value of a test send is that it proves the
    account, the domain, the From header and the rendering all work together — which a preview cannot,
    because it touches none of them.

    ⛔ It goes out on the channel the CAMPAIGN uses. A campaign whose channels are `["slack"]` has no
    account, no domain and no From header to prove, so an e-mailed test would exercise nothing the send
    would do; it posts to a verified connected destination instead. `to` is therefore required only when
    the campaign sends by e-mail — for a connected channel the destination is the organisation's own
    verified connection and is never accepted from the caller.

    Args:
        campaign_id (UUID):
        body (TestSendCampaignBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CampaignTestSend | Error]
    """

    kwargs = _get_kwargs(
        campaign_id=campaign_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    campaign_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: TestSendCampaignBody,
) -> CampaignTestSend | Error | None:
    """Send one real message on the channel the campaign will actually use.

     A real send through the real provider, not a preview. The value of a test send is that it proves the
    account, the domain, the From header and the rendering all work together — which a preview cannot,
    because it touches none of them.

    ⛔ It goes out on the channel the CAMPAIGN uses. A campaign whose channels are `["slack"]` has no
    account, no domain and no From header to prove, so an e-mailed test would exercise nothing the send
    would do; it posts to a verified connected destination instead. `to` is therefore required only when
    the campaign sends by e-mail — for a connected channel the destination is the organisation's own
    verified connection and is never accepted from the caller.

    Args:
        campaign_id (UUID):
        body (TestSendCampaignBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CampaignTestSend | Error
    """

    return sync_detailed(
        campaign_id=campaign_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    campaign_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: TestSendCampaignBody,
) -> Response[CampaignTestSend | Error]:
    """Send one real message on the channel the campaign will actually use.

     A real send through the real provider, not a preview. The value of a test send is that it proves the
    account, the domain, the From header and the rendering all work together — which a preview cannot,
    because it touches none of them.

    ⛔ It goes out on the channel the CAMPAIGN uses. A campaign whose channels are `["slack"]` has no
    account, no domain and no From header to prove, so an e-mailed test would exercise nothing the send
    would do; it posts to a verified connected destination instead. `to` is therefore required only when
    the campaign sends by e-mail — for a connected channel the destination is the organisation's own
    verified connection and is never accepted from the caller.

    Args:
        campaign_id (UUID):
        body (TestSendCampaignBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CampaignTestSend | Error]
    """

    kwargs = _get_kwargs(
        campaign_id=campaign_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    campaign_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: TestSendCampaignBody,
) -> CampaignTestSend | Error | None:
    """Send one real message on the channel the campaign will actually use.

     A real send through the real provider, not a preview. The value of a test send is that it proves the
    account, the domain, the From header and the rendering all work together — which a preview cannot,
    because it touches none of them.

    ⛔ It goes out on the channel the CAMPAIGN uses. A campaign whose channels are `["slack"]` has no
    account, no domain and no From header to prove, so an e-mailed test would exercise nothing the send
    would do; it posts to a verified connected destination instead. `to` is therefore required only when
    the campaign sends by e-mail — for a connected channel the destination is the organisation's own
    verified connection and is never accepted from the caller.

    Args:
        campaign_id (UUID):
        body (TestSendCampaignBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CampaignTestSend | Error
    """

    return (
        await asyncio_detailed(
            campaign_id=campaign_id,
            client=client,
            body=body,
        )
    ).parsed
