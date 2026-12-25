from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.mail_service import MailService
from ...models.mail_service_create import MailServiceCreate
from ...types import Response


def _get_kwargs(
    *,
    body: MailServiceCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/mail/services",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | MailService | None:
    if response.status_code == 201:
        response_201 = MailService.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | MailService]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: MailServiceCreate,
) -> Response[Error | MailService]:
    """Set email up on a domain.

     Registers the email service and requests its provisioning. Returns `201` with the service `pending`:
    creating the backend account and publishing the mail DNS is a durable Temporal workflow, so poll
    `status` or subscribe to `mail.provisioned` / `mail.provisioning_failed`.

    ⛔ **Provisioning refuses to overwrite existing mail.** If the domain's apex already carries a
    foreign `MX`, or its zone cannot be read at all, the service ends `failed` rather than replacing
    records that are delivering someone's live email. That refusal is not retried — it is a decision
    about the customer's own domain.

    One of OUR domains (`zinndigital.com`, `zinnmx.com`, `pbn.ltd`,... and every name under them) is
    refused for a customer organization with refusal `refusal.site.ownDomain`.

    Requires `mail.manage`. Fails `409` when the domain already has an email service, and `422` when the
    plan does not include mailboxes.

    Args:
        body (MailServiceCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailService]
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
    body: MailServiceCreate,
) -> Error | MailService | None:
    """Set email up on a domain.

     Registers the email service and requests its provisioning. Returns `201` with the service `pending`:
    creating the backend account and publishing the mail DNS is a durable Temporal workflow, so poll
    `status` or subscribe to `mail.provisioned` / `mail.provisioning_failed`.

    ⛔ **Provisioning refuses to overwrite existing mail.** If the domain's apex already carries a
    foreign `MX`, or its zone cannot be read at all, the service ends `failed` rather than replacing
    records that are delivering someone's live email. That refusal is not retried — it is a decision
    about the customer's own domain.

    One of OUR domains (`zinndigital.com`, `zinnmx.com`, `pbn.ltd`,... and every name under them) is
    refused for a customer organization with refusal `refusal.site.ownDomain`.

    Requires `mail.manage`. Fails `409` when the domain already has an email service, and `422` when the
    plan does not include mailboxes.

    Args:
        body (MailServiceCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailService
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: MailServiceCreate,
) -> Response[Error | MailService]:
    """Set email up on a domain.

     Registers the email service and requests its provisioning. Returns `201` with the service `pending`:
    creating the backend account and publishing the mail DNS is a durable Temporal workflow, so poll
    `status` or subscribe to `mail.provisioned` / `mail.provisioning_failed`.

    ⛔ **Provisioning refuses to overwrite existing mail.** If the domain's apex already carries a
    foreign `MX`, or its zone cannot be read at all, the service ends `failed` rather than replacing
    records that are delivering someone's live email. That refusal is not retried — it is a decision
    about the customer's own domain.

    One of OUR domains (`zinndigital.com`, `zinnmx.com`, `pbn.ltd`,... and every name under them) is
    refused for a customer organization with refusal `refusal.site.ownDomain`.

    Requires `mail.manage`. Fails `409` when the domain already has an email service, and `422` when the
    plan does not include mailboxes.

    Args:
        body (MailServiceCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailService]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: MailServiceCreate,
) -> Error | MailService | None:
    """Set email up on a domain.

     Registers the email service and requests its provisioning. Returns `201` with the service `pending`:
    creating the backend account and publishing the mail DNS is a durable Temporal workflow, so poll
    `status` or subscribe to `mail.provisioned` / `mail.provisioning_failed`.

    ⛔ **Provisioning refuses to overwrite existing mail.** If the domain's apex already carries a
    foreign `MX`, or its zone cannot be read at all, the service ends `failed` rather than replacing
    records that are delivering someone's live email. That refusal is not retried — it is a decision
    about the customer's own domain.

    One of OUR domains (`zinndigital.com`, `zinnmx.com`, `pbn.ltd`,... and every name under them) is
    refused for a customer organization with refusal `refusal.site.ownDomain`.

    Requires `mail.manage`. Fails `409` when the domain already has an email service, and `422` when the
    plan does not include mailboxes.

    Args:
        body (MailServiceCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailService
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
