from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.git_hub_project_field_value import GitHubProjectFieldValue
from ...models.git_hub_project_item import GitHubProjectItem
from ...types import Response


def _get_kwargs(
    link_id: UUID,
    item_id: UUID,
    *,
    body: GitHubProjectFieldValue,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/board-github/links/{link_id}/items/{item_id}/field".format(
            link_id=quote(str(link_id), safe=""),
            item_id=quote(str(item_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GitHubProjectItem | None:
    if response.status_code == 200:
        response_200 = GitHubProjectItem.from_dict(response.json())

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

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | GitHubProjectItem]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    link_id: UUID,
    item_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: GitHubProjectFieldValue,
) -> Response[Error | GitHubProjectItem]:
    """Set or clear one field value on a GitHub Project item.

     `value: null` **clears** the field, through a different GitHub mutation. Sending an empty string
    would set the field *to* the empty string, which a date field refuses and a text field renders as a
    permanent blank chip — a save that looks like it worked.

    Only TEXT, NUMBER, DATE, SINGLE_SELECT and ITERATION are writable; every other type is either
    computed by GitHub or set on the underlying issue. The `writable` flag on each field in the
    connection payload is computed server-side so the UI never keeps its own copy of that list.

    Args:
        link_id (UUID):
        item_id (UUID):
        body (GitHubProjectFieldValue):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GitHubProjectItem]
    """

    kwargs = _get_kwargs(
        link_id=link_id,
        item_id=item_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    link_id: UUID,
    item_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: GitHubProjectFieldValue,
) -> Error | GitHubProjectItem | None:
    """Set or clear one field value on a GitHub Project item.

     `value: null` **clears** the field, through a different GitHub mutation. Sending an empty string
    would set the field *to* the empty string, which a date field refuses and a text field renders as a
    permanent blank chip — a save that looks like it worked.

    Only TEXT, NUMBER, DATE, SINGLE_SELECT and ITERATION are writable; every other type is either
    computed by GitHub or set on the underlying issue. The `writable` flag on each field in the
    connection payload is computed server-side so the UI never keeps its own copy of that list.

    Args:
        link_id (UUID):
        item_id (UUID):
        body (GitHubProjectFieldValue):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GitHubProjectItem
    """

    return sync_detailed(
        link_id=link_id,
        item_id=item_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    link_id: UUID,
    item_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: GitHubProjectFieldValue,
) -> Response[Error | GitHubProjectItem]:
    """Set or clear one field value on a GitHub Project item.

     `value: null` **clears** the field, through a different GitHub mutation. Sending an empty string
    would set the field *to* the empty string, which a date field refuses and a text field renders as a
    permanent blank chip — a save that looks like it worked.

    Only TEXT, NUMBER, DATE, SINGLE_SELECT and ITERATION are writable; every other type is either
    computed by GitHub or set on the underlying issue. The `writable` flag on each field in the
    connection payload is computed server-side so the UI never keeps its own copy of that list.

    Args:
        link_id (UUID):
        item_id (UUID):
        body (GitHubProjectFieldValue):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GitHubProjectItem]
    """

    kwargs = _get_kwargs(
        link_id=link_id,
        item_id=item_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    link_id: UUID,
    item_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: GitHubProjectFieldValue,
) -> Error | GitHubProjectItem | None:
    """Set or clear one field value on a GitHub Project item.

     `value: null` **clears** the field, through a different GitHub mutation. Sending an empty string
    would set the field *to* the empty string, which a date field refuses and a text field renders as a
    permanent blank chip — a save that looks like it worked.

    Only TEXT, NUMBER, DATE, SINGLE_SELECT and ITERATION are writable; every other type is either
    computed by GitHub or set on the underlying issue. The `writable` flag on each field in the
    connection payload is computed server-side so the UI never keeps its own copy of that list.

    Args:
        link_id (UUID):
        item_id (UUID):
        body (GitHubProjectFieldValue):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GitHubProjectItem
    """

    return (
        await asyncio_detailed(
            link_id=link_id,
            item_id=item_id,
            client=client,
            body=body,
        )
    ).parsed
