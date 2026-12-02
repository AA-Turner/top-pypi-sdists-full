from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.holder_verification_staff_page import HolderVerificationStaffPage
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    state: str | Unset = "open",
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["state"] = state

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/holder-verifications",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | HolderVerificationStaffPage | None:
    if response.status_code == 200:
        response_200 = HolderVerificationStaffPage.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | HolderVerificationStaffPage]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    state: str | Unset = "open",
) -> Response[Error | HolderVerificationStaffPage]:
    """The nic.at holder-verification review queue (staff).

     Every case, soonest deadline first, with its documents, links, the steps its deadline workflow has
    run and the ones still planned. `state=open` (default) is every case still running, including
    `pending_confirmation` ones detected by the Openprovider poll or a forwarded registrar notice that
    the customer has not been told about yet. `document_key_configured` says whether uploads can be
    accepted on this deployment. Requires `platform.holder_verification.review` through a staff org.

    Args:
        state (str | Unset):  Default: 'open'.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | HolderVerificationStaffPage]
    """

    kwargs = _get_kwargs(
        state=state,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    state: str | Unset = "open",
) -> Error | HolderVerificationStaffPage | None:
    """The nic.at holder-verification review queue (staff).

     Every case, soonest deadline first, with its documents, links, the steps its deadline workflow has
    run and the ones still planned. `state=open` (default) is every case still running, including
    `pending_confirmation` ones detected by the Openprovider poll or a forwarded registrar notice that
    the customer has not been told about yet. `document_key_configured` says whether uploads can be
    accepted on this deployment. Requires `platform.holder_verification.review` through a staff org.

    Args:
        state (str | Unset):  Default: 'open'.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | HolderVerificationStaffPage
    """

    return sync_detailed(
        client=client,
        state=state,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    state: str | Unset = "open",
) -> Response[Error | HolderVerificationStaffPage]:
    """The nic.at holder-verification review queue (staff).

     Every case, soonest deadline first, with its documents, links, the steps its deadline workflow has
    run and the ones still planned. `state=open` (default) is every case still running, including
    `pending_confirmation` ones detected by the Openprovider poll or a forwarded registrar notice that
    the customer has not been told about yet. `document_key_configured` says whether uploads can be
    accepted on this deployment. Requires `platform.holder_verification.review` through a staff org.

    Args:
        state (str | Unset):  Default: 'open'.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | HolderVerificationStaffPage]
    """

    kwargs = _get_kwargs(
        state=state,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    state: str | Unset = "open",
) -> Error | HolderVerificationStaffPage | None:
    """The nic.at holder-verification review queue (staff).

     Every case, soonest deadline first, with its documents, links, the steps its deadline workflow has
    run and the ones still planned. `state=open` (default) is every case still running, including
    `pending_confirmation` ones detected by the Openprovider poll or a forwarded registrar notice that
    the customer has not been told about yet. `document_key_configured` says whether uploads can be
    accepted on this deployment. Requires `platform.holder_verification.review` through a staff org.

    Args:
        state (str | Unset):  Default: 'open'.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | HolderVerificationStaffPage
    """

    return (
        await asyncio_detailed(
            client=client,
            state=state,
        )
    ).parsed
