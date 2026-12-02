from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.ide_assist_models import IdeAssistModels
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/ide-assist/models".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | IdeAssistModels | None:
    if response.status_code == 200:
        response_200 = IdeAssistModels.from_dict(response.json())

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
) -> Response[Error | IdeAssistModels]:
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
) -> Response[Error | IdeAssistModels]:
    """The AI models the site's web editor may use.

     What the editor's model picker offers this organisation, **cheapest first**. The first entry is also
    the one marked `default`: the editor's automatic choice is computed from our published price list
    rather than typed into the code, so a cheaper model becomes the default when it appears and nobody
    has to remember to change it.

    ⛔ **Every model listed carries a real price**, and one we cannot price is not listed. Owner ruling
    2026-09-09, reading this dropdown: *"it says model price unknown - how can they be unknown they are
    public … it can never say unknown!"* The rule this replaced listed unpriced models marked `priced:
    false`, on the reasoning that a BYO-key customer may run anything their account can — a fair
    argument that lost to the measurement, because **33 of 45 verified models were unpriced** and the
    "marked exception" was three quarters of the list. A **stale** price is still offered, with its age:
    a freshness problem must not become an availability problem.

    Authenticated by the same grant as the assistant itself. When the organisation cannot spend at all,
    `models` is empty **and `refusal` says why**: an empty list on its own cannot be told apart from "we
    could not look".

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | IdeAssistModels]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | IdeAssistModels | None:
    """The AI models the site's web editor may use.

     What the editor's model picker offers this organisation, **cheapest first**. The first entry is also
    the one marked `default`: the editor's automatic choice is computed from our published price list
    rather than typed into the code, so a cheaper model becomes the default when it appears and nobody
    has to remember to change it.

    ⛔ **Every model listed carries a real price**, and one we cannot price is not listed. Owner ruling
    2026-09-09, reading this dropdown: *"it says model price unknown - how can they be unknown they are
    public … it can never say unknown!"* The rule this replaced listed unpriced models marked `priced:
    false`, on the reasoning that a BYO-key customer may run anything their account can — a fair
    argument that lost to the measurement, because **33 of 45 verified models were unpriced** and the
    "marked exception" was three quarters of the list. A **stale** price is still offered, with its age:
    a freshness problem must not become an availability problem.

    Authenticated by the same grant as the assistant itself. When the organisation cannot spend at all,
    `models` is empty **and `refusal` says why**: an empty list on its own cannot be told apart from "we
    could not look".

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | IdeAssistModels
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | IdeAssistModels]:
    """The AI models the site's web editor may use.

     What the editor's model picker offers this organisation, **cheapest first**. The first entry is also
    the one marked `default`: the editor's automatic choice is computed from our published price list
    rather than typed into the code, so a cheaper model becomes the default when it appears and nobody
    has to remember to change it.

    ⛔ **Every model listed carries a real price**, and one we cannot price is not listed. Owner ruling
    2026-09-09, reading this dropdown: *"it says model price unknown - how can they be unknown they are
    public … it can never say unknown!"* The rule this replaced listed unpriced models marked `priced:
    false`, on the reasoning that a BYO-key customer may run anything their account can — a fair
    argument that lost to the measurement, because **33 of 45 verified models were unpriced** and the
    "marked exception" was three quarters of the list. A **stale** price is still offered, with its age:
    a freshness problem must not become an availability problem.

    Authenticated by the same grant as the assistant itself. When the organisation cannot spend at all,
    `models` is empty **and `refusal` says why**: an empty list on its own cannot be told apart from "we
    could not look".

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | IdeAssistModels]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | IdeAssistModels | None:
    """The AI models the site's web editor may use.

     What the editor's model picker offers this organisation, **cheapest first**. The first entry is also
    the one marked `default`: the editor's automatic choice is computed from our published price list
    rather than typed into the code, so a cheaper model becomes the default when it appears and nobody
    has to remember to change it.

    ⛔ **Every model listed carries a real price**, and one we cannot price is not listed. Owner ruling
    2026-09-09, reading this dropdown: *"it says model price unknown - how can they be unknown they are
    public … it can never say unknown!"* The rule this replaced listed unpriced models marked `priced:
    false`, on the reasoning that a BYO-key customer may run anything their account can — a fair
    argument that lost to the measurement, because **33 of 45 verified models were unpriced** and the
    "marked exception" was three quarters of the list. A **stale** price is still offered, with its age:
    a freshness problem must not become an availability problem.

    Authenticated by the same grant as the assistant itself. When the organisation cannot spend at all,
    `models` is empty **and `refusal` says why**: an empty list on its own cannot be told apart from "we
    could not look".

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | IdeAssistModels
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
