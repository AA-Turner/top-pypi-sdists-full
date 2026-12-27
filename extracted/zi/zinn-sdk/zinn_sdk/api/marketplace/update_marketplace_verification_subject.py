from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_verification_subject import MarketplaceVerificationSubject
from ...models.marketplace_verification_subject_update import MarketplaceVerificationSubjectUpdate
from ...types import Response


def _get_kwargs(
    subject_id: UUID,
    *,
    body: MarketplaceVerificationSubjectUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/marketplace/vendor/verification/subjects/{subject_id}".format(
            subject_id=quote(str(subject_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplaceVerificationSubject | None:
    if response.status_code == 200:
        response_200 = MarketplaceVerificationSubject.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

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
) -> Response[Error | MarketplaceVerificationSubject]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    subject_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceVerificationSubjectUpdate,
) -> Response[Error | MarketplaceVerificationSubject]:
    """Correct a person already on a file that is still editable.

     Requires `marketplace.sell` in the seller's organisation. Sets the person's name parts and date of
    birth without removing them, so documents already uploaded against the person are kept. Only the
    keys sent are changed. Refused once the file is in review or approved. ⛔ Exists because an
    individual seller saved without first name, last name and date of birth had no way to add them — one
    person per individual file, and no edit path — and the payout gate demanded all three.

    Args:
        subject_id (UUID):
        body (MarketplaceVerificationSubjectUpdate): Only the keys present are changed.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceVerificationSubject]
    """

    kwargs = _get_kwargs(
        subject_id=subject_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    subject_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceVerificationSubjectUpdate,
) -> Error | MarketplaceVerificationSubject | None:
    """Correct a person already on a file that is still editable.

     Requires `marketplace.sell` in the seller's organisation. Sets the person's name parts and date of
    birth without removing them, so documents already uploaded against the person are kept. Only the
    keys sent are changed. Refused once the file is in review or approved. ⛔ Exists because an
    individual seller saved without first name, last name and date of birth had no way to add them — one
    person per individual file, and no edit path — and the payout gate demanded all three.

    Args:
        subject_id (UUID):
        body (MarketplaceVerificationSubjectUpdate): Only the keys present are changed.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceVerificationSubject
    """

    return sync_detailed(
        subject_id=subject_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    subject_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceVerificationSubjectUpdate,
) -> Response[Error | MarketplaceVerificationSubject]:
    """Correct a person already on a file that is still editable.

     Requires `marketplace.sell` in the seller's organisation. Sets the person's name parts and date of
    birth without removing them, so documents already uploaded against the person are kept. Only the
    keys sent are changed. Refused once the file is in review or approved. ⛔ Exists because an
    individual seller saved without first name, last name and date of birth had no way to add them — one
    person per individual file, and no edit path — and the payout gate demanded all three.

    Args:
        subject_id (UUID):
        body (MarketplaceVerificationSubjectUpdate): Only the keys present are changed.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceVerificationSubject]
    """

    kwargs = _get_kwargs(
        subject_id=subject_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    subject_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceVerificationSubjectUpdate,
) -> Error | MarketplaceVerificationSubject | None:
    """Correct a person already on a file that is still editable.

     Requires `marketplace.sell` in the seller's organisation. Sets the person's name parts and date of
    birth without removing them, so documents already uploaded against the person are kept. Only the
    keys sent are changed. Refused once the file is in review or approved. ⛔ Exists because an
    individual seller saved without first name, last name and date of birth had no way to add them — one
    person per individual file, and no edit path — and the payout gate demanded all three.

    Args:
        subject_id (UUID):
        body (MarketplaceVerificationSubjectUpdate): Only the keys present are changed.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceVerificationSubject
    """

    return (
        await asyncio_detailed(
            subject_id=subject_id,
            client=client,
            body=body,
        )
    ).parsed
