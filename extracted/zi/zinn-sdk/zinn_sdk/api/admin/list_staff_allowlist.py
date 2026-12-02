from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.staff_allowlist_list import StaffAllowlistList
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/access/allowlist",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | StaffAllowlistList | None:
    if response.status_code == 200:
        response_200 = StaffAllowlistList.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
) -> Response[Error | StaffAllowlistList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | StaffAllowlistList]:
    """The e-mail addresses and domains that may reach the staff estate (staff).

     The membership of the `Zinn® Staff` Cloudflare Access group, which gates Grafana, Argo CD, Vault,
    the CMS and the worker panels. Each entry is either one `email` or an `email_domain` admitting
    everyone with a mailbox on it.

    `protected` entries cannot be removed through this API — the owner's address and the company domain
    — so the console renders them without a delete control rather than offering one that always fails.

    ⛔ This does **not** cover the Kubernetes API or the six cluster-node SSH applications. Those carry a
    literal `office@zinndigital.com` policy because a shell on a control-plane node is root on the
    platform; widening that requires a code change and a PR. An unconfigured or unreachable Cloudflare
    is a `503`, never an empty list. Requires staff + `platform.access.allowlist.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StaffAllowlistList]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | StaffAllowlistList | None:
    """The e-mail addresses and domains that may reach the staff estate (staff).

     The membership of the `Zinn® Staff` Cloudflare Access group, which gates Grafana, Argo CD, Vault,
    the CMS and the worker panels. Each entry is either one `email` or an `email_domain` admitting
    everyone with a mailbox on it.

    `protected` entries cannot be removed through this API — the owner's address and the company domain
    — so the console renders them without a delete control rather than offering one that always fails.

    ⛔ This does **not** cover the Kubernetes API or the six cluster-node SSH applications. Those carry a
    literal `office@zinndigital.com` policy because a shell on a control-plane node is root on the
    platform; widening that requires a code change and a PR. An unconfigured or unreachable Cloudflare
    is a `503`, never an empty list. Requires staff + `platform.access.allowlist.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StaffAllowlistList
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | StaffAllowlistList]:
    """The e-mail addresses and domains that may reach the staff estate (staff).

     The membership of the `Zinn® Staff` Cloudflare Access group, which gates Grafana, Argo CD, Vault,
    the CMS and the worker panels. Each entry is either one `email` or an `email_domain` admitting
    everyone with a mailbox on it.

    `protected` entries cannot be removed through this API — the owner's address and the company domain
    — so the console renders them without a delete control rather than offering one that always fails.

    ⛔ This does **not** cover the Kubernetes API or the six cluster-node SSH applications. Those carry a
    literal `office@zinndigital.com` policy because a shell on a control-plane node is root on the
    platform; widening that requires a code change and a PR. An unconfigured or unreachable Cloudflare
    is a `503`, never an empty list. Requires staff + `platform.access.allowlist.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StaffAllowlistList]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | StaffAllowlistList | None:
    """The e-mail addresses and domains that may reach the staff estate (staff).

     The membership of the `Zinn® Staff` Cloudflare Access group, which gates Grafana, Argo CD, Vault,
    the CMS and the worker panels. Each entry is either one `email` or an `email_domain` admitting
    everyone with a mailbox on it.

    `protected` entries cannot be removed through this API — the owner's address and the company domain
    — so the console renders them without a delete control rather than offering one that always fails.

    ⛔ This does **not** cover the Kubernetes API or the six cluster-node SSH applications. Those carry a
    literal `office@zinndigital.com` policy because a shell on a control-plane node is root on the
    platform; widening that requires a code change and a PR. An unconfigured or unreachable Cloudflare
    is a `503`, never an empty list. Requires staff + `platform.access.allowlist.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StaffAllowlistList
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
