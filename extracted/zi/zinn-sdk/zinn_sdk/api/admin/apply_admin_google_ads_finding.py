from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_finding_apply_option import AdsFindingApplyOption
from ...models.apply_admin_google_ads_finding_response_200 import ApplyAdminGoogleAdsFindingResponse200
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    finding_id: UUID,
    *,
    body: AdsFindingApplyOption | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/google-ads/performance/findings/{finding_id}/apply".format(
            finding_id=quote(str(finding_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ApplyAdminGoogleAdsFindingResponse200 | Error | None:
    if response.status_code == 200:
        response_200 = ApplyAdminGoogleAdsFindingResponse200.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ApplyAdminGoogleAdsFindingResponse200 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    finding_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdsFindingApplyOption | Unset = UNSET,
) -> Response[ApplyAdminGoogleAdsFindingResponse200 | Error]:
    """Do what an audit finding proposes in the Google Ads account (audited).

     A wasteful search term is added as an exact negative to its shared list (or, for a search served by
    two campaigns — `detail.why = "cannibal"` — to the one campaign it does not belong in); a poor
    keyword is paused; a converting or growing search term (`good_term`, `new_keyword`) is added as a
    PHRASE keyword to the ad group it was searched in. Every change is first replayed against 30 days of
    search terms and every keyword (the collision simulator). One write to the account, then the finding
    is closed as `applied`. 422 for a finding that is closed or has nothing to apply (including a
    keyword proposal that failed a safety check, `detail.one_click = false`),
    `refusal.googleAds.wouldBlockKeyword` for a negative that is one of our own keywords (owner decision
    133: never) and `refusal.googleAds.wouldCollide` when the change would stop a main, converting or
    growing search or take one from another ad group (the reasons are saved on `detail.collision`); 422
    `refusal.googleAds.houseGateRefused` when OUR house owner-manual gate refuses it (nothing is sent;
    ZA332). HOUSE-OWNER-CLICK (owner answer 2026-11-08): the platform owner's own interactive click is
    his approval for exactly ONE change on the house account (one request of one operation; the house
    modes stay `off`); a second change, the same change again or a batch in it is refused, and anyone
    else's click (staff, an API key, an MCP token, an impersonation session) is refused as before. FIX
    r3: the finding must be ONE request, decided before anything is sent (a two-request budget `move` is
    refused whole, never half-applied); the owner's token must be issued to the admin console client
    (`azp` `zinn-admin`) and come from a sign-in within 5 minutes WITH a second factor (`auth_time` and
    `amr`), otherwise 403 `STEP_UP_REQUIRED` (the console signs him in again with `prompt=login`,
    `max_age=0`) and nothing is sent; a change a hold would queue is refused, never left waiting in an
    `off` class. Every attempt is audited with its MFA state (`google_ads.house_owner_click_sent` only
    once Google accepted the change, `google_ads.house_owner_click_refused` otherwise); 503
    `refusal.googleAds.googleRefused` only when Google refuses (the finding stays open). FIX r4: when
    the owner's request left and Google's reply was lost (a read timeout), it is audited
    `google_ads.house_owner_click_outcome_unknown` (never refused) and the answer is 503
    `refusal.googleAds.outcomeUnknown` ("Google did not confirm; we are checking"); nothing is sent
    again on its own, a later read of the account (the house audit run, or his next click) writes the
    final `sent` or `refused` row (`metadata.settles`). His next click on it is 409
    `refusal.googleAds.outcomeChecking` while it is unsettled (first minute) or 409
    `refusal.googleAds.alreadyApplied` once the account shows it made. A 200 carrying
    `partialFailureError` is audited refused, never sent. FIX r5/r6: a second owner click on the same
    finding while one is in flight is 409 `refusal.googleAds.clickInProgress`; a click whose finding was
    closed by another click meanwhile (re-read inside the lock) is 409
    `refusal.googleAds.findingClosed`; neither sends anything. za-260 (WAVEBUILD): approving a wave's
    budget twice at once builds it once (the budget and plan rows are locked and re-read); the enable of
    a wave whose read-back set is no longer what was built is refused with
    `refusal.googleAds.waveEnableRefused`, the row stays open with the reasons on
    `detail.enable_refused` (each `market`, `campaign`, `code` — `not_paused`, `bidding`, `target_cpa`,
    `budget`, `country`, `negatives` with the missing `negatives`, or `set` — and
    `detail.enable_refused_at`) and the error's `details` carry the same reasons (`field`
    `campaigns.<market>`, `code`, English `message`). Audit action `google_ads.finding_applied`.
    Requires `campaigns.manage`. BUDGETMV1 (za-186): a budget-limited finding's body may name `option` —
    `move` (default, total unchanged) or `increase` (the campaign alone raised, refused with 422 when
    the monthly ceiling no longer has that room today).

    Args:
        finding_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdsFindingApplyOption | Unset): BUDGETMV1 (za-186) — which option of a budget-move
            proposal to apply.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ApplyAdminGoogleAdsFindingResponse200 | Error]
    """

    kwargs = _get_kwargs(
        finding_id=finding_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    finding_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdsFindingApplyOption | Unset = UNSET,
) -> ApplyAdminGoogleAdsFindingResponse200 | Error | None:
    """Do what an audit finding proposes in the Google Ads account (audited).

     A wasteful search term is added as an exact negative to its shared list (or, for a search served by
    two campaigns — `detail.why = "cannibal"` — to the one campaign it does not belong in); a poor
    keyword is paused; a converting or growing search term (`good_term`, `new_keyword`) is added as a
    PHRASE keyword to the ad group it was searched in. Every change is first replayed against 30 days of
    search terms and every keyword (the collision simulator). One write to the account, then the finding
    is closed as `applied`. 422 for a finding that is closed or has nothing to apply (including a
    keyword proposal that failed a safety check, `detail.one_click = false`),
    `refusal.googleAds.wouldBlockKeyword` for a negative that is one of our own keywords (owner decision
    133: never) and `refusal.googleAds.wouldCollide` when the change would stop a main, converting or
    growing search or take one from another ad group (the reasons are saved on `detail.collision`); 422
    `refusal.googleAds.houseGateRefused` when OUR house owner-manual gate refuses it (nothing is sent;
    ZA332). HOUSE-OWNER-CLICK (owner answer 2026-11-08): the platform owner's own interactive click is
    his approval for exactly ONE change on the house account (one request of one operation; the house
    modes stay `off`); a second change, the same change again or a batch in it is refused, and anyone
    else's click (staff, an API key, an MCP token, an impersonation session) is refused as before. FIX
    r3: the finding must be ONE request, decided before anything is sent (a two-request budget `move` is
    refused whole, never half-applied); the owner's token must be issued to the admin console client
    (`azp` `zinn-admin`) and come from a sign-in within 5 minutes WITH a second factor (`auth_time` and
    `amr`), otherwise 403 `STEP_UP_REQUIRED` (the console signs him in again with `prompt=login`,
    `max_age=0`) and nothing is sent; a change a hold would queue is refused, never left waiting in an
    `off` class. Every attempt is audited with its MFA state (`google_ads.house_owner_click_sent` only
    once Google accepted the change, `google_ads.house_owner_click_refused` otherwise); 503
    `refusal.googleAds.googleRefused` only when Google refuses (the finding stays open). FIX r4: when
    the owner's request left and Google's reply was lost (a read timeout), it is audited
    `google_ads.house_owner_click_outcome_unknown` (never refused) and the answer is 503
    `refusal.googleAds.outcomeUnknown` ("Google did not confirm; we are checking"); nothing is sent
    again on its own, a later read of the account (the house audit run, or his next click) writes the
    final `sent` or `refused` row (`metadata.settles`). His next click on it is 409
    `refusal.googleAds.outcomeChecking` while it is unsettled (first minute) or 409
    `refusal.googleAds.alreadyApplied` once the account shows it made. A 200 carrying
    `partialFailureError` is audited refused, never sent. FIX r5/r6: a second owner click on the same
    finding while one is in flight is 409 `refusal.googleAds.clickInProgress`; a click whose finding was
    closed by another click meanwhile (re-read inside the lock) is 409
    `refusal.googleAds.findingClosed`; neither sends anything. za-260 (WAVEBUILD): approving a wave's
    budget twice at once builds it once (the budget and plan rows are locked and re-read); the enable of
    a wave whose read-back set is no longer what was built is refused with
    `refusal.googleAds.waveEnableRefused`, the row stays open with the reasons on
    `detail.enable_refused` (each `market`, `campaign`, `code` — `not_paused`, `bidding`, `target_cpa`,
    `budget`, `country`, `negatives` with the missing `negatives`, or `set` — and
    `detail.enable_refused_at`) and the error's `details` carry the same reasons (`field`
    `campaigns.<market>`, `code`, English `message`). Audit action `google_ads.finding_applied`.
    Requires `campaigns.manage`. BUDGETMV1 (za-186): a budget-limited finding's body may name `option` —
    `move` (default, total unchanged) or `increase` (the campaign alone raised, refused with 422 when
    the monthly ceiling no longer has that room today).

    Args:
        finding_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdsFindingApplyOption | Unset): BUDGETMV1 (za-186) — which option of a budget-move
            proposal to apply.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ApplyAdminGoogleAdsFindingResponse200 | Error
    """

    return sync_detailed(
        finding_id=finding_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    finding_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdsFindingApplyOption | Unset = UNSET,
) -> Response[ApplyAdminGoogleAdsFindingResponse200 | Error]:
    """Do what an audit finding proposes in the Google Ads account (audited).

     A wasteful search term is added as an exact negative to its shared list (or, for a search served by
    two campaigns — `detail.why = "cannibal"` — to the one campaign it does not belong in); a poor
    keyword is paused; a converting or growing search term (`good_term`, `new_keyword`) is added as a
    PHRASE keyword to the ad group it was searched in. Every change is first replayed against 30 days of
    search terms and every keyword (the collision simulator). One write to the account, then the finding
    is closed as `applied`. 422 for a finding that is closed or has nothing to apply (including a
    keyword proposal that failed a safety check, `detail.one_click = false`),
    `refusal.googleAds.wouldBlockKeyword` for a negative that is one of our own keywords (owner decision
    133: never) and `refusal.googleAds.wouldCollide` when the change would stop a main, converting or
    growing search or take one from another ad group (the reasons are saved on `detail.collision`); 422
    `refusal.googleAds.houseGateRefused` when OUR house owner-manual gate refuses it (nothing is sent;
    ZA332). HOUSE-OWNER-CLICK (owner answer 2026-11-08): the platform owner's own interactive click is
    his approval for exactly ONE change on the house account (one request of one operation; the house
    modes stay `off`); a second change, the same change again or a batch in it is refused, and anyone
    else's click (staff, an API key, an MCP token, an impersonation session) is refused as before. FIX
    r3: the finding must be ONE request, decided before anything is sent (a two-request budget `move` is
    refused whole, never half-applied); the owner's token must be issued to the admin console client
    (`azp` `zinn-admin`) and come from a sign-in within 5 minutes WITH a second factor (`auth_time` and
    `amr`), otherwise 403 `STEP_UP_REQUIRED` (the console signs him in again with `prompt=login`,
    `max_age=0`) and nothing is sent; a change a hold would queue is refused, never left waiting in an
    `off` class. Every attempt is audited with its MFA state (`google_ads.house_owner_click_sent` only
    once Google accepted the change, `google_ads.house_owner_click_refused` otherwise); 503
    `refusal.googleAds.googleRefused` only when Google refuses (the finding stays open). FIX r4: when
    the owner's request left and Google's reply was lost (a read timeout), it is audited
    `google_ads.house_owner_click_outcome_unknown` (never refused) and the answer is 503
    `refusal.googleAds.outcomeUnknown` ("Google did not confirm; we are checking"); nothing is sent
    again on its own, a later read of the account (the house audit run, or his next click) writes the
    final `sent` or `refused` row (`metadata.settles`). His next click on it is 409
    `refusal.googleAds.outcomeChecking` while it is unsettled (first minute) or 409
    `refusal.googleAds.alreadyApplied` once the account shows it made. A 200 carrying
    `partialFailureError` is audited refused, never sent. FIX r5/r6: a second owner click on the same
    finding while one is in flight is 409 `refusal.googleAds.clickInProgress`; a click whose finding was
    closed by another click meanwhile (re-read inside the lock) is 409
    `refusal.googleAds.findingClosed`; neither sends anything. za-260 (WAVEBUILD): approving a wave's
    budget twice at once builds it once (the budget and plan rows are locked and re-read); the enable of
    a wave whose read-back set is no longer what was built is refused with
    `refusal.googleAds.waveEnableRefused`, the row stays open with the reasons on
    `detail.enable_refused` (each `market`, `campaign`, `code` — `not_paused`, `bidding`, `target_cpa`,
    `budget`, `country`, `negatives` with the missing `negatives`, or `set` — and
    `detail.enable_refused_at`) and the error's `details` carry the same reasons (`field`
    `campaigns.<market>`, `code`, English `message`). Audit action `google_ads.finding_applied`.
    Requires `campaigns.manage`. BUDGETMV1 (za-186): a budget-limited finding's body may name `option` —
    `move` (default, total unchanged) or `increase` (the campaign alone raised, refused with 422 when
    the monthly ceiling no longer has that room today).

    Args:
        finding_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdsFindingApplyOption | Unset): BUDGETMV1 (za-186) — which option of a budget-move
            proposal to apply.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ApplyAdminGoogleAdsFindingResponse200 | Error]
    """

    kwargs = _get_kwargs(
        finding_id=finding_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    finding_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdsFindingApplyOption | Unset = UNSET,
) -> ApplyAdminGoogleAdsFindingResponse200 | Error | None:
    """Do what an audit finding proposes in the Google Ads account (audited).

     A wasteful search term is added as an exact negative to its shared list (or, for a search served by
    two campaigns — `detail.why = "cannibal"` — to the one campaign it does not belong in); a poor
    keyword is paused; a converting or growing search term (`good_term`, `new_keyword`) is added as a
    PHRASE keyword to the ad group it was searched in. Every change is first replayed against 30 days of
    search terms and every keyword (the collision simulator). One write to the account, then the finding
    is closed as `applied`. 422 for a finding that is closed or has nothing to apply (including a
    keyword proposal that failed a safety check, `detail.one_click = false`),
    `refusal.googleAds.wouldBlockKeyword` for a negative that is one of our own keywords (owner decision
    133: never) and `refusal.googleAds.wouldCollide` when the change would stop a main, converting or
    growing search or take one from another ad group (the reasons are saved on `detail.collision`); 422
    `refusal.googleAds.houseGateRefused` when OUR house owner-manual gate refuses it (nothing is sent;
    ZA332). HOUSE-OWNER-CLICK (owner answer 2026-11-08): the platform owner's own interactive click is
    his approval for exactly ONE change on the house account (one request of one operation; the house
    modes stay `off`); a second change, the same change again or a batch in it is refused, and anyone
    else's click (staff, an API key, an MCP token, an impersonation session) is refused as before. FIX
    r3: the finding must be ONE request, decided before anything is sent (a two-request budget `move` is
    refused whole, never half-applied); the owner's token must be issued to the admin console client
    (`azp` `zinn-admin`) and come from a sign-in within 5 minutes WITH a second factor (`auth_time` and
    `amr`), otherwise 403 `STEP_UP_REQUIRED` (the console signs him in again with `prompt=login`,
    `max_age=0`) and nothing is sent; a change a hold would queue is refused, never left waiting in an
    `off` class. Every attempt is audited with its MFA state (`google_ads.house_owner_click_sent` only
    once Google accepted the change, `google_ads.house_owner_click_refused` otherwise); 503
    `refusal.googleAds.googleRefused` only when Google refuses (the finding stays open). FIX r4: when
    the owner's request left and Google's reply was lost (a read timeout), it is audited
    `google_ads.house_owner_click_outcome_unknown` (never refused) and the answer is 503
    `refusal.googleAds.outcomeUnknown` ("Google did not confirm; we are checking"); nothing is sent
    again on its own, a later read of the account (the house audit run, or his next click) writes the
    final `sent` or `refused` row (`metadata.settles`). His next click on it is 409
    `refusal.googleAds.outcomeChecking` while it is unsettled (first minute) or 409
    `refusal.googleAds.alreadyApplied` once the account shows it made. A 200 carrying
    `partialFailureError` is audited refused, never sent. FIX r5/r6: a second owner click on the same
    finding while one is in flight is 409 `refusal.googleAds.clickInProgress`; a click whose finding was
    closed by another click meanwhile (re-read inside the lock) is 409
    `refusal.googleAds.findingClosed`; neither sends anything. za-260 (WAVEBUILD): approving a wave's
    budget twice at once builds it once (the budget and plan rows are locked and re-read); the enable of
    a wave whose read-back set is no longer what was built is refused with
    `refusal.googleAds.waveEnableRefused`, the row stays open with the reasons on
    `detail.enable_refused` (each `market`, `campaign`, `code` — `not_paused`, `bidding`, `target_cpa`,
    `budget`, `country`, `negatives` with the missing `negatives`, or `set` — and
    `detail.enable_refused_at`) and the error's `details` carry the same reasons (`field`
    `campaigns.<market>`, `code`, English `message`). Audit action `google_ads.finding_applied`.
    Requires `campaigns.manage`. BUDGETMV1 (za-186): a budget-limited finding's body may name `option` —
    `move` (default, total unchanged) or `increase` (the campaign alone raised, refused with 422 when
    the monthly ceiling no longer has that room today).

    Args:
        finding_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdsFindingApplyOption | Unset): BUDGETMV1 (za-186) — which option of a budget-move
            proposal to apply.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ApplyAdminGoogleAdsFindingResponse200 | Error
    """

    return (
        await asyncio_detailed(
            finding_id=finding_id,
            client=client,
            body=body,
        )
    ).parsed
