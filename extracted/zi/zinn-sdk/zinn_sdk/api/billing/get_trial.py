from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.trial_envelope import TrialEnvelope
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    product_line: str | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params["product_line"] = product_line

    params["locale"] = locale

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/trials",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | TrialEnvelope | None:
    if response.status_code == 200:
        response_200 = TrialEnvelope.from_dict(response.json())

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
) -> Response[Error | TrialEnvelope]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    product_line: str | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> Response[Error | TrialEnvelope]:
    """This organization's free trial, if it has one.

     Returns `{"data": null}` when there is no trial. ⛔ Not a `404`: "you have no trial" is an ordinary
    answer to this question and the dashboard renders an offer from it — a 404 would make the ordinary
    case look like an error.

    Args:
        org_id (UUID | Unset):
        product_line (str | Unset):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TrialEnvelope]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        product_line=product_line,
        locale=locale,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    product_line: str | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> Error | TrialEnvelope | None:
    """This organization's free trial, if it has one.

     Returns `{"data": null}` when there is no trial. ⛔ Not a `404`: "you have no trial" is an ordinary
    answer to this question and the dashboard renders an offer from it — a 404 would make the ordinary
    case look like an error.

    Args:
        org_id (UUID | Unset):
        product_line (str | Unset):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TrialEnvelope
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        product_line=product_line,
        locale=locale,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    product_line: str | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> Response[Error | TrialEnvelope]:
    """This organization's free trial, if it has one.

     Returns `{"data": null}` when there is no trial. ⛔ Not a `404`: "you have no trial" is an ordinary
    answer to this question and the dashboard renders an offer from it — a 404 would make the ordinary
    case look like an error.

    Args:
        org_id (UUID | Unset):
        product_line (str | Unset):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TrialEnvelope]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        product_line=product_line,
        locale=locale,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    product_line: str | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> Error | TrialEnvelope | None:
    """This organization's free trial, if it has one.

     Returns `{"data": null}` when there is no trial. ⛔ Not a `404`: "you have no trial" is an ordinary
    answer to this question and the dashboard renders an offer from it — a 404 would make the ordinary
    case look like an error.

    Args:
        org_id (UUID | Unset):
        product_line (str | Unset):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TrialEnvelope
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            product_line=product_line,
            locale=locale,
        )
    ).parsed
