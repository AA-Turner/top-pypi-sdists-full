from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.email_marketing_cold_sequence import EmailMarketingColdSequence
from ...models.email_marketing_cold_steps import EmailMarketingColdSteps
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    sequence_id: UUID,
    *,
    body: EmailMarketingColdSteps,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/email-marketing/cold/sequences/{sequence_id}/steps".format(
            sequence_id=quote(str(sequence_id), safe=""),
        ),
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> EmailMarketingColdSequence | Error | None:
    if response.status_code == 200:
        response_200 = EmailMarketingColdSequence.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[EmailMarketingColdSequence | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    sequence_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingColdSteps,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingColdSequence | Error]:
    """Replace the whole step list (1-10 steps, 1-5 variants each).

     Gated on `email_marketing.manage`. Only while `draft` or `paused` (`409` otherwise). A step with
    `channel: sms` is a text message (`403` while the account cannot send texts). The first step needs a
    subject; later steps with no subject reply in the same thread. Merge fields: `{{first_name}}`,
    `{{last_name}}`, `{{company}}`, `{{title}}`, `{{domain}}`, `{{sender_name}}` and
    `{{sender_first_name}}` (the sending mailbox's display name, so one copy signs as whichever box
    sends it) and any imported column.

    Args:
        sequence_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingColdSteps):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingColdSequence | Error]
    """

    kwargs = _get_kwargs(
        sequence_id=sequence_id,
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    sequence_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingColdSteps,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingColdSequence | Error | None:
    """Replace the whole step list (1-10 steps, 1-5 variants each).

     Gated on `email_marketing.manage`. Only while `draft` or `paused` (`409` otherwise). A step with
    `channel: sms` is a text message (`403` while the account cannot send texts). The first step needs a
    subject; later steps with no subject reply in the same thread. Merge fields: `{{first_name}}`,
    `{{last_name}}`, `{{company}}`, `{{title}}`, `{{domain}}`, `{{sender_name}}` and
    `{{sender_first_name}}` (the sending mailbox's display name, so one copy signs as whichever box
    sends it) and any imported column.

    Args:
        sequence_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingColdSteps):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingColdSequence | Error
    """

    return sync_detailed(
        sequence_id=sequence_id,
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    sequence_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingColdSteps,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingColdSequence | Error]:
    """Replace the whole step list (1-10 steps, 1-5 variants each).

     Gated on `email_marketing.manage`. Only while `draft` or `paused` (`409` otherwise). A step with
    `channel: sms` is a text message (`403` while the account cannot send texts). The first step needs a
    subject; later steps with no subject reply in the same thread. Merge fields: `{{first_name}}`,
    `{{last_name}}`, `{{company}}`, `{{title}}`, `{{domain}}`, `{{sender_name}}` and
    `{{sender_first_name}}` (the sending mailbox's display name, so one copy signs as whichever box
    sends it) and any imported column.

    Args:
        sequence_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingColdSteps):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingColdSequence | Error]
    """

    kwargs = _get_kwargs(
        sequence_id=sequence_id,
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    sequence_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingColdSteps,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingColdSequence | Error | None:
    """Replace the whole step list (1-10 steps, 1-5 variants each).

     Gated on `email_marketing.manage`. Only while `draft` or `paused` (`409` otherwise). A step with
    `channel: sms` is a text message (`403` while the account cannot send texts). The first step needs a
    subject; later steps with no subject reply in the same thread. Merge fields: `{{first_name}}`,
    `{{last_name}}`, `{{company}}`, `{{title}}`, `{{domain}}`, `{{sender_name}}` and
    `{{sender_first_name}}` (the sending mailbox's display name, so one copy signs as whichever box
    sends it) and any imported column.

    Args:
        sequence_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingColdSteps):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingColdSequence | Error
    """

    return (
        await asyncio_detailed(
            sequence_id=sequence_id,
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
