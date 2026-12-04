from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.active_surveys import ActiveSurveys
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: str | Unset = UNSET,
    distinct_id: str | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["org_id"] = org_id

    params["distinct_id"] = distinct_id

    params["locale"] = locale

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/surveys/active",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> ActiveSurveys | Error | None:
    if response.status_code == 200:
        response_200 = ActiveSurveys.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ActiveSurveys | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: str | Unset = UNSET,
    distinct_id: str | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> Response[ActiveSurveys | Error]:
    """The surveys this organisation may currently be shown.

     Every decision ABOUT the customer is applied here, server-side, before a survey crosses the wire —
    good standing, the per-organisation kill switch, and archived or stopped surveys. The client is left
    with exactly the three things only it can know: which route it is on, whether this person has seen a
    survey recently, and the sampling die roll.

    P2-043: a survey this person (`distinct_id`) has already answered in this organisation is never
    returned again, on any device. With no `distinct_id` nothing is dropped for that reason (the person
    is unknown).

    ⛔ `available` is a first-class part of the answer. A survey store that is unconfigured, rate-limited
    or unreachable is NOT the same fact as "you have no surveys", and `surveys: []` on its own would
    tell the app every survey had been archived. On `available: false` the client keeps its previous
    answer. Requires `org.read`.

    Args:
        org_id (str | Unset):
        distinct_id (str | Unset):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ActiveSurveys | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        distinct_id=distinct_id,
        locale=locale,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: str | Unset = UNSET,
    distinct_id: str | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> ActiveSurveys | Error | None:
    """The surveys this organisation may currently be shown.

     Every decision ABOUT the customer is applied here, server-side, before a survey crosses the wire —
    good standing, the per-organisation kill switch, and archived or stopped surveys. The client is left
    with exactly the three things only it can know: which route it is on, whether this person has seen a
    survey recently, and the sampling die roll.

    P2-043: a survey this person (`distinct_id`) has already answered in this organisation is never
    returned again, on any device. With no `distinct_id` nothing is dropped for that reason (the person
    is unknown).

    ⛔ `available` is a first-class part of the answer. A survey store that is unconfigured, rate-limited
    or unreachable is NOT the same fact as "you have no surveys", and `surveys: []` on its own would
    tell the app every survey had been archived. On `available: false` the client keeps its previous
    answer. Requires `org.read`.

    Args:
        org_id (str | Unset):
        distinct_id (str | Unset):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ActiveSurveys | Error
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        distinct_id=distinct_id,
        locale=locale,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: str | Unset = UNSET,
    distinct_id: str | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> Response[ActiveSurveys | Error]:
    """The surveys this organisation may currently be shown.

     Every decision ABOUT the customer is applied here, server-side, before a survey crosses the wire —
    good standing, the per-organisation kill switch, and archived or stopped surveys. The client is left
    with exactly the three things only it can know: which route it is on, whether this person has seen a
    survey recently, and the sampling die roll.

    P2-043: a survey this person (`distinct_id`) has already answered in this organisation is never
    returned again, on any device. With no `distinct_id` nothing is dropped for that reason (the person
    is unknown).

    ⛔ `available` is a first-class part of the answer. A survey store that is unconfigured, rate-limited
    or unreachable is NOT the same fact as "you have no surveys", and `surveys: []` on its own would
    tell the app every survey had been archived. On `available: false` the client keeps its previous
    answer. Requires `org.read`.

    Args:
        org_id (str | Unset):
        distinct_id (str | Unset):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ActiveSurveys | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        distinct_id=distinct_id,
        locale=locale,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: str | Unset = UNSET,
    distinct_id: str | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> ActiveSurveys | Error | None:
    """The surveys this organisation may currently be shown.

     Every decision ABOUT the customer is applied here, server-side, before a survey crosses the wire —
    good standing, the per-organisation kill switch, and archived or stopped surveys. The client is left
    with exactly the three things only it can know: which route it is on, whether this person has seen a
    survey recently, and the sampling die roll.

    P2-043: a survey this person (`distinct_id`) has already answered in this organisation is never
    returned again, on any device. With no `distinct_id` nothing is dropped for that reason (the person
    is unknown).

    ⛔ `available` is a first-class part of the answer. A survey store that is unconfigured, rate-limited
    or unreachable is NOT the same fact as "you have no surveys", and `surveys: []` on its own would
    tell the app every survey had been archived. On `available: false` the client keeps its previous
    answer. Requires `org.read`.

    Args:
        org_id (str | Unset):
        distinct_id (str | Unset):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ActiveSurveys | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            distinct_id=distinct_id,
            locale=locale,
        )
    ).parsed
