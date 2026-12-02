from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.mail_deliverability import MailDeliverability
from ...models.mail_deliverability_apply import MailDeliverabilityApply
from ...types import UNSET, Response, Unset


def _get_kwargs(
    mail_service_id: UUID,
    *,
    body: MailDeliverabilityApply | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/mail/services/{mail_service_id}/deliverability".format(
            mail_service_id=quote(str(mail_service_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MailDeliverability | None:
    if response.status_code == 200:
        response_200 = MailDeliverability.from_dict(response.json())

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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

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
) -> Response[Error | MailDeliverability]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    mail_service_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MailDeliverabilityApply | Unset = UNSET,
) -> Response[Error | MailDeliverability]:
    """Publish this domain's mail records.

     Write the correct SPF, DKIM and DMARC records into the domain's zone. ⛔ Refuses with `422` when the
    apex MX is somebody else's - that is not a state to confirm past from this screen, because the
    customer's mail is being delivered today and this button must never be how that stops. When records
    would be **replaced**, answers `409` until `confirm: true` is sent, so a destructive apply is always
    a deliberate second act (the confirm-gated shape #622 forced on DNS). Also `422`, writing nothing,
    when the domain's DNS is managed by an external app (`dns_managed_externally` on the platform
    domain, docs/845 §9). Requires `mail.manage`.

    Args:
        mail_service_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (MailDeliverabilityApply | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailDeliverability]
    """

    kwargs = _get_kwargs(
        mail_service_id=mail_service_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    mail_service_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MailDeliverabilityApply | Unset = UNSET,
) -> Error | MailDeliverability | None:
    """Publish this domain's mail records.

     Write the correct SPF, DKIM and DMARC records into the domain's zone. ⛔ Refuses with `422` when the
    apex MX is somebody else's - that is not a state to confirm past from this screen, because the
    customer's mail is being delivered today and this button must never be how that stops. When records
    would be **replaced**, answers `409` until `confirm: true` is sent, so a destructive apply is always
    a deliberate second act (the confirm-gated shape #622 forced on DNS). Also `422`, writing nothing,
    when the domain's DNS is managed by an external app (`dns_managed_externally` on the platform
    domain, docs/845 §9). Requires `mail.manage`.

    Args:
        mail_service_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (MailDeliverabilityApply | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailDeliverability
    """

    return sync_detailed(
        mail_service_id=mail_service_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    mail_service_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MailDeliverabilityApply | Unset = UNSET,
) -> Response[Error | MailDeliverability]:
    """Publish this domain's mail records.

     Write the correct SPF, DKIM and DMARC records into the domain's zone. ⛔ Refuses with `422` when the
    apex MX is somebody else's - that is not a state to confirm past from this screen, because the
    customer's mail is being delivered today and this button must never be how that stops. When records
    would be **replaced**, answers `409` until `confirm: true` is sent, so a destructive apply is always
    a deliberate second act (the confirm-gated shape #622 forced on DNS). Also `422`, writing nothing,
    when the domain's DNS is managed by an external app (`dns_managed_externally` on the platform
    domain, docs/845 §9). Requires `mail.manage`.

    Args:
        mail_service_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (MailDeliverabilityApply | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailDeliverability]
    """

    kwargs = _get_kwargs(
        mail_service_id=mail_service_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    mail_service_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MailDeliverabilityApply | Unset = UNSET,
) -> Error | MailDeliverability | None:
    """Publish this domain's mail records.

     Write the correct SPF, DKIM and DMARC records into the domain's zone. ⛔ Refuses with `422` when the
    apex MX is somebody else's - that is not a state to confirm past from this screen, because the
    customer's mail is being delivered today and this button must never be how that stops. When records
    would be **replaced**, answers `409` until `confirm: true` is sent, so a destructive apply is always
    a deliberate second act (the confirm-gated shape #622 forced on DNS). Also `422`, writing nothing,
    when the domain's DNS is managed by an external app (`dns_managed_externally` on the platform
    domain, docs/845 §9). Requires `mail.manage`.

    Args:
        mail_service_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (MailDeliverabilityApply | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailDeliverability
    """

    return (
        await asyncio_detailed(
            mail_service_id=mail_service_id,
            client=client,
            body=body,
        )
    ).parsed
