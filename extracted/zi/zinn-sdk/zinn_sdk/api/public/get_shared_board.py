from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.shared_board import SharedBoard
from ...models.shared_board_expired import SharedBoardExpired
from ...types import Response


def _get_kwargs(
    share_token: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/public/boards/shared/{share_token}".format(
            share_token=quote(str(share_token), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SharedBoard | SharedBoardExpired | None:
    if response.status_code == 200:
        response_200 = SharedBoard.from_dict(response.json())

        return response_200

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 410:
        response_410 = SharedBoardExpired.from_dict(response.json())

        return response_410

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SharedBoard | SharedBoardExpired]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    share_token: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SharedBoard | SharedBoardExpired]:
    """Open a board someone shared with you. No account needed.

     **Unauthenticated.** The token in the path is the whole authorisation: whoever holds it holds the
    grant, which is what makes the link pasteable into a channel we do not control.

    What comes back is the **client projection** — the same field-listed view the agency's client gets
    in their own console, and literally the same code path. Anything the agency marked internal is
    excluded at the queryset, not in the UI.

    ⭐ `sign_in` names the brand whose board this is, resolved by walking **up** the organisation tree,
    so a reseller's client is sent to the reseller's branded login and never to ours. `requires_account`
    answers "must I register?" as data, so a client never has to work out the rule from the role name.

    Args:
        share_token (str):  Example: zbi_hV3n2QpR8sT1uV4wX7yZ0aB3cD6eF9gH2iJ5kL8mN1o.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SharedBoard | SharedBoardExpired]
    """

    kwargs = _get_kwargs(
        share_token=share_token,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    share_token: str,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SharedBoard | SharedBoardExpired | None:
    """Open a board someone shared with you. No account needed.

     **Unauthenticated.** The token in the path is the whole authorisation: whoever holds it holds the
    grant, which is what makes the link pasteable into a channel we do not control.

    What comes back is the **client projection** — the same field-listed view the agency's client gets
    in their own console, and literally the same code path. Anything the agency marked internal is
    excluded at the queryset, not in the UI.

    ⭐ `sign_in` names the brand whose board this is, resolved by walking **up** the organisation tree,
    so a reseller's client is sent to the reseller's branded login and never to ours. `requires_account`
    answers "must I register?" as data, so a client never has to work out the rule from the role name.

    Args:
        share_token (str):  Example: zbi_hV3n2QpR8sT1uV4wX7yZ0aB3cD6eF9gH2iJ5kL8mN1o.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SharedBoard | SharedBoardExpired
    """

    return sync_detailed(
        share_token=share_token,
        client=client,
    ).parsed


async def asyncio_detailed(
    share_token: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SharedBoard | SharedBoardExpired]:
    """Open a board someone shared with you. No account needed.

     **Unauthenticated.** The token in the path is the whole authorisation: whoever holds it holds the
    grant, which is what makes the link pasteable into a channel we do not control.

    What comes back is the **client projection** — the same field-listed view the agency's client gets
    in their own console, and literally the same code path. Anything the agency marked internal is
    excluded at the queryset, not in the UI.

    ⭐ `sign_in` names the brand whose board this is, resolved by walking **up** the organisation tree,
    so a reseller's client is sent to the reseller's branded login and never to ours. `requires_account`
    answers "must I register?" as data, so a client never has to work out the rule from the role name.

    Args:
        share_token (str):  Example: zbi_hV3n2QpR8sT1uV4wX7yZ0aB3cD6eF9gH2iJ5kL8mN1o.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SharedBoard | SharedBoardExpired]
    """

    kwargs = _get_kwargs(
        share_token=share_token,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    share_token: str,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SharedBoard | SharedBoardExpired | None:
    """Open a board someone shared with you. No account needed.

     **Unauthenticated.** The token in the path is the whole authorisation: whoever holds it holds the
    grant, which is what makes the link pasteable into a channel we do not control.

    What comes back is the **client projection** — the same field-listed view the agency's client gets
    in their own console, and literally the same code path. Anything the agency marked internal is
    excluded at the queryset, not in the UI.

    ⭐ `sign_in` names the brand whose board this is, resolved by walking **up** the organisation tree,
    so a reseller's client is sent to the reseller's branded login and never to ours. `requires_account`
    answers "must I register?" as data, so a client never has to work out the rule from the role name.

    Args:
        share_token (str):  Example: zbi_hV3n2QpR8sT1uV4wX7yZ0aB3cD6eF9gH2iJ5kL8mN1o.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SharedBoard | SharedBoardExpired
    """

    return (
        await asyncio_detailed(
            share_token=share_token,
            client=client,
        )
    ).parsed
