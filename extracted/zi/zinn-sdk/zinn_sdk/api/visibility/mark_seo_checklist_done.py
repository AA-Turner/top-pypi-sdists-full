from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.seo_checklist_item import SeoChecklistItem
from ...types import Response


def _get_kwargs(
    item_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/seo-autopilot/checklist/{item_id}/done".format(
            item_id=quote(str(item_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SeoChecklistItem | None:
    if response.status_code == 200:
        response_200 = SeoChecklistItem.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SeoChecklistItem]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    item_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SeoChecklistItem]:
    """The customer says a to-do is done; we check it live.

     Looks the step up on the public internet (one DNS or HTTP lookup). Found closes the item
    (`verified`); a value that is not there leaves it `open` with the reason in `verify_detail`; a
    lookup that could not be made leaves it `submitted` and never tells the customer they got it wrong.

    Args:
        item_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoChecklistItem]
    """

    kwargs = _get_kwargs(
        item_id=item_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    item_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SeoChecklistItem | None:
    """The customer says a to-do is done; we check it live.

     Looks the step up on the public internet (one DNS or HTTP lookup). Found closes the item
    (`verified`); a value that is not there leaves it `open` with the reason in `verify_detail`; a
    lookup that could not be made leaves it `submitted` and never tells the customer they got it wrong.

    Args:
        item_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoChecklistItem
    """

    return sync_detailed(
        item_id=item_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    item_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SeoChecklistItem]:
    """The customer says a to-do is done; we check it live.

     Looks the step up on the public internet (one DNS or HTTP lookup). Found closes the item
    (`verified`); a value that is not there leaves it `open` with the reason in `verify_detail`; a
    lookup that could not be made leaves it `submitted` and never tells the customer they got it wrong.

    Args:
        item_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoChecklistItem]
    """

    kwargs = _get_kwargs(
        item_id=item_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    item_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SeoChecklistItem | None:
    """The customer says a to-do is done; we check it live.

     Looks the step up on the public internet (one DNS or HTTP lookup). Found closes the item
    (`verified`); a value that is not there leaves it `open` with the reason in `verify_detail`; a
    lookup that could not be made leaves it `submitted` and never tells the customer they got it wrong.

    Args:
        item_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoChecklistItem
    """

    return (
        await asyncio_detailed(
            item_id=item_id,
            client=client,
        )
    ).parsed
