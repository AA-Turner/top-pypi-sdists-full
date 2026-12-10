from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.partner_domain_mailboxes import PartnerDomainMailboxes
from ...models.partner_domain_mailboxes_request import PartnerDomainMailboxesRequest
from ...types import Response


def _get_kwargs(
    external_id: str,
    fqdn: str,
    *,
    body: PartnerDomainMailboxesRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/partner/customers/{external_id}/domains/{fqdn}/mailboxes".format(
            external_id=quote(str(external_id), safe=""),
            fqdn=quote(str(fqdn), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PartnerDomainMailboxes | None:
    if response.status_code == 200:
        response_200 = PartnerDomainMailboxes.from_dict(response.json())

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
) -> Response[Error | PartnerDomainMailboxes]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    external_id: str,
    fqdn: str,
    *,
    client: AuthenticatedClient | Client,
    body: PartnerDomainMailboxesRequest,
) -> Response[Error | PartnerDomainMailboxes]:
    """Ask for mailboxes on a domain your customer bought; we make them when its mail is live.

     Call it right after `createPartnerDomainOrder` returns `201` (before payment is fine), or at any
    time for a domain the customer already holds with us. Every domain we register gets its DNS zone,
    mail DNS (MX, SPF, DKIM, DMARC, MTA-STS) and free email (up to 10 mailboxes, 10 GB each)
    automatically; this names the mailboxes. As soon as the domain's mail is live each mailbox is
    created and its owner is e-mailed a single-use set-password link (valid 7 days, in `locale`, in the
    customer's brand) at `set_password_email`. ⛔ No password is ever returned, stored or mailed — the
    link is the only way in. Idempotent: the same body changes nothing; a mailbox is never removed by
    leaving it out; a changed `set_password_email` applies until its link is sent. Refused with `422`
    (`details[].code`): `invalid_fqdn`, `required`, `too_many` (more than 10 on the domain),
    `invalid_local`, `duplicate_local`, `invalid_email`, `email_on_same_domain` (the address must
    already work today), `fqdn_not_yours`. Requires `partner.domains`.

    Args:
        external_id (str):
        fqdn (str):
        body (PartnerDomainMailboxesRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerDomainMailboxes]
    """

    kwargs = _get_kwargs(
        external_id=external_id,
        fqdn=fqdn,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    external_id: str,
    fqdn: str,
    *,
    client: AuthenticatedClient | Client,
    body: PartnerDomainMailboxesRequest,
) -> Error | PartnerDomainMailboxes | None:
    """Ask for mailboxes on a domain your customer bought; we make them when its mail is live.

     Call it right after `createPartnerDomainOrder` returns `201` (before payment is fine), or at any
    time for a domain the customer already holds with us. Every domain we register gets its DNS zone,
    mail DNS (MX, SPF, DKIM, DMARC, MTA-STS) and free email (up to 10 mailboxes, 10 GB each)
    automatically; this names the mailboxes. As soon as the domain's mail is live each mailbox is
    created and its owner is e-mailed a single-use set-password link (valid 7 days, in `locale`, in the
    customer's brand) at `set_password_email`. ⛔ No password is ever returned, stored or mailed — the
    link is the only way in. Idempotent: the same body changes nothing; a mailbox is never removed by
    leaving it out; a changed `set_password_email` applies until its link is sent. Refused with `422`
    (`details[].code`): `invalid_fqdn`, `required`, `too_many` (more than 10 on the domain),
    `invalid_local`, `duplicate_local`, `invalid_email`, `email_on_same_domain` (the address must
    already work today), `fqdn_not_yours`. Requires `partner.domains`.

    Args:
        external_id (str):
        fqdn (str):
        body (PartnerDomainMailboxesRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerDomainMailboxes
    """

    return sync_detailed(
        external_id=external_id,
        fqdn=fqdn,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    external_id: str,
    fqdn: str,
    *,
    client: AuthenticatedClient | Client,
    body: PartnerDomainMailboxesRequest,
) -> Response[Error | PartnerDomainMailboxes]:
    """Ask for mailboxes on a domain your customer bought; we make them when its mail is live.

     Call it right after `createPartnerDomainOrder` returns `201` (before payment is fine), or at any
    time for a domain the customer already holds with us. Every domain we register gets its DNS zone,
    mail DNS (MX, SPF, DKIM, DMARC, MTA-STS) and free email (up to 10 mailboxes, 10 GB each)
    automatically; this names the mailboxes. As soon as the domain's mail is live each mailbox is
    created and its owner is e-mailed a single-use set-password link (valid 7 days, in `locale`, in the
    customer's brand) at `set_password_email`. ⛔ No password is ever returned, stored or mailed — the
    link is the only way in. Idempotent: the same body changes nothing; a mailbox is never removed by
    leaving it out; a changed `set_password_email` applies until its link is sent. Refused with `422`
    (`details[].code`): `invalid_fqdn`, `required`, `too_many` (more than 10 on the domain),
    `invalid_local`, `duplicate_local`, `invalid_email`, `email_on_same_domain` (the address must
    already work today), `fqdn_not_yours`. Requires `partner.domains`.

    Args:
        external_id (str):
        fqdn (str):
        body (PartnerDomainMailboxesRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerDomainMailboxes]
    """

    kwargs = _get_kwargs(
        external_id=external_id,
        fqdn=fqdn,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    external_id: str,
    fqdn: str,
    *,
    client: AuthenticatedClient | Client,
    body: PartnerDomainMailboxesRequest,
) -> Error | PartnerDomainMailboxes | None:
    """Ask for mailboxes on a domain your customer bought; we make them when its mail is live.

     Call it right after `createPartnerDomainOrder` returns `201` (before payment is fine), or at any
    time for a domain the customer already holds with us. Every domain we register gets its DNS zone,
    mail DNS (MX, SPF, DKIM, DMARC, MTA-STS) and free email (up to 10 mailboxes, 10 GB each)
    automatically; this names the mailboxes. As soon as the domain's mail is live each mailbox is
    created and its owner is e-mailed a single-use set-password link (valid 7 days, in `locale`, in the
    customer's brand) at `set_password_email`. ⛔ No password is ever returned, stored or mailed — the
    link is the only way in. Idempotent: the same body changes nothing; a mailbox is never removed by
    leaving it out; a changed `set_password_email` applies until its link is sent. Refused with `422`
    (`details[].code`): `invalid_fqdn`, `required`, `too_many` (more than 10 on the domain),
    `invalid_local`, `duplicate_local`, `invalid_email`, `email_on_same_domain` (the address must
    already work today), `fqdn_not_yours`. Requires `partner.domains`.

    Args:
        external_id (str):
        fqdn (str):
        body (PartnerDomainMailboxesRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerDomainMailboxes
    """

    return (
        await asyncio_detailed(
            external_id=external_id,
            fqdn=fqdn,
            client=client,
            body=body,
        )
    ).parsed
