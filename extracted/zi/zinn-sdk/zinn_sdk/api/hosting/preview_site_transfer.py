from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_transfer_preview import SiteTransferPreview
from ...models.site_transfer_proposal import SiteTransferProposal
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: SiteTransferProposal,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/transfer/preview".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteTransferPreview | None:
    if response.status_code == 200:
        response_200 = SiteTransferPreview.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteTransferPreview]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteTransferProposal,
) -> Response[Error | SiteTransferPreview]:
    """Check whether a site could be transferred to another organization.

     Answers *"would this go through, and what would it take with it"* without writing anything. The
    sender's form calls this before it offers, so arrears and structural problems read as a checklist
    rather than as a failure after the fact.

    ⛔ **`POST` for a read**, deliberately: the proposal has a body (a target organization and a domain
    choice), and putting a UUID in a query string would leave the receiving account's id in access logs
    and `Referer` headers.

    ⛔ **The receiving account's arrears are NOT itemised to the sender.** When the target organization
    is what blocks the transfer, `details` carries a single `target_account` entry saying only that the
    receiving account has an outstanding balance its owner must settle. Itemising it would make this
    endpoint a way to read any organization's financial position by offering it a site. The receiver
    sees every number on their own accept screen, where it is their own data.

    Requires `sites.view` **and** `sites.transfer`. `404` for a site that is not theirs.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteTransferProposal): What a sender is proposing, before they commit to it.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteTransferPreview]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteTransferProposal,
) -> Error | SiteTransferPreview | None:
    """Check whether a site could be transferred to another organization.

     Answers *"would this go through, and what would it take with it"* without writing anything. The
    sender's form calls this before it offers, so arrears and structural problems read as a checklist
    rather than as a failure after the fact.

    ⛔ **`POST` for a read**, deliberately: the proposal has a body (a target organization and a domain
    choice), and putting a UUID in a query string would leave the receiving account's id in access logs
    and `Referer` headers.

    ⛔ **The receiving account's arrears are NOT itemised to the sender.** When the target organization
    is what blocks the transfer, `details` carries a single `target_account` entry saying only that the
    receiving account has an outstanding balance its owner must settle. Itemising it would make this
    endpoint a way to read any organization's financial position by offering it a site. The receiver
    sees every number on their own accept screen, where it is their own data.

    Requires `sites.view` **and** `sites.transfer`. `404` for a site that is not theirs.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteTransferProposal): What a sender is proposing, before they commit to it.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteTransferPreview
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteTransferProposal,
) -> Response[Error | SiteTransferPreview]:
    """Check whether a site could be transferred to another organization.

     Answers *"would this go through, and what would it take with it"* without writing anything. The
    sender's form calls this before it offers, so arrears and structural problems read as a checklist
    rather than as a failure after the fact.

    ⛔ **`POST` for a read**, deliberately: the proposal has a body (a target organization and a domain
    choice), and putting a UUID in a query string would leave the receiving account's id in access logs
    and `Referer` headers.

    ⛔ **The receiving account's arrears are NOT itemised to the sender.** When the target organization
    is what blocks the transfer, `details` carries a single `target_account` entry saying only that the
    receiving account has an outstanding balance its owner must settle. Itemising it would make this
    endpoint a way to read any organization's financial position by offering it a site. The receiver
    sees every number on their own accept screen, where it is their own data.

    Requires `sites.view` **and** `sites.transfer`. `404` for a site that is not theirs.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteTransferProposal): What a sender is proposing, before they commit to it.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteTransferPreview]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteTransferProposal,
) -> Error | SiteTransferPreview | None:
    """Check whether a site could be transferred to another organization.

     Answers *"would this go through, and what would it take with it"* without writing anything. The
    sender's form calls this before it offers, so arrears and structural problems read as a checklist
    rather than as a failure after the fact.

    ⛔ **`POST` for a read**, deliberately: the proposal has a body (a target organization and a domain
    choice), and putting a UUID in a query string would leave the receiving account's id in access logs
    and `Referer` headers.

    ⛔ **The receiving account's arrears are NOT itemised to the sender.** When the target organization
    is what blocks the transfer, `details` carries a single `target_account` entry saying only that the
    receiving account has an outstanding balance its owner must settle. Itemising it would make this
    endpoint a way to read any organization's financial position by offering it a site. The receiver
    sees every number on their own accept screen, where it is their own data.

    Requires `sites.view` **and** `sites.transfer`. `404` for a site that is not theirs.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteTransferProposal): What a sender is proposing, before they commit to it.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteTransferPreview
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
