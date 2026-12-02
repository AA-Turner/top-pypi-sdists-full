from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_lifecycle_sequence import AdminLifecycleSequence
from ...models.admin_lifecycle_sequence_patch import AdminLifecycleSequencePatch
from ...models.error import Error
from ...models.update_admin_lifecycle_sequence_key import UpdateAdminLifecycleSequenceKey
from ...types import Response


def _get_kwargs(
    key: UpdateAdminLifecycleSequenceKey,
    *,
    body: AdminLifecycleSequencePatch,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/admin/lifecycle/sequences/{key}".format(
            key=quote(str(key), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminLifecycleSequence | Error | None:
    if response.status_code == 200:
        response_200 = AdminLifecycleSequence.from_dict(response.json())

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
) -> Response[AdminLifecycleSequence | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    key: UpdateAdminLifecycleSequenceKey,
    *,
    client: AuthenticatedClient | Client,
    body: AdminLifecycleSequencePatch,
) -> Response[AdminLifecycleSequence | Error]:
    """Switch a sequence on or off, set the frequency cap, edit its steps.

     Everything is validated before anything is written, so a refused edit changes nothing. A step's
    delay is hours after the org ENTERED the sequence. `min_gap_hours` is the cross-sequence frequency
    cap — no org receives two lifecycle e-mails closer together. Audit-logged
    (`lifecycle.sequence.update`). Requires staff + `campaigns.manage`.

    Args:
        key (UpdateAdminLifecycleSequenceKey):
        body (AdminLifecycleSequencePatch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminLifecycleSequence | Error]
    """

    kwargs = _get_kwargs(
        key=key,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    key: UpdateAdminLifecycleSequenceKey,
    *,
    client: AuthenticatedClient | Client,
    body: AdminLifecycleSequencePatch,
) -> AdminLifecycleSequence | Error | None:
    """Switch a sequence on or off, set the frequency cap, edit its steps.

     Everything is validated before anything is written, so a refused edit changes nothing. A step's
    delay is hours after the org ENTERED the sequence. `min_gap_hours` is the cross-sequence frequency
    cap — no org receives two lifecycle e-mails closer together. Audit-logged
    (`lifecycle.sequence.update`). Requires staff + `campaigns.manage`.

    Args:
        key (UpdateAdminLifecycleSequenceKey):
        body (AdminLifecycleSequencePatch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminLifecycleSequence | Error
    """

    return sync_detailed(
        key=key,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    key: UpdateAdminLifecycleSequenceKey,
    *,
    client: AuthenticatedClient | Client,
    body: AdminLifecycleSequencePatch,
) -> Response[AdminLifecycleSequence | Error]:
    """Switch a sequence on or off, set the frequency cap, edit its steps.

     Everything is validated before anything is written, so a refused edit changes nothing. A step's
    delay is hours after the org ENTERED the sequence. `min_gap_hours` is the cross-sequence frequency
    cap — no org receives two lifecycle e-mails closer together. Audit-logged
    (`lifecycle.sequence.update`). Requires staff + `campaigns.manage`.

    Args:
        key (UpdateAdminLifecycleSequenceKey):
        body (AdminLifecycleSequencePatch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminLifecycleSequence | Error]
    """

    kwargs = _get_kwargs(
        key=key,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    key: UpdateAdminLifecycleSequenceKey,
    *,
    client: AuthenticatedClient | Client,
    body: AdminLifecycleSequencePatch,
) -> AdminLifecycleSequence | Error | None:
    """Switch a sequence on or off, set the frequency cap, edit its steps.

     Everything is validated before anything is written, so a refused edit changes nothing. A step's
    delay is hours after the org ENTERED the sequence. `min_gap_hours` is the cross-sequence frequency
    cap — no org receives two lifecycle e-mails closer together. Audit-logged
    (`lifecycle.sequence.update`). Requires staff + `campaigns.manage`.

    Args:
        key (UpdateAdminLifecycleSequenceKey):
        body (AdminLifecycleSequencePatch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminLifecycleSequence | Error
    """

    return (
        await asyncio_detailed(
            key=key,
            client=client,
            body=body,
        )
    ).parsed
