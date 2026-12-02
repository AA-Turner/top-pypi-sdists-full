from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_maker_publication_envelope import SiteMakerPublicationEnvelope
from ...types import Response


def _get_kwargs(
    publication_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ai/site-publications/{publication_id}".format(
            publication_id=quote(str(publication_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteMakerPublicationEnvelope | None:
    if response.status_code == 200:
        response_200 = SiteMakerPublicationEnvelope.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteMakerPublicationEnvelope]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    publication_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteMakerPublicationEnvelope]:
    """How far a publication has got.

     `step` is the stage currently running and `steps` is the full ordered list, so a client renders
    progress without hardcoding the workflow's shape.

    `status` `held` is neither success nor failure: the generated files are safe in the repository and
    nothing on the site was overwritten, because the destination held files we did not put there. The
    customer chooses which version wins on the site's sync screen. Do not retry a `held` publication
    automatically.

    Requires `sites.view`.

    Args:
        publication_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteMakerPublicationEnvelope]
    """

    kwargs = _get_kwargs(
        publication_id=publication_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    publication_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteMakerPublicationEnvelope | None:
    """How far a publication has got.

     `step` is the stage currently running and `steps` is the full ordered list, so a client renders
    progress without hardcoding the workflow's shape.

    `status` `held` is neither success nor failure: the generated files are safe in the repository and
    nothing on the site was overwritten, because the destination held files we did not put there. The
    customer chooses which version wins on the site's sync screen. Do not retry a `held` publication
    automatically.

    Requires `sites.view`.

    Args:
        publication_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteMakerPublicationEnvelope
    """

    return sync_detailed(
        publication_id=publication_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    publication_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteMakerPublicationEnvelope]:
    """How far a publication has got.

     `step` is the stage currently running and `steps` is the full ordered list, so a client renders
    progress without hardcoding the workflow's shape.

    `status` `held` is neither success nor failure: the generated files are safe in the repository and
    nothing on the site was overwritten, because the destination held files we did not put there. The
    customer chooses which version wins on the site's sync screen. Do not retry a `held` publication
    automatically.

    Requires `sites.view`.

    Args:
        publication_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteMakerPublicationEnvelope]
    """

    kwargs = _get_kwargs(
        publication_id=publication_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    publication_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteMakerPublicationEnvelope | None:
    """How far a publication has got.

     `step` is the stage currently running and `steps` is the full ordered list, so a client renders
    progress without hardcoding the workflow's shape.

    `status` `held` is neither success nor failure: the generated files are safe in the repository and
    nothing on the site was overwritten, because the destination held files we did not put there. The
    customer chooses which version wins on the site's sync screen. Do not retry a `held` publication
    automatically.

    Requires `sites.view`.

    Args:
        publication_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteMakerPublicationEnvelope
    """

    return (
        await asyncio_detailed(
            publication_id=publication_id,
            client=client,
        )
    ).parsed
