from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.own_plugin_update_status import OwnPluginUpdateStatus
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/plugin-updates/status",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | OwnPluginUpdateStatus | None:
    if response.status_code == 200:
        response_200 = OwnPluginUpdateStatus.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | OwnPluginUpdateStatus]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | OwnPluginUpdateStatus]:
    """The switches, the halted versions and what each plugin is updated to (staff).

     Requires staff `wpplugins.publish`, or the `wp-release.yml` GitHub Actions OIDC token (read-only; no
    other workflow and no other plugin-updates endpoint). The release's final check (`scripts/wp-
    artefact-parity.py --recorded`) reads `plugins[].current` here and fails when the engine did not
    record the version it just shipped.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OwnPluginUpdateStatus]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | OwnPluginUpdateStatus | None:
    """The switches, the halted versions and what each plugin is updated to (staff).

     Requires staff `wpplugins.publish`, or the `wp-release.yml` GitHub Actions OIDC token (read-only; no
    other workflow and no other plugin-updates endpoint). The release's final check (`scripts/wp-
    artefact-parity.py --recorded`) reads `plugins[].current` here and fails when the engine did not
    record the version it just shipped.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OwnPluginUpdateStatus
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | OwnPluginUpdateStatus]:
    """The switches, the halted versions and what each plugin is updated to (staff).

     Requires staff `wpplugins.publish`, or the `wp-release.yml` GitHub Actions OIDC token (read-only; no
    other workflow and no other plugin-updates endpoint). The release's final check (`scripts/wp-
    artefact-parity.py --recorded`) reads `plugins[].current` here and fails when the engine did not
    record the version it just shipped.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OwnPluginUpdateStatus]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | OwnPluginUpdateStatus | None:
    """The switches, the halted versions and what each plugin is updated to (staff).

     Requires staff `wpplugins.publish`, or the `wp-release.yml` GitHub Actions OIDC token (read-only; no
    other workflow and no other plugin-updates endpoint). The release's final check (`scripts/wp-
    artefact-parity.py --recorded`) reads `plugins[].current` here and fails when the engine did not
    record the version it just shipped.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OwnPluginUpdateStatus
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
