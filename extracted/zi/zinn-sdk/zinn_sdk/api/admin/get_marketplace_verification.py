from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_verification import AdminVerification
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    verification_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/marketplace/verifications/{verification_id}".format(
            verification_id=quote(str(verification_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminVerification | Error | None:
    if response.status_code == 200:
        response_200 = AdminVerification.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdminVerification | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    verification_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminVerification | Error]:
    """One seller's identity file, in full.

     Everything docs/82 §7a's *"see the full verification history"* lists: the people, the documents
    **including the ones that were replaced**, who reviewed what and when, the recorded expiry dates,
    the sanctions result and its date, and every document request.

    ⛔ Superseded documents are in this payload and out of the seller's own. A seller wants what is
    current; a reviewer asked *"what did you hold in March"* needs what was replaced — which is the
    whole reason a re-upload supersedes rather than deletes.

    ⛔ The sanctions block is staff-only and has no equivalent on any seller-facing payload: telling
    someone they are a possible match is tipping-off.

    Args:
        verification_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminVerification | Error]
    """

    kwargs = _get_kwargs(
        verification_id=verification_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    verification_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AdminVerification | Error | None:
    """One seller's identity file, in full.

     Everything docs/82 §7a's *"see the full verification history"* lists: the people, the documents
    **including the ones that were replaced**, who reviewed what and when, the recorded expiry dates,
    the sanctions result and its date, and every document request.

    ⛔ Superseded documents are in this payload and out of the seller's own. A seller wants what is
    current; a reviewer asked *"what did you hold in March"* needs what was replaced — which is the
    whole reason a re-upload supersedes rather than deletes.

    ⛔ The sanctions block is staff-only and has no equivalent on any seller-facing payload: telling
    someone they are a possible match is tipping-off.

    Args:
        verification_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminVerification | Error
    """

    return sync_detailed(
        verification_id=verification_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    verification_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminVerification | Error]:
    """One seller's identity file, in full.

     Everything docs/82 §7a's *"see the full verification history"* lists: the people, the documents
    **including the ones that were replaced**, who reviewed what and when, the recorded expiry dates,
    the sanctions result and its date, and every document request.

    ⛔ Superseded documents are in this payload and out of the seller's own. A seller wants what is
    current; a reviewer asked *"what did you hold in March"* needs what was replaced — which is the
    whole reason a re-upload supersedes rather than deletes.

    ⛔ The sanctions block is staff-only and has no equivalent on any seller-facing payload: telling
    someone they are a possible match is tipping-off.

    Args:
        verification_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminVerification | Error]
    """

    kwargs = _get_kwargs(
        verification_id=verification_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    verification_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AdminVerification | Error | None:
    """One seller's identity file, in full.

     Everything docs/82 §7a's *"see the full verification history"* lists: the people, the documents
    **including the ones that were replaced**, who reviewed what and when, the recorded expiry dates,
    the sanctions result and its date, and every document request.

    ⛔ Superseded documents are in this payload and out of the seller's own. A seller wants what is
    current; a reviewer asked *"what did you hold in March"* needs what was replaced — which is the
    whole reason a re-upload supersedes rather than deletes.

    ⛔ The sanctions block is staff-only and has no equivalent on any seller-facing payload: telling
    someone they are a possible match is tipping-off.

    Args:
        verification_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminVerification | Error
    """

    return (
        await asyncio_detailed(
            verification_id=verification_id,
            client=client,
        )
    ).parsed
