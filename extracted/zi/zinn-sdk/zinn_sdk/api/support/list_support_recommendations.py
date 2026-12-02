from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_support_recommendations_response_200 import ListSupportRecommendationsResponse200
from ...models.support_recommendation_kind import SupportRecommendationKind
from ...models.support_recommendation_state import SupportRecommendationState
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    state: SupportRecommendationState | Unset = UNSET,
    kind: SupportRecommendationKind | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
    site_id: UUID | Unset = UNSET,
    finding_code: str | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_state: str | Unset = UNSET
    if not isinstance(state, Unset):
        json_state = state.value

    params["state"] = json_state

    json_kind: str | Unset = UNSET
    if not isinstance(kind, Unset):
        json_kind = kind.value

    params["kind"] = json_kind

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    json_site_id: str | Unset = UNSET
    if not isinstance(site_id, Unset):
        json_site_id = str(site_id)
    params["site_id"] = json_site_id

    params["finding_code"] = finding_code

    params["cursor"] = cursor

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/support/recommendations",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListSupportRecommendationsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListSupportRecommendationsResponse200.from_dict(response.json())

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
) -> Response[Error | ListSupportRecommendationsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    state: SupportRecommendationState | Unset = UNSET,
    kind: SupportRecommendationKind | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
    site_id: UUID | Unset = UNSET,
    finding_code: str | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | ListSupportRecommendationsResponse200]:
    """Staff — who was told what, and who has not done it.

     The cross-tenant record of every recommendation the support AI has made. `counts` always reports the
    tally for **every** state, whatever filter is applied, so a filtered list can never be mistaken for
    the whole population.

    `fleet_default_candidates` names findings that have appeared on enough *different* sites recently to
    be a platform default rather than a per-customer problem — a setting wrong for everybody is fixed in
    the blueprint, not patched one ticket at a time. Requires staff `tickets.view`.

    Args:
        state (SupportRecommendationState | Unset): `ignored` is **measured**, never typed by a
            person: it is set automatically after the grace period with no plan change and no fix. A
            staff member who disagrees uses `dismissed`, which records who decided and why.
        kind (SupportRecommendationKind | Unset): Why the platform said something. `upgrade_plan`
            — the site needs a bigger plan; `customer_action` — something only the customer can do;
            `fix_applied` — we fixed it ourselves. Only the first two can be ignored.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        site_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        finding_code (str | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListSupportRecommendationsResponse200]
    """

    kwargs = _get_kwargs(
        state=state,
        kind=kind,
        org_id=org_id,
        site_id=site_id,
        finding_code=finding_code,
        cursor=cursor,
        limit=limit,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    state: SupportRecommendationState | Unset = UNSET,
    kind: SupportRecommendationKind | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
    site_id: UUID | Unset = UNSET,
    finding_code: str | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | ListSupportRecommendationsResponse200 | None:
    """Staff — who was told what, and who has not done it.

     The cross-tenant record of every recommendation the support AI has made. `counts` always reports the
    tally for **every** state, whatever filter is applied, so a filtered list can never be mistaken for
    the whole population.

    `fleet_default_candidates` names findings that have appeared on enough *different* sites recently to
    be a platform default rather than a per-customer problem — a setting wrong for everybody is fixed in
    the blueprint, not patched one ticket at a time. Requires staff `tickets.view`.

    Args:
        state (SupportRecommendationState | Unset): `ignored` is **measured**, never typed by a
            person: it is set automatically after the grace period with no plan change and no fix. A
            staff member who disagrees uses `dismissed`, which records who decided and why.
        kind (SupportRecommendationKind | Unset): Why the platform said something. `upgrade_plan`
            — the site needs a bigger plan; `customer_action` — something only the customer can do;
            `fix_applied` — we fixed it ourselves. Only the first two can be ignored.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        site_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        finding_code (str | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListSupportRecommendationsResponse200
    """

    return sync_detailed(
        client=client,
        state=state,
        kind=kind,
        org_id=org_id,
        site_id=site_id,
        finding_code=finding_code,
        cursor=cursor,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    state: SupportRecommendationState | Unset = UNSET,
    kind: SupportRecommendationKind | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
    site_id: UUID | Unset = UNSET,
    finding_code: str | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | ListSupportRecommendationsResponse200]:
    """Staff — who was told what, and who has not done it.

     The cross-tenant record of every recommendation the support AI has made. `counts` always reports the
    tally for **every** state, whatever filter is applied, so a filtered list can never be mistaken for
    the whole population.

    `fleet_default_candidates` names findings that have appeared on enough *different* sites recently to
    be a platform default rather than a per-customer problem — a setting wrong for everybody is fixed in
    the blueprint, not patched one ticket at a time. Requires staff `tickets.view`.

    Args:
        state (SupportRecommendationState | Unset): `ignored` is **measured**, never typed by a
            person: it is set automatically after the grace period with no plan change and no fix. A
            staff member who disagrees uses `dismissed`, which records who decided and why.
        kind (SupportRecommendationKind | Unset): Why the platform said something. `upgrade_plan`
            — the site needs a bigger plan; `customer_action` — something only the customer can do;
            `fix_applied` — we fixed it ourselves. Only the first two can be ignored.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        site_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        finding_code (str | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListSupportRecommendationsResponse200]
    """

    kwargs = _get_kwargs(
        state=state,
        kind=kind,
        org_id=org_id,
        site_id=site_id,
        finding_code=finding_code,
        cursor=cursor,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    state: SupportRecommendationState | Unset = UNSET,
    kind: SupportRecommendationKind | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
    site_id: UUID | Unset = UNSET,
    finding_code: str | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | ListSupportRecommendationsResponse200 | None:
    """Staff — who was told what, and who has not done it.

     The cross-tenant record of every recommendation the support AI has made. `counts` always reports the
    tally for **every** state, whatever filter is applied, so a filtered list can never be mistaken for
    the whole population.

    `fleet_default_candidates` names findings that have appeared on enough *different* sites recently to
    be a platform default rather than a per-customer problem — a setting wrong for everybody is fixed in
    the blueprint, not patched one ticket at a time. Requires staff `tickets.view`.

    Args:
        state (SupportRecommendationState | Unset): `ignored` is **measured**, never typed by a
            person: it is set automatically after the grace period with no plan change and no fix. A
            staff member who disagrees uses `dismissed`, which records who decided and why.
        kind (SupportRecommendationKind | Unset): Why the platform said something. `upgrade_plan`
            — the site needs a bigger plan; `customer_action` — something only the customer can do;
            `fix_applied` — we fixed it ourselves. Only the first two can be ignored.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        site_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        finding_code (str | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListSupportRecommendationsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            state=state,
            kind=kind,
            org_id=org_id,
            site_id=site_id,
            finding_code=finding_code,
            cursor=cursor,
            limit=limit,
        )
    ).parsed
