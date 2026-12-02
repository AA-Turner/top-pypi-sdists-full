from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_tld_requirements_op import GetTldRequirementsOp
from ...models.tld_requirements_response import TldRequirementsResponse
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    tlds: str,
    op: GetTldRequirementsOp | Unset = GetTldRequirementsOp.REGISTER,
    currency: str | Unset = "USD",
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["tlds"] = tlds

    json_op: str | Unset = UNSET
    if not isinstance(op, Unset):
        json_op = op.value

    params["op"] = json_op

    params["currency"] = currency

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/public/domains/tld-requirements",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | TldRequirementsResponse | None:
    if response.status_code == 200:
        response_200 = TldRequirementsResponse.from_dict(response.json())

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
) -> Response[Error | TldRequirementsResponse]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    tlds: str,
    op: GetTldRequirementsOp | Unset = GetTldRequirementsOp.REGISTER,
    currency: str | Unset = "USD",
) -> Response[Error | TldRequirementsResponse]:
    """What each extension's registry demands before it will register a name.

     Q10. For each named extension: whether it can be ordered online, which registrant countries and
    entity types the registry accepts, and every extra field it demands (`registry_data` on checkout and
    on a partner order) — identity, tax, company or VAT numbers on the owner, extension data such as the
    `.us` nexus, domain fields such as the `.ca` legal type, and registry acceptances. Read from the
    registrar's own per-extension API specification and documentation, with the source and its date on
    every row. No account, no registrar call; cacheable for an hour.

    Args:
        tlds (str):
        op (GetTldRequirementsOp | Unset):  Default: GetTldRequirementsOp.REGISTER.
        currency (str | Unset):  Default: 'USD'.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TldRequirementsResponse]
    """

    kwargs = _get_kwargs(
        tlds=tlds,
        op=op,
        currency=currency,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    tlds: str,
    op: GetTldRequirementsOp | Unset = GetTldRequirementsOp.REGISTER,
    currency: str | Unset = "USD",
) -> Error | TldRequirementsResponse | None:
    """What each extension's registry demands before it will register a name.

     Q10. For each named extension: whether it can be ordered online, which registrant countries and
    entity types the registry accepts, and every extra field it demands (`registry_data` on checkout and
    on a partner order) — identity, tax, company or VAT numbers on the owner, extension data such as the
    `.us` nexus, domain fields such as the `.ca` legal type, and registry acceptances. Read from the
    registrar's own per-extension API specification and documentation, with the source and its date on
    every row. No account, no registrar call; cacheable for an hour.

    Args:
        tlds (str):
        op (GetTldRequirementsOp | Unset):  Default: GetTldRequirementsOp.REGISTER.
        currency (str | Unset):  Default: 'USD'.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TldRequirementsResponse
    """

    return sync_detailed(
        client=client,
        tlds=tlds,
        op=op,
        currency=currency,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    tlds: str,
    op: GetTldRequirementsOp | Unset = GetTldRequirementsOp.REGISTER,
    currency: str | Unset = "USD",
) -> Response[Error | TldRequirementsResponse]:
    """What each extension's registry demands before it will register a name.

     Q10. For each named extension: whether it can be ordered online, which registrant countries and
    entity types the registry accepts, and every extra field it demands (`registry_data` on checkout and
    on a partner order) — identity, tax, company or VAT numbers on the owner, extension data such as the
    `.us` nexus, domain fields such as the `.ca` legal type, and registry acceptances. Read from the
    registrar's own per-extension API specification and documentation, with the source and its date on
    every row. No account, no registrar call; cacheable for an hour.

    Args:
        tlds (str):
        op (GetTldRequirementsOp | Unset):  Default: GetTldRequirementsOp.REGISTER.
        currency (str | Unset):  Default: 'USD'.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TldRequirementsResponse]
    """

    kwargs = _get_kwargs(
        tlds=tlds,
        op=op,
        currency=currency,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    tlds: str,
    op: GetTldRequirementsOp | Unset = GetTldRequirementsOp.REGISTER,
    currency: str | Unset = "USD",
) -> Error | TldRequirementsResponse | None:
    """What each extension's registry demands before it will register a name.

     Q10. For each named extension: whether it can be ordered online, which registrant countries and
    entity types the registry accepts, and every extra field it demands (`registry_data` on checkout and
    on a partner order) — identity, tax, company or VAT numbers on the owner, extension data such as the
    `.us` nexus, domain fields such as the `.ca` legal type, and registry acceptances. Read from the
    registrar's own per-extension API specification and documentation, with the source and its date on
    every row. No account, no registrar call; cacheable for an hour.

    Args:
        tlds (str):
        op (GetTldRequirementsOp | Unset):  Default: GetTldRequirementsOp.REGISTER.
        currency (str | Unset):  Default: 'USD'.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TldRequirementsResponse
    """

    return (
        await asyncio_detailed(
            client=client,
            tlds=tlds,
            op=op,
            currency=currency,
        )
    ).parsed
