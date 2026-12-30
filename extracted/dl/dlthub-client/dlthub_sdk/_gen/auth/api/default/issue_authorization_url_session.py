# Python internals
from http import HTTPStatus
from typing import Any

# Other libraries
import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error_response import ErrorResponse
from ...models.issue_authorization_url_session_request import (
    IssueAuthorizationUrlSessionRequest,
)
from ...models.issue_authorization_url_session_response import (
    IssueAuthorizationUrlSessionResponse,
)
from ...types import Response


def _get_kwargs(
    *,
    body: IssueAuthorizationUrlSessionRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/auth/v1/sessions/-issue-authorization-url",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ErrorResponse | IssueAuthorizationUrlSessionResponse | None:
    if response.status_code == 200:
        response_200 = IssueAuthorizationUrlSessionResponse.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = ErrorResponse.from_dict(response.json())

        return response_400

    if response.status_code == 500:
        response_500 = ErrorResponse.from_dict(response.json())

        return response_500

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ErrorResponse | IssueAuthorizationUrlSessionResponse]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: IssueAuthorizationUrlSessionRequest,
) -> Response[ErrorResponse | IssueAuthorizationUrlSessionResponse]:
    """IssueAuthorizationUrlSession

    Args:
        body (IssueAuthorizationUrlSessionRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ErrorResponse | IssueAuthorizationUrlSessionResponse]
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
    body: IssueAuthorizationUrlSessionRequest,
) -> ErrorResponse | IssueAuthorizationUrlSessionResponse | None:
    """IssueAuthorizationUrlSession

    Args:
        body (IssueAuthorizationUrlSessionRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ErrorResponse | IssueAuthorizationUrlSessionResponse
    """
    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: IssueAuthorizationUrlSessionRequest,
) -> Response[ErrorResponse | IssueAuthorizationUrlSessionResponse]:
    """IssueAuthorizationUrlSession

    Args:
        body (IssueAuthorizationUrlSessionRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ErrorResponse | IssueAuthorizationUrlSessionResponse]
    """
    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: IssueAuthorizationUrlSessionRequest,
) -> ErrorResponse | IssueAuthorizationUrlSessionResponse | None:
    """IssueAuthorizationUrlSession

    Args:
        body (IssueAuthorizationUrlSessionRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ErrorResponse | IssueAuthorizationUrlSessionResponse
    """
    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
