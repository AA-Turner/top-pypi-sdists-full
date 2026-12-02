from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.provider_account_assignment_release import ProviderAccountAssignmentRelease
from ...models.release_provider_account_assignment_response_200 import ReleaseProviderAccountAssignmentResponse200
from ...types import Response


def _get_kwargs(
    subject: str,
    *,
    body: ProviderAccountAssignmentRelease,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/admin/provider-accounts/assignments/{subject}".format(
            subject=quote(str(subject), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ReleaseProviderAccountAssignmentResponse200 | None:
    if response.status_code == 200:
        response_200 = ReleaseProviderAccountAssignmentResponse200.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ReleaseProviderAccountAssignmentResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    subject: str,
    *,
    client: AuthenticatedClient | Client,
    body: ProviderAccountAssignmentRelease,
) -> Response[Error | ReleaseProviderAccountAssignmentResponse200]:
    """Unpin a subject from its provider account.

     Releases the placement so the next provision re-runs the balancer — how an account is drained before
    it fills. **It does not migrate anything:** the zone and pull zone stay on the account that will no
    longer appear to hold them, so this is safe for a subject with nothing provisioned yet and harmful
    for a live one, where migrating is the rename cascade's job. The caller must therefore send
    `acknowledge_no_migration: true`.

    Args:
        subject (str):
        body (ProviderAccountAssignmentRelease): The body of a placement release. Both fields are
            required and neither defaults.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ReleaseProviderAccountAssignmentResponse200]
    """

    kwargs = _get_kwargs(
        subject=subject,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    subject: str,
    *,
    client: AuthenticatedClient | Client,
    body: ProviderAccountAssignmentRelease,
) -> Error | ReleaseProviderAccountAssignmentResponse200 | None:
    """Unpin a subject from its provider account.

     Releases the placement so the next provision re-runs the balancer — how an account is drained before
    it fills. **It does not migrate anything:** the zone and pull zone stay on the account that will no
    longer appear to hold them, so this is safe for a subject with nothing provisioned yet and harmful
    for a live one, where migrating is the rename cascade's job. The caller must therefore send
    `acknowledge_no_migration: true`.

    Args:
        subject (str):
        body (ProviderAccountAssignmentRelease): The body of a placement release. Both fields are
            required and neither defaults.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ReleaseProviderAccountAssignmentResponse200
    """

    return sync_detailed(
        subject=subject,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    subject: str,
    *,
    client: AuthenticatedClient | Client,
    body: ProviderAccountAssignmentRelease,
) -> Response[Error | ReleaseProviderAccountAssignmentResponse200]:
    """Unpin a subject from its provider account.

     Releases the placement so the next provision re-runs the balancer — how an account is drained before
    it fills. **It does not migrate anything:** the zone and pull zone stay on the account that will no
    longer appear to hold them, so this is safe for a subject with nothing provisioned yet and harmful
    for a live one, where migrating is the rename cascade's job. The caller must therefore send
    `acknowledge_no_migration: true`.

    Args:
        subject (str):
        body (ProviderAccountAssignmentRelease): The body of a placement release. Both fields are
            required and neither defaults.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ReleaseProviderAccountAssignmentResponse200]
    """

    kwargs = _get_kwargs(
        subject=subject,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    subject: str,
    *,
    client: AuthenticatedClient | Client,
    body: ProviderAccountAssignmentRelease,
) -> Error | ReleaseProviderAccountAssignmentResponse200 | None:
    """Unpin a subject from its provider account.

     Releases the placement so the next provision re-runs the balancer — how an account is drained before
    it fills. **It does not migrate anything:** the zone and pull zone stay on the account that will no
    longer appear to hold them, so this is safe for a subject with nothing provisioned yet and harmful
    for a live one, where migrating is the rename cascade's job. The caller must therefore send
    `acknowledge_no_migration: true`.

    Args:
        subject (str):
        body (ProviderAccountAssignmentRelease): The body of a placement release. Both fields are
            required and neither defaults.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ReleaseProviderAccountAssignmentResponse200
    """

    return (
        await asyncio_detailed(
            subject=subject,
            client=client,
            body=body,
        )
    ).parsed
