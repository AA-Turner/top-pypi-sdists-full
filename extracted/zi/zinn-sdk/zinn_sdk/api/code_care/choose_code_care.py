from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.code_care_choose import CodeCareChoose
from ...models.code_care_choose_result import CodeCareChooseResult
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: CodeCareChoose,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/code-care",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> CodeCareChooseResult | Error | None:
    if response.status_code == 200:
        response_200 = CodeCareChooseResult.from_dict(response.json())

        return response_200

    if response.status_code == 201:
        response_201 = CodeCareChooseResult.from_dict(response.json())

        return response_201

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
) -> Response[CodeCareChooseResult | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CodeCareChoose,
) -> Response[CodeCareChooseResult | Error]:
    """Buy Code Care, or move to another tier.

     Buys the tier through the ordinary add-on purchase (charge, tax as a human professional service,
    invoice). A higher tier takes effect at once and charges the pro-rata difference; a lower tier is
    scheduled for the renewal and charges nothing now (`scheduled: true`). There is a 3-month minimum
    term. `PAYMENT_METHOD_REQUIRED` carries `error.payment`, the order to settle on-session, exactly as
    the add-on checkout does. Requires `billing.payment.manage`.

    Args:
        body (CodeCareChoose):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CodeCareChooseResult | Error]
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
    body: CodeCareChoose,
) -> CodeCareChooseResult | Error | None:
    """Buy Code Care, or move to another tier.

     Buys the tier through the ordinary add-on purchase (charge, tax as a human professional service,
    invoice). A higher tier takes effect at once and charges the pro-rata difference; a lower tier is
    scheduled for the renewal and charges nothing now (`scheduled: true`). There is a 3-month minimum
    term. `PAYMENT_METHOD_REQUIRED` carries `error.payment`, the order to settle on-session, exactly as
    the add-on checkout does. Requires `billing.payment.manage`.

    Args:
        body (CodeCareChoose):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CodeCareChooseResult | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CodeCareChoose,
) -> Response[CodeCareChooseResult | Error]:
    """Buy Code Care, or move to another tier.

     Buys the tier through the ordinary add-on purchase (charge, tax as a human professional service,
    invoice). A higher tier takes effect at once and charges the pro-rata difference; a lower tier is
    scheduled for the renewal and charges nothing now (`scheduled: true`). There is a 3-month minimum
    term. `PAYMENT_METHOD_REQUIRED` carries `error.payment`, the order to settle on-session, exactly as
    the add-on checkout does. Requires `billing.payment.manage`.

    Args:
        body (CodeCareChoose):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CodeCareChooseResult | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: CodeCareChoose,
) -> CodeCareChooseResult | Error | None:
    """Buy Code Care, or move to another tier.

     Buys the tier through the ordinary add-on purchase (charge, tax as a human professional service,
    invoice). A higher tier takes effect at once and charges the pro-rata difference; a lower tier is
    scheduled for the renewal and charges nothing now (`scheduled: true`). There is a 3-month minimum
    term. `PAYMENT_METHOD_REQUIRED` carries `error.payment`, the order to settle on-session, exactly as
    the add-on checkout does. Requires `billing.payment.manage`.

    Args:
        body (CodeCareChoose):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CodeCareChooseResult | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
