from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_social_inbox_rules_response_200 import ListSocialInboxRulesResponse200
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/social/inbox/rules",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListSocialInboxRulesResponse200 | None:
    if response.status_code == 200:
        response_200 = ListSocialInboxRulesResponse200.from_dict(response.json())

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
) -> Response[Error | ListSocialInboxRulesResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListSocialInboxRulesResponse200]:
    """The workspace's inbox auto-replies (row 26) and whether the plan includes them.

     Each rule answers a NEW inbox message (received after the rule was made, read within 24 hours) whose
    kind and text match, once, as the connected account; one author gets the same rule at most once a
    day per account. `allowed` is false on a plan without the unified inbox (Pro and Agency include it);
    rules stay listed and can be deleted, but do not fire.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListSocialInboxRulesResponse200]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListSocialInboxRulesResponse200 | None:
    """The workspace's inbox auto-replies (row 26) and whether the plan includes them.

     Each rule answers a NEW inbox message (received after the rule was made, read within 24 hours) whose
    kind and text match, once, as the connected account; one author gets the same rule at most once a
    day per account. `allowed` is false on a plan without the unified inbox (Pro and Agency include it);
    rules stay listed and can be deleted, but do not fire.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListSocialInboxRulesResponse200
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListSocialInboxRulesResponse200]:
    """The workspace's inbox auto-replies (row 26) and whether the plan includes them.

     Each rule answers a NEW inbox message (received after the rule was made, read within 24 hours) whose
    kind and text match, once, as the connected account; one author gets the same rule at most once a
    day per account. `allowed` is false on a plan without the unified inbox (Pro and Agency include it);
    rules stay listed and can be deleted, but do not fire.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListSocialInboxRulesResponse200]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListSocialInboxRulesResponse200 | None:
    """The workspace's inbox auto-replies (row 26) and whether the plan includes them.

     Each rule answers a NEW inbox message (received after the rule was made, read within 24 hours) whose
    kind and text match, once, as the connected account; one author gets the same rule at most once a
    day per account. `allowed` is false on a plan without the unified inbox (Pro and Agency include it);
    rules stay listed and can be deleted, but do not fire.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListSocialInboxRulesResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
