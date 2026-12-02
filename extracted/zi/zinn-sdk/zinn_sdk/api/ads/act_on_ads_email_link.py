from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.act_on_ads_email_link_body import ActOnAdsEmailLinkBody
from ...models.act_on_ads_email_link_preview import ActOnAdsEmailLinkPreview
from ...models.act_on_ads_email_link_response_200 import ActOnAdsEmailLinkResponse200
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: ActOnAdsEmailLinkBody,
    preview: ActOnAdsEmailLinkPreview | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    json_preview: str | Unset = UNSET
    if not isinstance(preview, Unset):
        json_preview = preview.value

    params["preview"] = json_preview

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/email-actions",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ActOnAdsEmailLinkResponse200 | Error | None:
    if response.status_code == 200:
        response_200 = ActOnAdsEmailLinkResponse200.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ActOnAdsEmailLinkResponse200 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ActOnAdsEmailLinkBody,
    preview: ActOnAdsEmailLinkPreview | Unset = UNSET,
) -> Response[ActOnAdsEmailLinkResponse200 | Error]:
    """Act on an e-mailed Approve, Undo or Apply link (signed in).

     Gated on `ads.manage` in the change's organisation. The token is signed and expires (Approve and
    Apply 7 days, Undo 30). `?preview=1` only describes the action. A change's link (`approve` / `undo`)
    answers with `change`; a waste suggestion's one-click Apply from the daily e-mail (za-224: a step's
    suggestion or the off-intent rule's approval, never a budget move) answers with `finding` and runs
    the same path as `actOnAdsFinding`'s `apply`. One click-shield exclusion's Undo from the daily
    e-mail (za-59) answers with `exclusion` and runs the same path as `undoAdsShieldExclusion`. The link
    never signs anyone in.

    Args:
        preview (ActOnAdsEmailLinkPreview | Unset):
        body (ActOnAdsEmailLinkBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ActOnAdsEmailLinkResponse200 | Error]
    """

    kwargs = _get_kwargs(
        body=body,
        preview=preview,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: ActOnAdsEmailLinkBody,
    preview: ActOnAdsEmailLinkPreview | Unset = UNSET,
) -> ActOnAdsEmailLinkResponse200 | Error | None:
    """Act on an e-mailed Approve, Undo or Apply link (signed in).

     Gated on `ads.manage` in the change's organisation. The token is signed and expires (Approve and
    Apply 7 days, Undo 30). `?preview=1` only describes the action. A change's link (`approve` / `undo`)
    answers with `change`; a waste suggestion's one-click Apply from the daily e-mail (za-224: a step's
    suggestion or the off-intent rule's approval, never a budget move) answers with `finding` and runs
    the same path as `actOnAdsFinding`'s `apply`. One click-shield exclusion's Undo from the daily
    e-mail (za-59) answers with `exclusion` and runs the same path as `undoAdsShieldExclusion`. The link
    never signs anyone in.

    Args:
        preview (ActOnAdsEmailLinkPreview | Unset):
        body (ActOnAdsEmailLinkBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ActOnAdsEmailLinkResponse200 | Error
    """

    return sync_detailed(
        client=client,
        body=body,
        preview=preview,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ActOnAdsEmailLinkBody,
    preview: ActOnAdsEmailLinkPreview | Unset = UNSET,
) -> Response[ActOnAdsEmailLinkResponse200 | Error]:
    """Act on an e-mailed Approve, Undo or Apply link (signed in).

     Gated on `ads.manage` in the change's organisation. The token is signed and expires (Approve and
    Apply 7 days, Undo 30). `?preview=1` only describes the action. A change's link (`approve` / `undo`)
    answers with `change`; a waste suggestion's one-click Apply from the daily e-mail (za-224: a step's
    suggestion or the off-intent rule's approval, never a budget move) answers with `finding` and runs
    the same path as `actOnAdsFinding`'s `apply`. One click-shield exclusion's Undo from the daily
    e-mail (za-59) answers with `exclusion` and runs the same path as `undoAdsShieldExclusion`. The link
    never signs anyone in.

    Args:
        preview (ActOnAdsEmailLinkPreview | Unset):
        body (ActOnAdsEmailLinkBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ActOnAdsEmailLinkResponse200 | Error]
    """

    kwargs = _get_kwargs(
        body=body,
        preview=preview,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ActOnAdsEmailLinkBody,
    preview: ActOnAdsEmailLinkPreview | Unset = UNSET,
) -> ActOnAdsEmailLinkResponse200 | Error | None:
    """Act on an e-mailed Approve, Undo or Apply link (signed in).

     Gated on `ads.manage` in the change's organisation. The token is signed and expires (Approve and
    Apply 7 days, Undo 30). `?preview=1` only describes the action. A change's link (`approve` / `undo`)
    answers with `change`; a waste suggestion's one-click Apply from the daily e-mail (za-224: a step's
    suggestion or the off-intent rule's approval, never a budget move) answers with `finding` and runs
    the same path as `actOnAdsFinding`'s `apply`. One click-shield exclusion's Undo from the daily
    e-mail (za-59) answers with `exclusion` and runs the same path as `undoAdsShieldExclusion`. The link
    never signs anyone in.

    Args:
        preview (ActOnAdsEmailLinkPreview | Unset):
        body (ActOnAdsEmailLinkBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ActOnAdsEmailLinkResponse200 | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            preview=preview,
        )
    ).parsed
