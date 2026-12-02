from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.accept_public_proposal_body import AcceptPublicProposalBody
from ...models.error import Error
from ...models.public_proposal import PublicProposal
from ...types import Response


def _get_kwargs(
    token: str,
    *,
    body: AcceptPublicProposalBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/proposals/{token}/accept".format(
            token=quote(str(token), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | PublicProposal | None:
    if response.status_code == 200:
        response_200 = PublicProposal.from_dict(response.json())

        return response_200

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | PublicProposal]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    token: str,
    *,
    client: AuthenticatedClient | Client,
    body: AcceptPublicProposalBody,
) -> Response[Error | PublicProposal]:
    """Accept the newest revision. Raises its invoice in the same transaction.

     `agree` must be `true` and `name` is the typed acceptance. If the invoice cannot be raised the
    proposal is NOT accepted (`409`). A zero total raises no invoice and opens the project immediately.

    Args:
        token (str):
        body (AcceptPublicProposalBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PublicProposal]
    """

    kwargs = _get_kwargs(
        token=token,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    token: str,
    *,
    client: AuthenticatedClient | Client,
    body: AcceptPublicProposalBody,
) -> Error | PublicProposal | None:
    """Accept the newest revision. Raises its invoice in the same transaction.

     `agree` must be `true` and `name` is the typed acceptance. If the invoice cannot be raised the
    proposal is NOT accepted (`409`). A zero total raises no invoice and opens the project immediately.

    Args:
        token (str):
        body (AcceptPublicProposalBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PublicProposal
    """

    return sync_detailed(
        token=token,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    token: str,
    *,
    client: AuthenticatedClient | Client,
    body: AcceptPublicProposalBody,
) -> Response[Error | PublicProposal]:
    """Accept the newest revision. Raises its invoice in the same transaction.

     `agree` must be `true` and `name` is the typed acceptance. If the invoice cannot be raised the
    proposal is NOT accepted (`409`). A zero total raises no invoice and opens the project immediately.

    Args:
        token (str):
        body (AcceptPublicProposalBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PublicProposal]
    """

    kwargs = _get_kwargs(
        token=token,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    token: str,
    *,
    client: AuthenticatedClient | Client,
    body: AcceptPublicProposalBody,
) -> Error | PublicProposal | None:
    """Accept the newest revision. Raises its invoice in the same transaction.

     `agree` must be `true` and `name` is the typed acceptance. If the invoice cannot be raised the
    proposal is NOT accepted (`409`). A zero total raises no invoice and opens the project immediately.

    Args:
        token (str):
        body (AcceptPublicProposalBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PublicProposal
    """

    return (
        await asyncio_detailed(
            token=token,
            client=client,
            body=body,
        )
    ).parsed
