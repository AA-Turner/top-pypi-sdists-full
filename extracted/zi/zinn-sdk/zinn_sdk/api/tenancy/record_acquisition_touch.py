from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.acquisition_touch_request import AcquisitionTouchRequest
from ...models.acquisition_touch_result import AcquisitionTouchResult
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: AcquisitionTouchRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/me/acquisition-touch",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AcquisitionTouchResult | Error | None:
    if response.status_code == 200:
        response_200 = AcquisitionTouchResult.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AcquisitionTouchResult | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AcquisitionTouchRequest,
) -> Response[AcquisitionTouchResult | Error]:
    """Record where the signed-in customer came from (the app's landing capture).

     The dashboard captures `utm_*`, `ref`, `zd_vid` (the product sites' visit id), the referring host
    and the landing page BEFORE the sign-in hop, and sends them here on the first signed-in page load.
    This is the only way an app sign-up can be attributed: self-registration provisions the organization
    inside authentication, which never sees the landing URL (docs/750). Unknown keys are dropped, values
    are capped, and the landing page is host and path only.

    Recorded only against an organization the caller OWNS — a member of someone else's account did not
    bring it to us — and never under impersonation. A MEMBER who is not the owner (staff, an invited
    team member) gets `200` with `recorded: false, reason: not_owner` and nothing is written, as does a
    reseller acting in a client organization it reaches through its own; `403` only for an organization
    the caller cannot reach at all. The first touch is written once and never overwritten; the last
    touch is overwritten each time. A capture with nothing attributable (no campaign, affiliate code,
    visit id or foreign referrer) records nothing and answers `recorded: false, reason: empty` — except
    the app's DIRECT first visit (`entry: direct`), which is recorded as a first touch only, when the
    org has none, so the owner's alert reads "Direct" instead of "Unknown"; it never overwrites a
    source. The app sends that marker once per organization when it has nothing pending (a browser that
    already reported another account's landing). On an organization more than a day old it records
    nothing and answers `reason: late`, so an old "Unknown" sign-up is never relabelled "Direct". Before
    recording a direct marker on an org with no first touch, the engine asks Keycloak for the caller's
    REGISTER event: the app's register redirect URI carries the campaign (`zd_acq`), so a sign-up
    finished in another browser (the verify-email link) keeps its source, which is then recorded instead
    of "Direct".

    Args:
        body (AcquisitionTouchRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AcquisitionTouchResult | Error]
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
    client: AuthenticatedClient | Client,
    body: AcquisitionTouchRequest,
) -> AcquisitionTouchResult | Error | None:
    """Record where the signed-in customer came from (the app's landing capture).

     The dashboard captures `utm_*`, `ref`, `zd_vid` (the product sites' visit id), the referring host
    and the landing page BEFORE the sign-in hop, and sends them here on the first signed-in page load.
    This is the only way an app sign-up can be attributed: self-registration provisions the organization
    inside authentication, which never sees the landing URL (docs/750). Unknown keys are dropped, values
    are capped, and the landing page is host and path only.

    Recorded only against an organization the caller OWNS — a member of someone else's account did not
    bring it to us — and never under impersonation. A MEMBER who is not the owner (staff, an invited
    team member) gets `200` with `recorded: false, reason: not_owner` and nothing is written, as does a
    reseller acting in a client organization it reaches through its own; `403` only for an organization
    the caller cannot reach at all. The first touch is written once and never overwritten; the last
    touch is overwritten each time. A capture with nothing attributable (no campaign, affiliate code,
    visit id or foreign referrer) records nothing and answers `recorded: false, reason: empty` — except
    the app's DIRECT first visit (`entry: direct`), which is recorded as a first touch only, when the
    org has none, so the owner's alert reads "Direct" instead of "Unknown"; it never overwrites a
    source. The app sends that marker once per organization when it has nothing pending (a browser that
    already reported another account's landing). On an organization more than a day old it records
    nothing and answers `reason: late`, so an old "Unknown" sign-up is never relabelled "Direct". Before
    recording a direct marker on an org with no first touch, the engine asks Keycloak for the caller's
    REGISTER event: the app's register redirect URI carries the campaign (`zd_acq`), so a sign-up
    finished in another browser (the verify-email link) keeps its source, which is then recorded instead
    of "Direct".

    Args:
        body (AcquisitionTouchRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AcquisitionTouchResult | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AcquisitionTouchRequest,
) -> Response[AcquisitionTouchResult | Error]:
    """Record where the signed-in customer came from (the app's landing capture).

     The dashboard captures `utm_*`, `ref`, `zd_vid` (the product sites' visit id), the referring host
    and the landing page BEFORE the sign-in hop, and sends them here on the first signed-in page load.
    This is the only way an app sign-up can be attributed: self-registration provisions the organization
    inside authentication, which never sees the landing URL (docs/750). Unknown keys are dropped, values
    are capped, and the landing page is host and path only.

    Recorded only against an organization the caller OWNS — a member of someone else's account did not
    bring it to us — and never under impersonation. A MEMBER who is not the owner (staff, an invited
    team member) gets `200` with `recorded: false, reason: not_owner` and nothing is written, as does a
    reseller acting in a client organization it reaches through its own; `403` only for an organization
    the caller cannot reach at all. The first touch is written once and never overwritten; the last
    touch is overwritten each time. A capture with nothing attributable (no campaign, affiliate code,
    visit id or foreign referrer) records nothing and answers `recorded: false, reason: empty` — except
    the app's DIRECT first visit (`entry: direct`), which is recorded as a first touch only, when the
    org has none, so the owner's alert reads "Direct" instead of "Unknown"; it never overwrites a
    source. The app sends that marker once per organization when it has nothing pending (a browser that
    already reported another account's landing). On an organization more than a day old it records
    nothing and answers `reason: late`, so an old "Unknown" sign-up is never relabelled "Direct". Before
    recording a direct marker on an org with no first touch, the engine asks Keycloak for the caller's
    REGISTER event: the app's register redirect URI carries the campaign (`zd_acq`), so a sign-up
    finished in another browser (the verify-email link) keeps its source, which is then recorded instead
    of "Direct".

    Args:
        body (AcquisitionTouchRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AcquisitionTouchResult | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: AcquisitionTouchRequest,
) -> AcquisitionTouchResult | Error | None:
    """Record where the signed-in customer came from (the app's landing capture).

     The dashboard captures `utm_*`, `ref`, `zd_vid` (the product sites' visit id), the referring host
    and the landing page BEFORE the sign-in hop, and sends them here on the first signed-in page load.
    This is the only way an app sign-up can be attributed: self-registration provisions the organization
    inside authentication, which never sees the landing URL (docs/750). Unknown keys are dropped, values
    are capped, and the landing page is host and path only.

    Recorded only against an organization the caller OWNS — a member of someone else's account did not
    bring it to us — and never under impersonation. A MEMBER who is not the owner (staff, an invited
    team member) gets `200` with `recorded: false, reason: not_owner` and nothing is written, as does a
    reseller acting in a client organization it reaches through its own; `403` only for an organization
    the caller cannot reach at all. The first touch is written once and never overwritten; the last
    touch is overwritten each time. A capture with nothing attributable (no campaign, affiliate code,
    visit id or foreign referrer) records nothing and answers `recorded: false, reason: empty` — except
    the app's DIRECT first visit (`entry: direct`), which is recorded as a first touch only, when the
    org has none, so the owner's alert reads "Direct" instead of "Unknown"; it never overwrites a
    source. The app sends that marker once per organization when it has nothing pending (a browser that
    already reported another account's landing). On an organization more than a day old it records
    nothing and answers `reason: late`, so an old "Unknown" sign-up is never relabelled "Direct". Before
    recording a direct marker on an org with no first touch, the engine asks Keycloak for the caller's
    REGISTER event: the app's register redirect URI carries the campaign (`zd_acq`), so a sign-up
    finished in another browser (the verify-email link) keeps its source, which is then recorded instead
    of "Direct".

    Args:
        body (AcquisitionTouchRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AcquisitionTouchResult | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
