from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.campaign_preview import CampaignPreview
from ...models.campaign_template_input import CampaignTemplateInput
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: CampaignTemplateInput,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/campaigns/preview",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> CampaignPreview | Error | None:
    if response.status_code == 200:
        response_200 = CampaignPreview.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[CampaignPreview | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CampaignTemplateInput,
) -> Response[CampaignPreview | Error]:
    """Render a template with example values.

     Rendered by the engine, through the same renderer the send uses. A preview computed in the client is
    a second implementation of the substitution rules, and the first time it disagrees an author ships
    copy they never actually saw.

    Args:
        body (CampaignTemplateInput): ⛔ `body` is PLAIN TEXT, not HTML. The HTML body is derived
            by escaping it wholesale, which is what makes a customer-controlled merge value
            structurally unable to inject markup. An unknown magic tag is refused here rather than at
            send time.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CampaignPreview | Error]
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
    body: CampaignTemplateInput,
) -> CampaignPreview | Error | None:
    """Render a template with example values.

     Rendered by the engine, through the same renderer the send uses. A preview computed in the client is
    a second implementation of the substitution rules, and the first time it disagrees an author ships
    copy they never actually saw.

    Args:
        body (CampaignTemplateInput): ⛔ `body` is PLAIN TEXT, not HTML. The HTML body is derived
            by escaping it wholesale, which is what makes a customer-controlled merge value
            structurally unable to inject markup. An unknown magic tag is refused here rather than at
            send time.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CampaignPreview | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CampaignTemplateInput,
) -> Response[CampaignPreview | Error]:
    """Render a template with example values.

     Rendered by the engine, through the same renderer the send uses. A preview computed in the client is
    a second implementation of the substitution rules, and the first time it disagrees an author ships
    copy they never actually saw.

    Args:
        body (CampaignTemplateInput): ⛔ `body` is PLAIN TEXT, not HTML. The HTML body is derived
            by escaping it wholesale, which is what makes a customer-controlled merge value
            structurally unable to inject markup. An unknown magic tag is refused here rather than at
            send time.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CampaignPreview | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: CampaignTemplateInput,
) -> CampaignPreview | Error | None:
    """Render a template with example values.

     Rendered by the engine, through the same renderer the send uses. A preview computed in the client is
    a second implementation of the substitution rules, and the first time it disagrees an author ships
    copy they never actually saw.

    Args:
        body (CampaignTemplateInput): ⛔ `body` is PLAIN TEXT, not HTML. The HTML body is derived
            by escaping it wholesale, which is what makes a customer-controlled merge value
            structurally unable to inject markup. An unknown magic tag is refused here rather than at
            send time.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CampaignPreview | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
