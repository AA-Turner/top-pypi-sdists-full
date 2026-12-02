from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.create_media_offload_uploads_body import CreateMediaOffloadUploadsBody
from ...models.create_media_offload_uploads_response_200 import CreateMediaOffloadUploadsResponse200
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: CreateMediaOffloadUploadsBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/media-offload/uploads",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> CreateMediaOffloadUploadsResponse200 | Error | None:
    if response.status_code == 200:
        response_200 = CreateMediaOffloadUploadsResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[CreateMediaOffloadUploadsResponse200 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    body: CreateMediaOffloadUploadsBody,
) -> Response[CreateMediaOffloadUploadsResponse200 | Error]:
    """Presigned upload URLs for a batch of media files.

     Called by the Zinn® Media Offload plugin with a bearer plugin token. Returns one presigned `PUT` URL
    per key; the plugin then sends the bytes **straight to storage**, so no file ever transits this API
    and no storage credential ever reaches WordPress.

    Up to 100 keys per request. Presigning is local cryptography with no vendor round trip, so a batch
    costs no more than a single key — which is what makes offloading an existing 20,000-file media
    library 200 requests rather than 20,000.

    Every key is joined onto the site's own prefix and validated. A key that tries to climb out of that
    prefix is refused with `422`, never normalised into something plausible.

    An offload writing to **our** storage answers `422` with `code: FEATURE_NOT_INCLUDED` and no URLs
    once the organisation no longer holds a plan that includes object storage — checked on every
    request, because a plugin token outlives the plan that paid for it (D26223). An offload writing to
    the customer's own bucket is unaffected.

    **Hard cap.** When the plan states `object_storage_overage_cap_gb` and the latest complete
    measurement of the organisation's storage on our buckets has reached the allowance plus that cap,
    this answers `422` with `code: STORAGE_CAP_REACHED`, no URLs, and `refusal: {key:
    refusal.objectstorage.storageCapReached, params: {limitGb}}`. Nothing stored is touched: reads and
    deletes continue. An upgrade lifts it at once.

    **Issue-time ledger.** On a capped plan, every URL issued on our storage reserves its stated size,
    and the reservation is held until a complete usage measurement that started after the URL expired
    has counted whatever it uploaded (never released by the clock alone). A batch is refused with the
    same `STORAGE_CAP_REACHED` answer when the last measurement plus every held reservation plus this
    batch would cross the limit; the body then also carries `reasons`: the cap refusal followed by
    `refusal.objectstorage.uploadSpaceFreesAfterCheck` (space held for recent uploads frees after the
    next usage check). Each size is signed into its URL: storage refuses a body of any other length. On
    a capped plan a batch WITHOUT `sizes` (a plugin older than 1.7.0) is always refused, whatever the
    room left, with `code: STORAGE_CAP_REACHED` and `refusal: {key:
    refusal.objectstorage.updatePluginForCap}`, so every URL a capped plan is issued is length-bound.
    Uncapped plans (old plugins included) and a customer's own bucket are unaffected.

    Args:
        body (CreateMediaOffloadUploadsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CreateMediaOffloadUploadsResponse200 | Error]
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
    client: AuthenticatedClient,
    body: CreateMediaOffloadUploadsBody,
) -> CreateMediaOffloadUploadsResponse200 | Error | None:
    """Presigned upload URLs for a batch of media files.

     Called by the Zinn® Media Offload plugin with a bearer plugin token. Returns one presigned `PUT` URL
    per key; the plugin then sends the bytes **straight to storage**, so no file ever transits this API
    and no storage credential ever reaches WordPress.

    Up to 100 keys per request. Presigning is local cryptography with no vendor round trip, so a batch
    costs no more than a single key — which is what makes offloading an existing 20,000-file media
    library 200 requests rather than 20,000.

    Every key is joined onto the site's own prefix and validated. A key that tries to climb out of that
    prefix is refused with `422`, never normalised into something plausible.

    An offload writing to **our** storage answers `422` with `code: FEATURE_NOT_INCLUDED` and no URLs
    once the organisation no longer holds a plan that includes object storage — checked on every
    request, because a plugin token outlives the plan that paid for it (D26223). An offload writing to
    the customer's own bucket is unaffected.

    **Hard cap.** When the plan states `object_storage_overage_cap_gb` and the latest complete
    measurement of the organisation's storage on our buckets has reached the allowance plus that cap,
    this answers `422` with `code: STORAGE_CAP_REACHED`, no URLs, and `refusal: {key:
    refusal.objectstorage.storageCapReached, params: {limitGb}}`. Nothing stored is touched: reads and
    deletes continue. An upgrade lifts it at once.

    **Issue-time ledger.** On a capped plan, every URL issued on our storage reserves its stated size,
    and the reservation is held until a complete usage measurement that started after the URL expired
    has counted whatever it uploaded (never released by the clock alone). A batch is refused with the
    same `STORAGE_CAP_REACHED` answer when the last measurement plus every held reservation plus this
    batch would cross the limit; the body then also carries `reasons`: the cap refusal followed by
    `refusal.objectstorage.uploadSpaceFreesAfterCheck` (space held for recent uploads frees after the
    next usage check). Each size is signed into its URL: storage refuses a body of any other length. On
    a capped plan a batch WITHOUT `sizes` (a plugin older than 1.7.0) is always refused, whatever the
    room left, with `code: STORAGE_CAP_REACHED` and `refusal: {key:
    refusal.objectstorage.updatePluginForCap}`, so every URL a capped plan is issued is length-bound.
    Uncapped plans (old plugins included) and a customer's own bucket are unaffected.

    Args:
        body (CreateMediaOffloadUploadsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CreateMediaOffloadUploadsResponse200 | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    body: CreateMediaOffloadUploadsBody,
) -> Response[CreateMediaOffloadUploadsResponse200 | Error]:
    """Presigned upload URLs for a batch of media files.

     Called by the Zinn® Media Offload plugin with a bearer plugin token. Returns one presigned `PUT` URL
    per key; the plugin then sends the bytes **straight to storage**, so no file ever transits this API
    and no storage credential ever reaches WordPress.

    Up to 100 keys per request. Presigning is local cryptography with no vendor round trip, so a batch
    costs no more than a single key — which is what makes offloading an existing 20,000-file media
    library 200 requests rather than 20,000.

    Every key is joined onto the site's own prefix and validated. A key that tries to climb out of that
    prefix is refused with `422`, never normalised into something plausible.

    An offload writing to **our** storage answers `422` with `code: FEATURE_NOT_INCLUDED` and no URLs
    once the organisation no longer holds a plan that includes object storage — checked on every
    request, because a plugin token outlives the plan that paid for it (D26223). An offload writing to
    the customer's own bucket is unaffected.

    **Hard cap.** When the plan states `object_storage_overage_cap_gb` and the latest complete
    measurement of the organisation's storage on our buckets has reached the allowance plus that cap,
    this answers `422` with `code: STORAGE_CAP_REACHED`, no URLs, and `refusal: {key:
    refusal.objectstorage.storageCapReached, params: {limitGb}}`. Nothing stored is touched: reads and
    deletes continue. An upgrade lifts it at once.

    **Issue-time ledger.** On a capped plan, every URL issued on our storage reserves its stated size,
    and the reservation is held until a complete usage measurement that started after the URL expired
    has counted whatever it uploaded (never released by the clock alone). A batch is refused with the
    same `STORAGE_CAP_REACHED` answer when the last measurement plus every held reservation plus this
    batch would cross the limit; the body then also carries `reasons`: the cap refusal followed by
    `refusal.objectstorage.uploadSpaceFreesAfterCheck` (space held for recent uploads frees after the
    next usage check). Each size is signed into its URL: storage refuses a body of any other length. On
    a capped plan a batch WITHOUT `sizes` (a plugin older than 1.7.0) is always refused, whatever the
    room left, with `code: STORAGE_CAP_REACHED` and `refusal: {key:
    refusal.objectstorage.updatePluginForCap}`, so every URL a capped plan is issued is length-bound.
    Uncapped plans (old plugins included) and a customer's own bucket are unaffected.

    Args:
        body (CreateMediaOffloadUploadsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CreateMediaOffloadUploadsResponse200 | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    body: CreateMediaOffloadUploadsBody,
) -> CreateMediaOffloadUploadsResponse200 | Error | None:
    """Presigned upload URLs for a batch of media files.

     Called by the Zinn® Media Offload plugin with a bearer plugin token. Returns one presigned `PUT` URL
    per key; the plugin then sends the bytes **straight to storage**, so no file ever transits this API
    and no storage credential ever reaches WordPress.

    Up to 100 keys per request. Presigning is local cryptography with no vendor round trip, so a batch
    costs no more than a single key — which is what makes offloading an existing 20,000-file media
    library 200 requests rather than 20,000.

    Every key is joined onto the site's own prefix and validated. A key that tries to climb out of that
    prefix is refused with `422`, never normalised into something plausible.

    An offload writing to **our** storage answers `422` with `code: FEATURE_NOT_INCLUDED` and no URLs
    once the organisation no longer holds a plan that includes object storage — checked on every
    request, because a plugin token outlives the plan that paid for it (D26223). An offload writing to
    the customer's own bucket is unaffected.

    **Hard cap.** When the plan states `object_storage_overage_cap_gb` and the latest complete
    measurement of the organisation's storage on our buckets has reached the allowance plus that cap,
    this answers `422` with `code: STORAGE_CAP_REACHED`, no URLs, and `refusal: {key:
    refusal.objectstorage.storageCapReached, params: {limitGb}}`. Nothing stored is touched: reads and
    deletes continue. An upgrade lifts it at once.

    **Issue-time ledger.** On a capped plan, every URL issued on our storage reserves its stated size,
    and the reservation is held until a complete usage measurement that started after the URL expired
    has counted whatever it uploaded (never released by the clock alone). A batch is refused with the
    same `STORAGE_CAP_REACHED` answer when the last measurement plus every held reservation plus this
    batch would cross the limit; the body then also carries `reasons`: the cap refusal followed by
    `refusal.objectstorage.uploadSpaceFreesAfterCheck` (space held for recent uploads frees after the
    next usage check). Each size is signed into its URL: storage refuses a body of any other length. On
    a capped plan a batch WITHOUT `sizes` (a plugin older than 1.7.0) is always refused, whatever the
    room left, with `code: STORAGE_CAP_REACHED` and `refusal: {key:
    refusal.objectstorage.updatePluginForCap}`, so every URL a capped plan is issued is length-bound.
    Uncapped plans (old plugins included) and a customer's own bucket are unaffected.

    Args:
        body (CreateMediaOffloadUploadsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CreateMediaOffloadUploadsResponse200 | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
