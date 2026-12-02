from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_public_proposal_labels_response_200 import GetPublicProposalLabelsResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    locale: str | Unset = "en",
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["locale"] = locale

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/public/proposal-labels",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetPublicProposalLabelsResponse200 | None:
    if response.status_code == 200:
        response_200 = GetPublicProposalLabelsResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | GetPublicProposalLabelsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = "en",
) -> Response[Error | GetPublicProposalLabelsResponse200]:
    """The proposal page's labels in one language, with no proposal. Unauthenticated.

     For the "this link is not valid" page, which has no proposal to read labels from. Keyed on the URL's
    locale, never on a token, so it confirms nothing about any link.

    Args:
        locale (str | Unset):  Default: 'en'.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetPublicProposalLabelsResponse200]
    """

    kwargs = _get_kwargs(
        locale=locale,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = "en",
) -> Error | GetPublicProposalLabelsResponse200 | None:
    """The proposal page's labels in one language, with no proposal. Unauthenticated.

     For the "this link is not valid" page, which has no proposal to read labels from. Keyed on the URL's
    locale, never on a token, so it confirms nothing about any link.

    Args:
        locale (str | Unset):  Default: 'en'.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetPublicProposalLabelsResponse200
    """

    return sync_detailed(
        client=client,
        locale=locale,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = "en",
) -> Response[Error | GetPublicProposalLabelsResponse200]:
    """The proposal page's labels in one language, with no proposal. Unauthenticated.

     For the "this link is not valid" page, which has no proposal to read labels from. Keyed on the URL's
    locale, never on a token, so it confirms nothing about any link.

    Args:
        locale (str | Unset):  Default: 'en'.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetPublicProposalLabelsResponse200]
    """

    kwargs = _get_kwargs(
        locale=locale,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = "en",
) -> Error | GetPublicProposalLabelsResponse200 | None:
    """The proposal page's labels in one language, with no proposal. Unauthenticated.

     For the "this link is not valid" page, which has no proposal to read labels from. Keyed on the URL's
    locale, never on a token, so it confirms nothing about any link.

    Args:
        locale (str | Unset):  Default: 'en'.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetPublicProposalLabelsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            locale=locale,
        )
    ).parsed
