from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_quota_default import AdminQuotaDefault
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: AdminQuotaDefault,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/admin/quota-defaults",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Any | Error | None:
    if response.status_code == 204:
        response_204 = cast(Any, None)
        return response_204

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
    *,
    client: AuthenticatedClient | Client,
    body: AdminQuotaDefault,
) -> Response[Any | Error]:
    """Set what a NEW site on one product line gets.

     ⛔ **This moves NEW sites only.** The value is COPIED onto each site when it is provisioned, so
    editing it here leaves every existing site alone — the owner's ruling of 2026-08-16. To move sites
    that already exist, call `applyQuotaDefaultToExisting`, which is a separate, audited action
    precisely because one form submission that issues a `setquota` **shrink** to every site on a line is
    a decision rather than a save.

    A default of zero is refused: on this estate zero removes the cap entirely rather than setting a
    small one.

    Args:
        body (AdminQuotaDefault):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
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
    body: AdminQuotaDefault,
) -> Any | Error | None:
    """Set what a NEW site on one product line gets.

     ⛔ **This moves NEW sites only.** The value is COPIED onto each site when it is provisioned, so
    editing it here leaves every existing site alone — the owner's ruling of 2026-08-16. To move sites
    that already exist, call `applyQuotaDefaultToExisting`, which is a separate, audited action
    precisely because one form submission that issues a `setquota` **shrink** to every site on a line is
    a decision rather than a save.

    A default of zero is refused: on this estate zero removes the cap entirely rather than setting a
    small one.

    Args:
        body (AdminQuotaDefault):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AdminQuotaDefault,
) -> Response[Any | Error]:
    """Set what a NEW site on one product line gets.

     ⛔ **This moves NEW sites only.** The value is COPIED onto each site when it is provisioned, so
    editing it here leaves every existing site alone — the owner's ruling of 2026-08-16. To move sites
    that already exist, call `applyQuotaDefaultToExisting`, which is a separate, audited action
    precisely because one form submission that issues a `setquota` **shrink** to every site on a line is
    a decision rather than a save.

    A default of zero is refused: on this estate zero removes the cap entirely rather than setting a
    small one.

    Args:
        body (AdminQuotaDefault):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: AdminQuotaDefault,
) -> Any | Error | None:
    """Set what a NEW site on one product line gets.

     ⛔ **This moves NEW sites only.** The value is COPIED onto each site when it is provisioned, so
    editing it here leaves every existing site alone — the owner's ruling of 2026-08-16. To move sites
    that already exist, call `applyQuotaDefaultToExisting`, which is a separate, audited action
    precisely because one form submission that issues a `setquota` **shrink** to every site on a line is
    a decision rather than a save.

    A default of zero is refused: on this estate zero removes the cap entirely rather than setting a
    small one.

    Args:
        body (AdminQuotaDefault):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
