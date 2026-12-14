from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.start_my_email_change_body import StartMyEmailChangeBody
from ...models.start_my_email_change_response_202 import StartMyEmailChangeResponse202
from ...types import Response


def _get_kwargs(
    *,
    body: StartMyEmailChangeBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/me/email/change",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | StartMyEmailChangeResponse202 | None:
    if response.status_code == 202:
        response_202 = StartMyEmailChangeResponse202.from_dict(response.json())

        return response_202

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
) -> Response[Error | StartMyEmailChangeResponse202]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: StartMyEmailChangeBody,
) -> Response[Error | StartMyEmailChangeResponse202]:
    """Mail a confirmation code to a new address for this person's account.

     Checks the new address (well-formed, not reserved, not another account's, not itself undeliverable),
    then mails a six-digit code to it — only to it — and returns a signed `ticket` for the confirm step.
    Nothing changes until the code comes back. Five new addresses per person per hour; a re-send to the
    same address (up to three) does not spend one. When the current address was never confirmed (a typo
    at sign-up) no code goes to it and `old_code_required` is false.

    Args:
        body (StartMyEmailChangeBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StartMyEmailChangeResponse202]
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
    body: StartMyEmailChangeBody,
) -> Error | StartMyEmailChangeResponse202 | None:
    """Mail a confirmation code to a new address for this person's account.

     Checks the new address (well-formed, not reserved, not another account's, not itself undeliverable),
    then mails a six-digit code to it — only to it — and returns a signed `ticket` for the confirm step.
    Nothing changes until the code comes back. Five new addresses per person per hour; a re-send to the
    same address (up to three) does not spend one. When the current address was never confirmed (a typo
    at sign-up) no code goes to it and `old_code_required` is false.

    Args:
        body (StartMyEmailChangeBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StartMyEmailChangeResponse202
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: StartMyEmailChangeBody,
) -> Response[Error | StartMyEmailChangeResponse202]:
    """Mail a confirmation code to a new address for this person's account.

     Checks the new address (well-formed, not reserved, not another account's, not itself undeliverable),
    then mails a six-digit code to it — only to it — and returns a signed `ticket` for the confirm step.
    Nothing changes until the code comes back. Five new addresses per person per hour; a re-send to the
    same address (up to three) does not spend one. When the current address was never confirmed (a typo
    at sign-up) no code goes to it and `old_code_required` is false.

    Args:
        body (StartMyEmailChangeBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StartMyEmailChangeResponse202]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: StartMyEmailChangeBody,
) -> Error | StartMyEmailChangeResponse202 | None:
    """Mail a confirmation code to a new address for this person's account.

     Checks the new address (well-formed, not reserved, not another account's, not itself undeliverable),
    then mails a six-digit code to it — only to it — and returns a signed `ticket` for the confirm step.
    Nothing changes until the code comes back. Five new addresses per person per hour; a re-send to the
    same address (up to three) does not spend one. When the current address was never confirmed (a typo
    at sign-up) no code goes to it and `old_code_required` is false.

    Args:
        body (StartMyEmailChangeBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StartMyEmailChangeResponse202
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
