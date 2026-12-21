from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.container_vulnerabilities import ContainerVulnerabilities
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    app_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/containers/{app_id}/vulnerabilities".format(
            app_id=quote(str(app_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ContainerVulnerabilities | Error | None:
    if response.status_code == 200:
        response_200 = ContainerVulnerabilities.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ContainerVulnerabilities | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ContainerVulnerabilities | Error]:
    """Known CVEs in the image a container app is running.

     Gated on `sites.view`. Read from the cluster's image scanner on each request and never stored: the
    report for the image of the app's CURRENT pods, app container only. Counts cover every severity;
    `findings` lists CRITICAL and HIGH only, fixable first, capped at 50. `scanned=false` means no scan
    of the running image exists yet (a fresh deploy is scanned within minutes) and is never "no
    vulnerabilities". Informational only: a finding never stops or blocks the app. A cluster that cannot
    be reached answers 503. `secrets` lists keys and tokens found in the image's files (kind + file,
    never the value); `secrets_scanned=false` means no secret scan exists yet.

    Args:
        app_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerVulnerabilities | Error]
    """

    kwargs = _get_kwargs(
        app_id=app_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> ContainerVulnerabilities | Error | None:
    """Known CVEs in the image a container app is running.

     Gated on `sites.view`. Read from the cluster's image scanner on each request and never stored: the
    report for the image of the app's CURRENT pods, app container only. Counts cover every severity;
    `findings` lists CRITICAL and HIGH only, fixable first, capped at 50. `scanned=false` means no scan
    of the running image exists yet (a fresh deploy is scanned within minutes) and is never "no
    vulnerabilities". Informational only: a finding never stops or blocks the app. A cluster that cannot
    be reached answers 503. `secrets` lists keys and tokens found in the image's files (kind + file,
    never the value); `secrets_scanned=false` means no secret scan exists yet.

    Args:
        app_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContainerVulnerabilities | Error
    """

    return sync_detailed(
        app_id=app_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ContainerVulnerabilities | Error]:
    """Known CVEs in the image a container app is running.

     Gated on `sites.view`. Read from the cluster's image scanner on each request and never stored: the
    report for the image of the app's CURRENT pods, app container only. Counts cover every severity;
    `findings` lists CRITICAL and HIGH only, fixable first, capped at 50. `scanned=false` means no scan
    of the running image exists yet (a fresh deploy is scanned within minutes) and is never "no
    vulnerabilities". Informational only: a finding never stops or blocks the app. A cluster that cannot
    be reached answers 503. `secrets` lists keys and tokens found in the image's files (kind + file,
    never the value); `secrets_scanned=false` means no secret scan exists yet.

    Args:
        app_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerVulnerabilities | Error]
    """

    kwargs = _get_kwargs(
        app_id=app_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> ContainerVulnerabilities | Error | None:
    """Known CVEs in the image a container app is running.

     Gated on `sites.view`. Read from the cluster's image scanner on each request and never stored: the
    report for the image of the app's CURRENT pods, app container only. Counts cover every severity;
    `findings` lists CRITICAL and HIGH only, fixable first, capped at 50. `scanned=false` means no scan
    of the running image exists yet (a fresh deploy is scanned within minutes) and is never "no
    vulnerabilities". Informational only: a finding never stops or blocks the app. A cluster that cannot
    be reached answers 503. `secrets` lists keys and tokens found in the image's files (kind + file,
    never the value); `secrets_scanned=false` means no secret scan exists yet.

    Args:
        app_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContainerVulnerabilities | Error
    """

    return (
        await asyncio_detailed(
            app_id=app_id,
            client=client,
        )
    ).parsed
