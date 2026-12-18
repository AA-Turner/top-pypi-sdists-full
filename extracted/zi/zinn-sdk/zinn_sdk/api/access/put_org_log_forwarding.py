from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.org_log_forwarding_input import OrgLogForwardingInput
from ...models.org_log_forwarding_saved import OrgLogForwardingSaved
from ...types import Response


def _get_kwargs(
    org_id: UUID,
    *,
    body: OrgLogForwardingInput,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/orgs/{org_id}/log-forwarding".format(
            org_id=quote(str(org_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | OrgLogForwardingSaved | None:
    if response.status_code == 200:
        response_200 = OrgLogForwardingSaved.from_dict(response.json())

        return response_200

    if response.status_code == 201:
        response_201 = OrgLogForwardingSaved.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 402:
        response_402 = Error.from_dict(response.json())

        return response_402

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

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
) -> Response[Error | OrgLogForwardingSaved]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: OrgLogForwardingInput,
) -> Response[Error | OrgLogForwardingSaved]:
    """Turn on, change or pause audit-log forwarding to an HTTPS endpoint.

     Every minute the org's new audit-log entries (exactly what the Activity screen shows) are POSTed to
    `url` as signed JSON batches (`X-Zinn-Signature` = sha256 HMAC over `<X-Zinn-Timestamp>.<body>`,
    event `audit.batch`). The signing key is returned ONCE, in `signing_secret`, when it is created
    (first save) or rotated (`rotate_secret: true`). A new forwarding starts from now, not the whole
    history. Delivery resumes in order after an outage of the endpoint. Requires `org.update`; audit-
    logged (`org.log_forwarding.created` / `.updated` / `.key_rotated`).

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (OrgLogForwardingInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OrgLogForwardingSaved]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: OrgLogForwardingInput,
) -> Error | OrgLogForwardingSaved | None:
    """Turn on, change or pause audit-log forwarding to an HTTPS endpoint.

     Every minute the org's new audit-log entries (exactly what the Activity screen shows) are POSTed to
    `url` as signed JSON batches (`X-Zinn-Signature` = sha256 HMAC over `<X-Zinn-Timestamp>.<body>`,
    event `audit.batch`). The signing key is returned ONCE, in `signing_secret`, when it is created
    (first save) or rotated (`rotate_secret: true`). A new forwarding starts from now, not the whole
    history. Delivery resumes in order after an outage of the endpoint. Requires `org.update`; audit-
    logged (`org.log_forwarding.created` / `.updated` / `.key_rotated`).

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (OrgLogForwardingInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OrgLogForwardingSaved
    """

    return sync_detailed(
        org_id=org_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: OrgLogForwardingInput,
) -> Response[Error | OrgLogForwardingSaved]:
    """Turn on, change or pause audit-log forwarding to an HTTPS endpoint.

     Every minute the org's new audit-log entries (exactly what the Activity screen shows) are POSTed to
    `url` as signed JSON batches (`X-Zinn-Signature` = sha256 HMAC over `<X-Zinn-Timestamp>.<body>`,
    event `audit.batch`). The signing key is returned ONCE, in `signing_secret`, when it is created
    (first save) or rotated (`rotate_secret: true`). A new forwarding starts from now, not the whole
    history. Delivery resumes in order after an outage of the endpoint. Requires `org.update`; audit-
    logged (`org.log_forwarding.created` / `.updated` / `.key_rotated`).

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (OrgLogForwardingInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OrgLogForwardingSaved]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: OrgLogForwardingInput,
) -> Error | OrgLogForwardingSaved | None:
    """Turn on, change or pause audit-log forwarding to an HTTPS endpoint.

     Every minute the org's new audit-log entries (exactly what the Activity screen shows) are POSTed to
    `url` as signed JSON batches (`X-Zinn-Signature` = sha256 HMAC over `<X-Zinn-Timestamp>.<body>`,
    event `audit.batch`). The signing key is returned ONCE, in `signing_secret`, when it is created
    (first save) or rotated (`rotate_secret: true`). A new forwarding starts from now, not the whole
    history. Delivery resumes in order after an outage of the endpoint. Requires `org.update`; audit-
    logged (`org.log_forwarding.created` / `.updated` / `.key_rotated`).

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (OrgLogForwardingInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OrgLogForwardingSaved
    """

    return (
        await asyncio_detailed(
            org_id=org_id,
            client=client,
            body=body,
        )
    ).parsed
