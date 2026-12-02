from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.domain_check_request import DomainCheckRequest
from ...models.domain_check_result import DomainCheckResult
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: DomainCheckRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/domains/check",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | DomainCheckResult | Error | None:
    if response.status_code == 200:
        response_200 = DomainCheckResult.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if response.status_code == 503:
        response_503 = cast(Any, None)
        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Any | DomainCheckResult | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: DomainCheckRequest,
) -> Response[Any | DomainCheckResult | Error]:
    """Authority metrics for any domain, owned or not.

     Majestic Trust Flow, Citation Flow, referring domains and topical trust for a domain you are
    considering — it does not have to be one of yours. Gated on `sites.view` plus **two** entitlements,
    both asserted **before** the provider is called: every check spends a billed index-item unit against
    Zinn®'s shared subscription, so an organisation that cannot see the answer never costs one.

    The check is entitled, billed and stored for the organisation the caller selects (`X-Zinn-Org`,
    `?org_id=` or body `org_id`); a caller in more than one organisation who selects none gets `422`
    before the provider is called.

    ⛔ The two keys answer different questions and neither implies the other. `domain_checker` says the
    plan includes **this product** — a checker for a domain you do not own. `majestic_metrics` says the
    plan includes the **authority data**, and it also gates the SEO tab on domains you already own. A
    plan may sell figures on your own domains without selling a pre-purchase checker, so one key could
    not express both.

    ⭐ A cached reading inside its TTL is returned **without spending anything** — re-checking a domain
    from an hour ago is the commonest thing an operator does while comparing a shortlist. Pass `force`
    when you genuinely want a fresh number.

    ⛔ A malformed hostname is refused **locally**, with a 422. A pasted URL is normalised rather than
    rejected (that is what is actually in the clipboard), but an email address or a sentence never
    reaches the provider — every one that did would be a billed unit answering a question nobody asked.

    ⛔ `null` and `0` mean opposite things in the response: `null` is *the provider did not tell us*, `0`
    is *the provider said zero*. A brand-new domain genuinely has Trust Flow 0 and so does one nobody
    has ever crawled, and on a PBN that difference decides a purchase.

    **Metered per day.** Each check that reaches the provider spends one of the account's daily
    allowance, and the response carries the meter as it stands afterwards, plus `spent_lookup` saying
    whether this particular answer cost anything. A cached reading is free. Nothing is charged when the
    request fails — a provider outage, an unconfigured provider or a malformed domain all leave the
    allowance untouched.

    `429` means the daily allowance is used up: buy more with `POST /v1/seo/quota/top-up`, or wait for
    the reset at midnight UTC. That is distinct from `403`, which means this account may not use the
    checker at all — the plan does not include it, or the account is suspended or unpaid.

    Args:
        body (DomainCheckRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | DomainCheckResult | Error]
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
    body: DomainCheckRequest,
) -> Any | DomainCheckResult | Error | None:
    """Authority metrics for any domain, owned or not.

     Majestic Trust Flow, Citation Flow, referring domains and topical trust for a domain you are
    considering — it does not have to be one of yours. Gated on `sites.view` plus **two** entitlements,
    both asserted **before** the provider is called: every check spends a billed index-item unit against
    Zinn®'s shared subscription, so an organisation that cannot see the answer never costs one.

    The check is entitled, billed and stored for the organisation the caller selects (`X-Zinn-Org`,
    `?org_id=` or body `org_id`); a caller in more than one organisation who selects none gets `422`
    before the provider is called.

    ⛔ The two keys answer different questions and neither implies the other. `domain_checker` says the
    plan includes **this product** — a checker for a domain you do not own. `majestic_metrics` says the
    plan includes the **authority data**, and it also gates the SEO tab on domains you already own. A
    plan may sell figures on your own domains without selling a pre-purchase checker, so one key could
    not express both.

    ⭐ A cached reading inside its TTL is returned **without spending anything** — re-checking a domain
    from an hour ago is the commonest thing an operator does while comparing a shortlist. Pass `force`
    when you genuinely want a fresh number.

    ⛔ A malformed hostname is refused **locally**, with a 422. A pasted URL is normalised rather than
    rejected (that is what is actually in the clipboard), but an email address or a sentence never
    reaches the provider — every one that did would be a billed unit answering a question nobody asked.

    ⛔ `null` and `0` mean opposite things in the response: `null` is *the provider did not tell us*, `0`
    is *the provider said zero*. A brand-new domain genuinely has Trust Flow 0 and so does one nobody
    has ever crawled, and on a PBN that difference decides a purchase.

    **Metered per day.** Each check that reaches the provider spends one of the account's daily
    allowance, and the response carries the meter as it stands afterwards, plus `spent_lookup` saying
    whether this particular answer cost anything. A cached reading is free. Nothing is charged when the
    request fails — a provider outage, an unconfigured provider or a malformed domain all leave the
    allowance untouched.

    `429` means the daily allowance is used up: buy more with `POST /v1/seo/quota/top-up`, or wait for
    the reset at midnight UTC. That is distinct from `403`, which means this account may not use the
    checker at all — the plan does not include it, or the account is suspended or unpaid.

    Args:
        body (DomainCheckRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | DomainCheckResult | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: DomainCheckRequest,
) -> Response[Any | DomainCheckResult | Error]:
    """Authority metrics for any domain, owned or not.

     Majestic Trust Flow, Citation Flow, referring domains and topical trust for a domain you are
    considering — it does not have to be one of yours. Gated on `sites.view` plus **two** entitlements,
    both asserted **before** the provider is called: every check spends a billed index-item unit against
    Zinn®'s shared subscription, so an organisation that cannot see the answer never costs one.

    The check is entitled, billed and stored for the organisation the caller selects (`X-Zinn-Org`,
    `?org_id=` or body `org_id`); a caller in more than one organisation who selects none gets `422`
    before the provider is called.

    ⛔ The two keys answer different questions and neither implies the other. `domain_checker` says the
    plan includes **this product** — a checker for a domain you do not own. `majestic_metrics` says the
    plan includes the **authority data**, and it also gates the SEO tab on domains you already own. A
    plan may sell figures on your own domains without selling a pre-purchase checker, so one key could
    not express both.

    ⭐ A cached reading inside its TTL is returned **without spending anything** — re-checking a domain
    from an hour ago is the commonest thing an operator does while comparing a shortlist. Pass `force`
    when you genuinely want a fresh number.

    ⛔ A malformed hostname is refused **locally**, with a 422. A pasted URL is normalised rather than
    rejected (that is what is actually in the clipboard), but an email address or a sentence never
    reaches the provider — every one that did would be a billed unit answering a question nobody asked.

    ⛔ `null` and `0` mean opposite things in the response: `null` is *the provider did not tell us*, `0`
    is *the provider said zero*. A brand-new domain genuinely has Trust Flow 0 and so does one nobody
    has ever crawled, and on a PBN that difference decides a purchase.

    **Metered per day.** Each check that reaches the provider spends one of the account's daily
    allowance, and the response carries the meter as it stands afterwards, plus `spent_lookup` saying
    whether this particular answer cost anything. A cached reading is free. Nothing is charged when the
    request fails — a provider outage, an unconfigured provider or a malformed domain all leave the
    allowance untouched.

    `429` means the daily allowance is used up: buy more with `POST /v1/seo/quota/top-up`, or wait for
    the reset at midnight UTC. That is distinct from `403`, which means this account may not use the
    checker at all — the plan does not include it, or the account is suspended or unpaid.

    Args:
        body (DomainCheckRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | DomainCheckResult | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: DomainCheckRequest,
) -> Any | DomainCheckResult | Error | None:
    """Authority metrics for any domain, owned or not.

     Majestic Trust Flow, Citation Flow, referring domains and topical trust for a domain you are
    considering — it does not have to be one of yours. Gated on `sites.view` plus **two** entitlements,
    both asserted **before** the provider is called: every check spends a billed index-item unit against
    Zinn®'s shared subscription, so an organisation that cannot see the answer never costs one.

    The check is entitled, billed and stored for the organisation the caller selects (`X-Zinn-Org`,
    `?org_id=` or body `org_id`); a caller in more than one organisation who selects none gets `422`
    before the provider is called.

    ⛔ The two keys answer different questions and neither implies the other. `domain_checker` says the
    plan includes **this product** — a checker for a domain you do not own. `majestic_metrics` says the
    plan includes the **authority data**, and it also gates the SEO tab on domains you already own. A
    plan may sell figures on your own domains without selling a pre-purchase checker, so one key could
    not express both.

    ⭐ A cached reading inside its TTL is returned **without spending anything** — re-checking a domain
    from an hour ago is the commonest thing an operator does while comparing a shortlist. Pass `force`
    when you genuinely want a fresh number.

    ⛔ A malformed hostname is refused **locally**, with a 422. A pasted URL is normalised rather than
    rejected (that is what is actually in the clipboard), but an email address or a sentence never
    reaches the provider — every one that did would be a billed unit answering a question nobody asked.

    ⛔ `null` and `0` mean opposite things in the response: `null` is *the provider did not tell us*, `0`
    is *the provider said zero*. A brand-new domain genuinely has Trust Flow 0 and so does one nobody
    has ever crawled, and on a PBN that difference decides a purchase.

    **Metered per day.** Each check that reaches the provider spends one of the account's daily
    allowance, and the response carries the meter as it stands afterwards, plus `spent_lookup` saying
    whether this particular answer cost anything. A cached reading is free. Nothing is charged when the
    request fails — a provider outage, an unconfigured provider or a malformed domain all leave the
    allowance untouched.

    `429` means the daily allowance is used up: buy more with `POST /v1/seo/quota/top-up`, or wait for
    the reset at midnight UTC. That is distinct from `403`, which means this account may not use the
    checker at all — the plan does not include it, or the account is suspended or unpaid.

    Args:
        body (DomainCheckRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | DomainCheckResult | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
