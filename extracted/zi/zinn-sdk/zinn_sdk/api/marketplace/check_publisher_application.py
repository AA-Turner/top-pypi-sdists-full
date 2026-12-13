from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.check_publisher_application_body import CheckPublisherApplicationBody
from ...models.error import Error
from ...models.publisher_application_check import PublisherApplicationCheck
from ...types import Response


def _get_kwargs(
    org_id: UUID,
    app_id: UUID,
    *,
    body: CheckPublisherApplicationBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/orgs/{org_id}/publisher-applications/{app_id}/check".format(
            org_id=quote(str(org_id), safe=""),
            app_id=quote(str(app_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PublisherApplicationCheck | None:
    if response.status_code == 200:
        response_200 = PublisherApplicationCheck.from_dict(response.json())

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
) -> Response[Error | PublisherApplicationCheck]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    org_id: UUID,
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CheckPublisherApplicationBody,
) -> Response[Error | PublisherApplicationCheck]:
    """Check a publisher application's ownership proof now.

     Looks the proof up once: `dns_txt` reads the `_domain-verify` TXT record on a public resolver,
    `file` fetches `https://<site>/zinn-publisher-verify.txt` and compares its body with the token.
    `result` is `verified`, `not_found` or `unanswered` (DNS or the site did not answer; never a
    failure). A first success moves the application to `in_review`. Requires `org.update`; audit-logged
    on success (`marketplace.publisher_application.proved`).

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        app_id (UUID):
        body (CheckPublisherApplicationBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PublisherApplicationCheck]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        app_id=app_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    org_id: UUID,
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CheckPublisherApplicationBody,
) -> Error | PublisherApplicationCheck | None:
    """Check a publisher application's ownership proof now.

     Looks the proof up once: `dns_txt` reads the `_domain-verify` TXT record on a public resolver,
    `file` fetches `https://<site>/zinn-publisher-verify.txt` and compares its body with the token.
    `result` is `verified`, `not_found` or `unanswered` (DNS or the site did not answer; never a
    failure). A first success moves the application to `in_review`. Requires `org.update`; audit-logged
    on success (`marketplace.publisher_application.proved`).

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        app_id (UUID):
        body (CheckPublisherApplicationBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PublisherApplicationCheck
    """

    return sync_detailed(
        org_id=org_id,
        app_id=app_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    org_id: UUID,
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CheckPublisherApplicationBody,
) -> Response[Error | PublisherApplicationCheck]:
    """Check a publisher application's ownership proof now.

     Looks the proof up once: `dns_txt` reads the `_domain-verify` TXT record on a public resolver,
    `file` fetches `https://<site>/zinn-publisher-verify.txt` and compares its body with the token.
    `result` is `verified`, `not_found` or `unanswered` (DNS or the site did not answer; never a
    failure). A first success moves the application to `in_review`. Requires `org.update`; audit-logged
    on success (`marketplace.publisher_application.proved`).

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        app_id (UUID):
        body (CheckPublisherApplicationBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PublisherApplicationCheck]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        app_id=app_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    org_id: UUID,
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CheckPublisherApplicationBody,
) -> Error | PublisherApplicationCheck | None:
    """Check a publisher application's ownership proof now.

     Looks the proof up once: `dns_txt` reads the `_domain-verify` TXT record on a public resolver,
    `file` fetches `https://<site>/zinn-publisher-verify.txt` and compares its body with the token.
    `result` is `verified`, `not_found` or `unanswered` (DNS or the site did not answer; never a
    failure). A first success moves the application to `in_review`. Requires `org.update`; audit-logged
    on success (`marketplace.publisher_application.proved`).

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        app_id (UUID):
        body (CheckPublisherApplicationBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PublisherApplicationCheck
    """

    return (
        await asyncio_detailed(
            org_id=org_id,
            app_id=app_id,
            client=client,
            body=body,
        )
    ).parsed
