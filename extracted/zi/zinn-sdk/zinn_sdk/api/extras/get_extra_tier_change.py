from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.extra_tier_change_envelope import ExtraTierChangeEnvelope
from ...types import UNSET, Response, Unset


def _get_kwargs(
    code: str,
    *,
    site_id: UUID | Unset = UNSET,
    mailbox_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_site_id: str | Unset = UNSET
    if not isinstance(site_id, Unset):
        json_site_id = str(site_id)
    params["site_id"] = json_site_id

    json_mailbox_id: str | Unset = UNSET
    if not isinstance(mailbox_id, Unset):
        json_mailbox_id = str(mailbox_id)
    params["mailbox_id"] = json_mailbox_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/extras/{code}/tier-change".format(
            code=quote(str(code), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ExtraTierChangeEnvelope | None:
    if response.status_code == 200:
        response_200 = ExtraTierChangeEnvelope.from_dict(response.json())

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
) -> Response[Error | ExtraTierChangeEnvelope]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    code: str,
    *,
    client: AuthenticatedClient | Client,
    site_id: UUID | Unset = UNSET,
    mailbox_id: UUID | Unset = UNSET,
) -> Response[Error | ExtraTierChangeEnvelope]:
    """What choosing this SEO tool tier would do to the tier already held.

     Q321 (V1 parity, `zinnseo/pricing.py`). `tier_change` is `null` when the organisation holds no other
    tier of the same SEO tool — buying is an ordinary purchase. Otherwise `kind` says which change it
    is. An `upgrade`: `charge_now_minor` is charged at purchase (the share of the current period left ×
    (new period price − the held tier's renewal), each share half-up; a difference under 1.00 is waived
    and reported in `waived_minor`), the held tier stops, and the new tier renews at `renewal_minor` on
    `renews_on` — the held tier's own day, term and currency; `POST /v1/extras/{code}/purchase` charges
    exactly this. A `downgrade` is never bought now: it is chosen for the renewal with `POST
    /v1/extras/{code}/tier-change` (nothing is charged; `charge_now_minor` is 0), and on `renews_on` it
    replaces the held tier and bills `renewal_minor` in its place. `scheduled` says whether this tier is
    already chosen; `scheduled_code` names whichever tier is.

    Args:
        code (str):
        site_id (UUID | Unset):
        mailbox_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ExtraTierChangeEnvelope]
    """

    kwargs = _get_kwargs(
        code=code,
        site_id=site_id,
        mailbox_id=mailbox_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    code: str,
    *,
    client: AuthenticatedClient | Client,
    site_id: UUID | Unset = UNSET,
    mailbox_id: UUID | Unset = UNSET,
) -> Error | ExtraTierChangeEnvelope | None:
    """What choosing this SEO tool tier would do to the tier already held.

     Q321 (V1 parity, `zinnseo/pricing.py`). `tier_change` is `null` when the organisation holds no other
    tier of the same SEO tool — buying is an ordinary purchase. Otherwise `kind` says which change it
    is. An `upgrade`: `charge_now_minor` is charged at purchase (the share of the current period left ×
    (new period price − the held tier's renewal), each share half-up; a difference under 1.00 is waived
    and reported in `waived_minor`), the held tier stops, and the new tier renews at `renewal_minor` on
    `renews_on` — the held tier's own day, term and currency; `POST /v1/extras/{code}/purchase` charges
    exactly this. A `downgrade` is never bought now: it is chosen for the renewal with `POST
    /v1/extras/{code}/tier-change` (nothing is charged; `charge_now_minor` is 0), and on `renews_on` it
    replaces the held tier and bills `renewal_minor` in its place. `scheduled` says whether this tier is
    already chosen; `scheduled_code` names whichever tier is.

    Args:
        code (str):
        site_id (UUID | Unset):
        mailbox_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ExtraTierChangeEnvelope
    """

    return sync_detailed(
        code=code,
        client=client,
        site_id=site_id,
        mailbox_id=mailbox_id,
    ).parsed


async def asyncio_detailed(
    code: str,
    *,
    client: AuthenticatedClient | Client,
    site_id: UUID | Unset = UNSET,
    mailbox_id: UUID | Unset = UNSET,
) -> Response[Error | ExtraTierChangeEnvelope]:
    """What choosing this SEO tool tier would do to the tier already held.

     Q321 (V1 parity, `zinnseo/pricing.py`). `tier_change` is `null` when the organisation holds no other
    tier of the same SEO tool — buying is an ordinary purchase. Otherwise `kind` says which change it
    is. An `upgrade`: `charge_now_minor` is charged at purchase (the share of the current period left ×
    (new period price − the held tier's renewal), each share half-up; a difference under 1.00 is waived
    and reported in `waived_minor`), the held tier stops, and the new tier renews at `renewal_minor` on
    `renews_on` — the held tier's own day, term and currency; `POST /v1/extras/{code}/purchase` charges
    exactly this. A `downgrade` is never bought now: it is chosen for the renewal with `POST
    /v1/extras/{code}/tier-change` (nothing is charged; `charge_now_minor` is 0), and on `renews_on` it
    replaces the held tier and bills `renewal_minor` in its place. `scheduled` says whether this tier is
    already chosen; `scheduled_code` names whichever tier is.

    Args:
        code (str):
        site_id (UUID | Unset):
        mailbox_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ExtraTierChangeEnvelope]
    """

    kwargs = _get_kwargs(
        code=code,
        site_id=site_id,
        mailbox_id=mailbox_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    code: str,
    *,
    client: AuthenticatedClient | Client,
    site_id: UUID | Unset = UNSET,
    mailbox_id: UUID | Unset = UNSET,
) -> Error | ExtraTierChangeEnvelope | None:
    """What choosing this SEO tool tier would do to the tier already held.

     Q321 (V1 parity, `zinnseo/pricing.py`). `tier_change` is `null` when the organisation holds no other
    tier of the same SEO tool — buying is an ordinary purchase. Otherwise `kind` says which change it
    is. An `upgrade`: `charge_now_minor` is charged at purchase (the share of the current period left ×
    (new period price − the held tier's renewal), each share half-up; a difference under 1.00 is waived
    and reported in `waived_minor`), the held tier stops, and the new tier renews at `renewal_minor` on
    `renews_on` — the held tier's own day, term and currency; `POST /v1/extras/{code}/purchase` charges
    exactly this. A `downgrade` is never bought now: it is chosen for the renewal with `POST
    /v1/extras/{code}/tier-change` (nothing is charged; `charge_now_minor` is 0), and on `renews_on` it
    replaces the held tier and bills `renewal_minor` in its place. `scheduled` says whether this tier is
    already chosen; `scheduled_code` names whichever tier is.

    Args:
        code (str):
        site_id (UUID | Unset):
        mailbox_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ExtraTierChangeEnvelope
    """

    return (
        await asyncio_detailed(
            code=code,
            client=client,
            site_id=site_id,
            mailbox_id=mailbox_id,
        )
    ).parsed
