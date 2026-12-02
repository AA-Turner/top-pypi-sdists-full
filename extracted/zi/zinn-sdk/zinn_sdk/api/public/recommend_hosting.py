from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.hosting_finder_request import HostingFinderRequest
from ...models.recommend_hosting_response_200 import RecommendHostingResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: HostingFinderRequest,
    currency: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    params["currency"] = currency

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/order/recommend",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | RecommendHostingResponse200 | None:
    if response.status_code == 200:
        response_200 = RecommendHostingResponse200.from_dict(response.json())

        return response_200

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
) -> Response[Error | RecommendHostingResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: HostingFinderRequest,
    currency: str | Unset = UNSET,
) -> Response[Error | RecommendHostingResponse200]:
    """Recommend hosting from the guided form's answers, with the reasoning.

     Owner, 2026-09-09: *"maybe we also need some smart hosting finder, where they can complete a form
    type thing to choose what they need like cms, if for pbn, and some other questions and then we
    recommend them the hosting they need with options on it etc"*.

    **Computed from entitlements, never from a mapping.** A hardcoded `{"wordpress": "some_plan"}` table
    is right on the day it is written and wrong the first time a plan is renamed, repriced or retired —
    and it fails silently, recommending a plan the visitor then cannot buy. Every rule reads a number
    off the plan they would actually receive.

    A plan that cannot meet a **stated hard requirement** — fewer sites than asked for, no SSH when SSH
    was asked for, no footprint promise when the answer was PBN — is dropped rather than ranked lower.
    So is a plan of the wrong KIND for the answer: a plan built for one application never answers
    another, a WordPress-only plan (Zinn® Managed WordPress) answers only a WordPress or WooCommerce
    answer, and a database plan is never hosting for a site. Everything else that does not fit comes
    back as a `caveat` on a plan that is still offered: a finder that returns nothing because every plan
    is a pound over budget has answered nobody's question.

    `reasons` and `caveats` are **machine codes**, never sentences: we serve 58 languages and every
    surface renders its own copy, so an English string minted here would reach an Arabic page inside an
    RTL document.

    A POST that writes nothing. It is a POST because the answers are a structured body, and because a
    visitor's traffic, budget and site count do not belong in a URL that proxies, logs and `Referer`
    headers all carry.

    Args:
        currency (str | Unset):
        body (HostingFinderRequest): The guided form's answers. **Every field is optional** — a
            half-filled form is a real and common answer, and refusing it would put a wall in front of
            the recommendation the form exists to give.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RecommendHostingResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
        currency=currency,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: HostingFinderRequest,
    currency: str | Unset = UNSET,
) -> Error | RecommendHostingResponse200 | None:
    """Recommend hosting from the guided form's answers, with the reasoning.

     Owner, 2026-09-09: *"maybe we also need some smart hosting finder, where they can complete a form
    type thing to choose what they need like cms, if for pbn, and some other questions and then we
    recommend them the hosting they need with options on it etc"*.

    **Computed from entitlements, never from a mapping.** A hardcoded `{"wordpress": "some_plan"}` table
    is right on the day it is written and wrong the first time a plan is renamed, repriced or retired —
    and it fails silently, recommending a plan the visitor then cannot buy. Every rule reads a number
    off the plan they would actually receive.

    A plan that cannot meet a **stated hard requirement** — fewer sites than asked for, no SSH when SSH
    was asked for, no footprint promise when the answer was PBN — is dropped rather than ranked lower.
    So is a plan of the wrong KIND for the answer: a plan built for one application never answers
    another, a WordPress-only plan (Zinn® Managed WordPress) answers only a WordPress or WooCommerce
    answer, and a database plan is never hosting for a site. Everything else that does not fit comes
    back as a `caveat` on a plan that is still offered: a finder that returns nothing because every plan
    is a pound over budget has answered nobody's question.

    `reasons` and `caveats` are **machine codes**, never sentences: we serve 58 languages and every
    surface renders its own copy, so an English string minted here would reach an Arabic page inside an
    RTL document.

    A POST that writes nothing. It is a POST because the answers are a structured body, and because a
    visitor's traffic, budget and site count do not belong in a URL that proxies, logs and `Referer`
    headers all carry.

    Args:
        currency (str | Unset):
        body (HostingFinderRequest): The guided form's answers. **Every field is optional** — a
            half-filled form is a real and common answer, and refusing it would put a wall in front of
            the recommendation the form exists to give.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RecommendHostingResponse200
    """

    return sync_detailed(
        client=client,
        body=body,
        currency=currency,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: HostingFinderRequest,
    currency: str | Unset = UNSET,
) -> Response[Error | RecommendHostingResponse200]:
    """Recommend hosting from the guided form's answers, with the reasoning.

     Owner, 2026-09-09: *"maybe we also need some smart hosting finder, where they can complete a form
    type thing to choose what they need like cms, if for pbn, and some other questions and then we
    recommend them the hosting they need with options on it etc"*.

    **Computed from entitlements, never from a mapping.** A hardcoded `{"wordpress": "some_plan"}` table
    is right on the day it is written and wrong the first time a plan is renamed, repriced or retired —
    and it fails silently, recommending a plan the visitor then cannot buy. Every rule reads a number
    off the plan they would actually receive.

    A plan that cannot meet a **stated hard requirement** — fewer sites than asked for, no SSH when SSH
    was asked for, no footprint promise when the answer was PBN — is dropped rather than ranked lower.
    So is a plan of the wrong KIND for the answer: a plan built for one application never answers
    another, a WordPress-only plan (Zinn® Managed WordPress) answers only a WordPress or WooCommerce
    answer, and a database plan is never hosting for a site. Everything else that does not fit comes
    back as a `caveat` on a plan that is still offered: a finder that returns nothing because every plan
    is a pound over budget has answered nobody's question.

    `reasons` and `caveats` are **machine codes**, never sentences: we serve 58 languages and every
    surface renders its own copy, so an English string minted here would reach an Arabic page inside an
    RTL document.

    A POST that writes nothing. It is a POST because the answers are a structured body, and because a
    visitor's traffic, budget and site count do not belong in a URL that proxies, logs and `Referer`
    headers all carry.

    Args:
        currency (str | Unset):
        body (HostingFinderRequest): The guided form's answers. **Every field is optional** — a
            half-filled form is a real and common answer, and refusing it would put a wall in front of
            the recommendation the form exists to give.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RecommendHostingResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
        currency=currency,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: HostingFinderRequest,
    currency: str | Unset = UNSET,
) -> Error | RecommendHostingResponse200 | None:
    """Recommend hosting from the guided form's answers, with the reasoning.

     Owner, 2026-09-09: *"maybe we also need some smart hosting finder, where they can complete a form
    type thing to choose what they need like cms, if for pbn, and some other questions and then we
    recommend them the hosting they need with options on it etc"*.

    **Computed from entitlements, never from a mapping.** A hardcoded `{"wordpress": "some_plan"}` table
    is right on the day it is written and wrong the first time a plan is renamed, repriced or retired —
    and it fails silently, recommending a plan the visitor then cannot buy. Every rule reads a number
    off the plan they would actually receive.

    A plan that cannot meet a **stated hard requirement** — fewer sites than asked for, no SSH when SSH
    was asked for, no footprint promise when the answer was PBN — is dropped rather than ranked lower.
    So is a plan of the wrong KIND for the answer: a plan built for one application never answers
    another, a WordPress-only plan (Zinn® Managed WordPress) answers only a WordPress or WooCommerce
    answer, and a database plan is never hosting for a site. Everything else that does not fit comes
    back as a `caveat` on a plan that is still offered: a finder that returns nothing because every plan
    is a pound over budget has answered nobody's question.

    `reasons` and `caveats` are **machine codes**, never sentences: we serve 58 languages and every
    surface renders its own copy, so an English string minted here would reach an Arabic page inside an
    RTL document.

    A POST that writes nothing. It is a POST because the answers are a structured body, and because a
    visitor's traffic, budget and site count do not belong in a URL that proxies, logs and `Referer`
    headers all carry.

    Args:
        currency (str | Unset):
        body (HostingFinderRequest): The guided form's answers. **Every field is optional** — a
            half-filled form is a real and common answer, and refusing it would put a wall in front of
            the recommendation the form exists to give.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RecommendHostingResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            currency=currency,
        )
    ).parsed
