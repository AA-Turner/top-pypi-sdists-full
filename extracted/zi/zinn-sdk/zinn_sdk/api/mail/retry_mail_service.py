from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    mail_service_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/mail/services/{mail_service_id}/retry".format(
            mail_service_id=quote(str(mail_service_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Any | Error | None:
    if response.status_code == 200:
        response_200 = cast(Any, None)
        return response_200

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Any | Error]:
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
) -> Response[Any | Error]:
    """Retry a mail service whose setup failed.

     Re-enters the provisioning workflow for a service in `failed`. Setting email up is a multi-step
    operation against two backends — the mail account and the domain's DNS zone — and a failure part-way
    leaves a service that is real, may already hold a paid mailbox package, and is not usable. The
    automatic sweep cannot recover it: that re-drives services still `pending`, never one that failed
    after that point, so before this endpoint the only options were to look at the failure or delete the
    service.

    Safe to call twice. The provisioning workflow id is derived from the service id so a duplicate start
    converges on the run already going, the mail-account step is an ensure, and the DNS step is a
    convergent write. Calling it on a service that is already `pending` or `provisioning` is answered
    with its current state rather than an error — the caller asked for the state it is already in. Any
    other status is `409`. Requires `mail.manage`.

    A `zinn` service under a white-label entitlement with no reseller mail hostnames is `422` with the
    same sentence the records list gives: setting it up again would hand out our hostnames, so the
    refusal is identically true on every call and the caller shows the reason rather than offering
    another retry.

    Args:
        mail_service_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        mail_service_id=mail_service_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    mail_service_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Any | Error | None:
    """Retry a mail service whose setup failed.

     Re-enters the provisioning workflow for a service in `failed`. Setting email up is a multi-step
    operation against two backends — the mail account and the domain's DNS zone — and a failure part-way
    leaves a service that is real, may already hold a paid mailbox package, and is not usable. The
    automatic sweep cannot recover it: that re-drives services still `pending`, never one that failed
    after that point, so before this endpoint the only options were to look at the failure or delete the
    service.

    Safe to call twice. The provisioning workflow id is derived from the service id so a duplicate start
    converges on the run already going, the mail-account step is an ensure, and the DNS step is a
    convergent write. Calling it on a service that is already `pending` or `provisioning` is answered
    with its current state rather than an error — the caller asked for the state it is already in. Any
    other status is `409`. Requires `mail.manage`.

    A `zinn` service under a white-label entitlement with no reseller mail hostnames is `422` with the
    same sentence the records list gives: setting it up again would hand out our hostnames, so the
    refusal is identically true on every call and the caller shows the reason rather than offering
    another retry.

    Args:
        mail_service_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return sync_detailed(
        mail_service_id=mail_service_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    mail_service_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Any | Error]:
    """Retry a mail service whose setup failed.

     Re-enters the provisioning workflow for a service in `failed`. Setting email up is a multi-step
    operation against two backends — the mail account and the domain's DNS zone — and a failure part-way
    leaves a service that is real, may already hold a paid mailbox package, and is not usable. The
    automatic sweep cannot recover it: that re-drives services still `pending`, never one that failed
    after that point, so before this endpoint the only options were to look at the failure or delete the
    service.

    Safe to call twice. The provisioning workflow id is derived from the service id so a duplicate start
    converges on the run already going, the mail-account step is an ensure, and the DNS step is a
    convergent write. Calling it on a service that is already `pending` or `provisioning` is answered
    with its current state rather than an error — the caller asked for the state it is already in. Any
    other status is `409`. Requires `mail.manage`.

    A `zinn` service under a white-label entitlement with no reseller mail hostnames is `422` with the
    same sentence the records list gives: setting it up again would hand out our hostnames, so the
    refusal is identically true on every call and the caller shows the reason rather than offering
    another retry.

    Args:
        mail_service_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        mail_service_id=mail_service_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    mail_service_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Any | Error | None:
    """Retry a mail service whose setup failed.

     Re-enters the provisioning workflow for a service in `failed`. Setting email up is a multi-step
    operation against two backends — the mail account and the domain's DNS zone — and a failure part-way
    leaves a service that is real, may already hold a paid mailbox package, and is not usable. The
    automatic sweep cannot recover it: that re-drives services still `pending`, never one that failed
    after that point, so before this endpoint the only options were to look at the failure or delete the
    service.

    Safe to call twice. The provisioning workflow id is derived from the service id so a duplicate start
    converges on the run already going, the mail-account step is an ensure, and the DNS step is a
    convergent write. Calling it on a service that is already `pending` or `provisioning` is answered
    with its current state rather than an error — the caller asked for the state it is already in. Any
    other status is `409`. Requires `mail.manage`.

    A `zinn` service under a white-label entitlement with no reseller mail hostnames is `422` with the
    same sentence the records list gives: setting it up again would hand out our hostnames, so the
    refusal is identically true on every call and the caller shows the reason rather than offering
    another retry.

    Args:
        mail_service_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return (
        await asyncio_detailed(
            mail_service_id=mail_service_id,
            client=client,
        )
    ).parsed
