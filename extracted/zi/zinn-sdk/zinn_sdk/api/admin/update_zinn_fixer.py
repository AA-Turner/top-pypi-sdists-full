from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.update_zinn_fixer_body import UpdateZinnFixerBody
from ...models.zinn_fixer import ZinnFixer
from ...types import Response


def _get_kwargs(
    *,
    body: UpdateZinnFixerBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/admin/ops/fixer",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | ZinnFixer | None:
    if response.status_code == 200:
        response_200 = ZinnFixer.from_dict(response.json())

        return response_200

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | ZinnFixer]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: UpdateZinnFixerBody,
) -> Response[Error | ZinnFixer]:
    """Switch the Zinn® fixer on or off, or change one action's authority.

     docs/963. A partial update: `enabled`, and/or `stages` (`{remediation key: stage}`) merged
    over the current ones. An unknown remediation key is refused. Audited
    (`ops.fixer.settings_changed`, before and after). Staff only (`fleet.manage`).

    Args:
        body (UpdateZinnFixerBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ZinnFixer]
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
    body: UpdateZinnFixerBody,
) -> Error | ZinnFixer | None:
    """Switch the Zinn® fixer on or off, or change one action's authority.

     docs/963. A partial update: `enabled`, and/or `stages` (`{remediation key: stage}`) merged
    over the current ones. An unknown remediation key is refused. Audited
    (`ops.fixer.settings_changed`, before and after). Staff only (`fleet.manage`).

    Args:
        body (UpdateZinnFixerBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ZinnFixer
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: UpdateZinnFixerBody,
) -> Response[Error | ZinnFixer]:
    """Switch the Zinn® fixer on or off, or change one action's authority.

     docs/963. A partial update: `enabled`, and/or `stages` (`{remediation key: stage}`) merged
    over the current ones. An unknown remediation key is refused. Audited
    (`ops.fixer.settings_changed`, before and after). Staff only (`fleet.manage`).

    Args:
        body (UpdateZinnFixerBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ZinnFixer]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: UpdateZinnFixerBody,
) -> Error | ZinnFixer | None:
    """Switch the Zinn® fixer on or off, or change one action's authority.

     docs/963. A partial update: `enabled`, and/or `stages` (`{remediation key: stage}`) merged
    over the current ones. An unknown remediation key is refused. Audited
    (`ops.fixer.settings_changed`, before and after). Staff only (`fleet.manage`).

    Args:
        body (UpdateZinnFixerBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ZinnFixer
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
