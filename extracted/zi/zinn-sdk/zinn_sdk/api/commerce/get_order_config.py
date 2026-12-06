from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.order_config import OrderConfig
from ...types import UNSET, Response, Unset


def _get_kwargs(
    plan_code: str,
    *,
    locale: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["locale"] = locale

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/order/config/{plan_code}".format(
            plan_code=quote(str(plan_code), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | OrderConfig | None:
    if response.status_code == 200:
        response_200 = OrderConfig.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | OrderConfig]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    plan_code: str,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Response[Error | OrderConfig]:
    """Everything a signed-in customer configures for one plan.

     The in-app twin of `getPublicOrderConfig`, and it reads the **same** function: two computations of
    "what can I configure on this plan" is how the public funnel and the console come to disagree about
    whether a plan includes a free domain.

    The one real difference is why this route exists: it includes the product lines the owner ruled
    sellable **only inside the app** (email for an external domain, 2026-08-16), which are absent from
    every anonymous surface. It is a separate authenticated route rather than a query parameter, because
    a parameter an anonymous caller can set is not a visibility control.

    Authenticated but not tenant-scoped: the answer is a statement about what the platform sells, not
    about the caller's estate. Requires `billing.view`.

    Args:
        plan_code (str):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OrderConfig]
    """

    kwargs = _get_kwargs(
        plan_code=plan_code,
        locale=locale,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    plan_code: str,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Error | OrderConfig | None:
    """Everything a signed-in customer configures for one plan.

     The in-app twin of `getPublicOrderConfig`, and it reads the **same** function: two computations of
    "what can I configure on this plan" is how the public funnel and the console come to disagree about
    whether a plan includes a free domain.

    The one real difference is why this route exists: it includes the product lines the owner ruled
    sellable **only inside the app** (email for an external domain, 2026-08-16), which are absent from
    every anonymous surface. It is a separate authenticated route rather than a query parameter, because
    a parameter an anonymous caller can set is not a visibility control.

    Authenticated but not tenant-scoped: the answer is a statement about what the platform sells, not
    about the caller's estate. Requires `billing.view`.

    Args:
        plan_code (str):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OrderConfig
    """

    return sync_detailed(
        plan_code=plan_code,
        client=client,
        locale=locale,
    ).parsed


async def asyncio_detailed(
    plan_code: str,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Response[Error | OrderConfig]:
    """Everything a signed-in customer configures for one plan.

     The in-app twin of `getPublicOrderConfig`, and it reads the **same** function: two computations of
    "what can I configure on this plan" is how the public funnel and the console come to disagree about
    whether a plan includes a free domain.

    The one real difference is why this route exists: it includes the product lines the owner ruled
    sellable **only inside the app** (email for an external domain, 2026-08-16), which are absent from
    every anonymous surface. It is a separate authenticated route rather than a query parameter, because
    a parameter an anonymous caller can set is not a visibility control.

    Authenticated but not tenant-scoped: the answer is a statement about what the platform sells, not
    about the caller's estate. Requires `billing.view`.

    Args:
        plan_code (str):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OrderConfig]
    """

    kwargs = _get_kwargs(
        plan_code=plan_code,
        locale=locale,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    plan_code: str,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Error | OrderConfig | None:
    """Everything a signed-in customer configures for one plan.

     The in-app twin of `getPublicOrderConfig`, and it reads the **same** function: two computations of
    "what can I configure on this plan" is how the public funnel and the console come to disagree about
    whether a plan includes a free domain.

    The one real difference is why this route exists: it includes the product lines the owner ruled
    sellable **only inside the app** (email for an external domain, 2026-08-16), which are absent from
    every anonymous surface. It is a separate authenticated route rather than a query parameter, because
    a parameter an anonymous caller can set is not a visibility control.

    Authenticated but not tenant-scoped: the answer is a statement about what the platform sells, not
    about the caller's estate. Requires `billing.view`.

    Args:
        plan_code (str):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OrderConfig
    """

    return (
        await asyncio_detailed(
            plan_code=plan_code,
            client=client,
            locale=locale,
        )
    ).parsed
