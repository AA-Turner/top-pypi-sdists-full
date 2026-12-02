from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.attach_status_page_hostname_body import AttachStatusPageHostnameBody
from ...models.error import Error
from ...models.status_page import StatusPage
from ...types import Response


def _get_kwargs(
    page_id: UUID,
    *,
    body: AttachStatusPageHostnameBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/uptime/status-pages/{page_id}/hostname".format(
            page_id=quote(str(page_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | StatusPage | None:
    if response.status_code == 202:
        response_202 = StatusPage.from_dict(response.json())

        return response_202

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | StatusPage]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    page_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AttachStatusPageHostnameBody,
) -> Response[Error | StatusPage]:
    """Claim the customer's own address for the page (e.g. status.theirsite.com).

     Records a CLAIM on the address and returns the TXT record that proves you control it, in
    `hostname_claim.records`. ⛔⛔ Nothing reaches the edge and no certificate is requested yet
    (STATUSHOST): publish the TXT record in the address's own DNS zone, then call `/verify`. Only a
    proven claim is registered at the edge, which then hands back the CNAME to publish in
    `hostname_records`. This is what stops another account taking over an address whose old CNAME still
    points at us. Claiming the same address again keeps its token; a claim never proven is forgotten
    after 30 days, and a proven one is attached by the hourly sweep even if you never press verify. An
    own address is a monthly edge charge, so it needs an account in good standing (`403` for a suspended
    one); the page stays at its fallback address either way.

    Args:
        page_id (UUID):
        body (AttachStatusPageHostnameBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StatusPage]
    """

    kwargs = _get_kwargs(
        page_id=page_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    page_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AttachStatusPageHostnameBody,
) -> Error | StatusPage | None:
    """Claim the customer's own address for the page (e.g. status.theirsite.com).

     Records a CLAIM on the address and returns the TXT record that proves you control it, in
    `hostname_claim.records`. ⛔⛔ Nothing reaches the edge and no certificate is requested yet
    (STATUSHOST): publish the TXT record in the address's own DNS zone, then call `/verify`. Only a
    proven claim is registered at the edge, which then hands back the CNAME to publish in
    `hostname_records`. This is what stops another account taking over an address whose old CNAME still
    points at us. Claiming the same address again keeps its token; a claim never proven is forgotten
    after 30 days, and a proven one is attached by the hourly sweep even if you never press verify. An
    own address is a monthly edge charge, so it needs an account in good standing (`403` for a suspended
    one); the page stays at its fallback address either way.

    Args:
        page_id (UUID):
        body (AttachStatusPageHostnameBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StatusPage
    """

    return sync_detailed(
        page_id=page_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    page_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AttachStatusPageHostnameBody,
) -> Response[Error | StatusPage]:
    """Claim the customer's own address for the page (e.g. status.theirsite.com).

     Records a CLAIM on the address and returns the TXT record that proves you control it, in
    `hostname_claim.records`. ⛔⛔ Nothing reaches the edge and no certificate is requested yet
    (STATUSHOST): publish the TXT record in the address's own DNS zone, then call `/verify`. Only a
    proven claim is registered at the edge, which then hands back the CNAME to publish in
    `hostname_records`. This is what stops another account taking over an address whose old CNAME still
    points at us. Claiming the same address again keeps its token; a claim never proven is forgotten
    after 30 days, and a proven one is attached by the hourly sweep even if you never press verify. An
    own address is a monthly edge charge, so it needs an account in good standing (`403` for a suspended
    one); the page stays at its fallback address either way.

    Args:
        page_id (UUID):
        body (AttachStatusPageHostnameBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StatusPage]
    """

    kwargs = _get_kwargs(
        page_id=page_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    page_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AttachStatusPageHostnameBody,
) -> Error | StatusPage | None:
    """Claim the customer's own address for the page (e.g. status.theirsite.com).

     Records a CLAIM on the address and returns the TXT record that proves you control it, in
    `hostname_claim.records`. ⛔⛔ Nothing reaches the edge and no certificate is requested yet
    (STATUSHOST): publish the TXT record in the address's own DNS zone, then call `/verify`. Only a
    proven claim is registered at the edge, which then hands back the CNAME to publish in
    `hostname_records`. This is what stops another account taking over an address whose old CNAME still
    points at us. Claiming the same address again keeps its token; a claim never proven is forgotten
    after 30 days, and a proven one is attached by the hourly sweep even if you never press verify. An
    own address is a monthly edge charge, so it needs an account in good standing (`403` for a suspended
    one); the page stays at its fallback address either way.

    Args:
        page_id (UUID):
        body (AttachStatusPageHostnameBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StatusPage
    """

    return (
        await asyncio_detailed(
            page_id=page_id,
            client=client,
            body=body,
        )
    ).parsed
