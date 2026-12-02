from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.ide_editor_event import IdeEditorEvent
from ...models.ide_editor_event_create import IdeEditorEventCreate
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: IdeEditorEventCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/ide-events".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | IdeEditorEvent | None:
    if response.status_code == 200:
        response_200 = IdeEditorEvent.from_dict(response.json())

        return response_200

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
) -> Response[Error | IdeEditorEvent]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: IdeEditorEventCreate,
) -> Response[Error | IdeEditorEvent]:
    """Record something the customer did in the site's web editor.

     Appends one row to the site's activity log for an action taken in the editor — a file saved, an AI
    suggestion applied, an earlier version restored, a terminal opened. Editing the files of a live
    website is a privileged action and is logged as one.

    The acting person is taken from the **grant**, which the engine signed when the editor was opened,
    and never from the request: the caller runs inside the cage being audited, so anything it claimed
    about identity would be a claim by its own subject. The event name is mapped to a closed set of
    audit actions for the same reason.

    **This records what the editor did.** A customer with a terminal can change their own files without
    it, so it is an accountability trail for actions taken through our tool rather than a filesystem-
    level record. The filesystem-level answer is the site backup.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (IdeEditorEventCreate): One thing the customer did in the web editor.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | IdeEditorEvent]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: IdeEditorEventCreate,
) -> Error | IdeEditorEvent | None:
    """Record something the customer did in the site's web editor.

     Appends one row to the site's activity log for an action taken in the editor — a file saved, an AI
    suggestion applied, an earlier version restored, a terminal opened. Editing the files of a live
    website is a privileged action and is logged as one.

    The acting person is taken from the **grant**, which the engine signed when the editor was opened,
    and never from the request: the caller runs inside the cage being audited, so anything it claimed
    about identity would be a claim by its own subject. The event name is mapped to a closed set of
    audit actions for the same reason.

    **This records what the editor did.** A customer with a terminal can change their own files without
    it, so it is an accountability trail for actions taken through our tool rather than a filesystem-
    level record. The filesystem-level answer is the site backup.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (IdeEditorEventCreate): One thing the customer did in the web editor.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | IdeEditorEvent
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: IdeEditorEventCreate,
) -> Response[Error | IdeEditorEvent]:
    """Record something the customer did in the site's web editor.

     Appends one row to the site's activity log for an action taken in the editor — a file saved, an AI
    suggestion applied, an earlier version restored, a terminal opened. Editing the files of a live
    website is a privileged action and is logged as one.

    The acting person is taken from the **grant**, which the engine signed when the editor was opened,
    and never from the request: the caller runs inside the cage being audited, so anything it claimed
    about identity would be a claim by its own subject. The event name is mapped to a closed set of
    audit actions for the same reason.

    **This records what the editor did.** A customer with a terminal can change their own files without
    it, so it is an accountability trail for actions taken through our tool rather than a filesystem-
    level record. The filesystem-level answer is the site backup.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (IdeEditorEventCreate): One thing the customer did in the web editor.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | IdeEditorEvent]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: IdeEditorEventCreate,
) -> Error | IdeEditorEvent | None:
    """Record something the customer did in the site's web editor.

     Appends one row to the site's activity log for an action taken in the editor — a file saved, an AI
    suggestion applied, an earlier version restored, a terminal opened. Editing the files of a live
    website is a privileged action and is logged as one.

    The acting person is taken from the **grant**, which the engine signed when the editor was opened,
    and never from the request: the caller runs inside the cage being audited, so anything it claimed
    about identity would be a claim by its own subject. The event name is mapped to a closed set of
    audit actions for the same reason.

    **This records what the editor did.** A customer with a terminal can change their own files without
    it, so it is an accountability trail for actions taken through our tool rather than a filesystem-
    level record. The filesystem-level answer is the site backup.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (IdeEditorEventCreate): One thing the customer did in the web editor.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | IdeEditorEvent
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
