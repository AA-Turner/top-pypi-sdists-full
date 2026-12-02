from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_ai_model_price_refresh import AdminAiModelPriceRefresh
from ...models.error import Error
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/ai/model-prices/refresh",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminAiModelPriceRefresh | Error | None:
    if response.status_code == 200:
        response_200 = AdminAiModelPriceRefresh.from_dict(response.json())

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

    if response.status_code == 502:
        response_502 = Error.from_dict(response.json())

        return response_502

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdminAiModelPriceRefresh | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminAiModelPriceRefresh | Error]:
    """Re-read published AI model pricing now (staff).

     Runs the same refresh the nightly model-catalogue pass runs. It fills what no operator has set by
    hand, moves the capture date on figures that have not changed — *"we checked today and it is the
    same"* is a different fact from *"nobody has checked since August"* — and **never overwrites an
    operator's figure**: a vendor price that disagrees with one is recorded on the row and returned in
    `operator_disagreements` for a human to settle.

    Answers `502` when the published pricing could not be read, rather than `200` with an empty result:
    a refresh that "succeeded" having read nothing is how a table stays stale while an operator believes
    it is being maintained. Requires staff + `plans.edit`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminAiModelPriceRefresh | Error]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> AdminAiModelPriceRefresh | Error | None:
    """Re-read published AI model pricing now (staff).

     Runs the same refresh the nightly model-catalogue pass runs. It fills what no operator has set by
    hand, moves the capture date on figures that have not changed — *"we checked today and it is the
    same"* is a different fact from *"nobody has checked since August"* — and **never overwrites an
    operator's figure**: a vendor price that disagrees with one is recorded on the row and returned in
    `operator_disagreements` for a human to settle.

    Answers `502` when the published pricing could not be read, rather than `200` with an empty result:
    a refresh that "succeeded" having read nothing is how a table stays stale while an operator believes
    it is being maintained. Requires staff + `plans.edit`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminAiModelPriceRefresh | Error
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminAiModelPriceRefresh | Error]:
    """Re-read published AI model pricing now (staff).

     Runs the same refresh the nightly model-catalogue pass runs. It fills what no operator has set by
    hand, moves the capture date on figures that have not changed — *"we checked today and it is the
    same"* is a different fact from *"nobody has checked since August"* — and **never overwrites an
    operator's figure**: a vendor price that disagrees with one is recorded on the row and returned in
    `operator_disagreements` for a human to settle.

    Answers `502` when the published pricing could not be read, rather than `200` with an empty result:
    a refresh that "succeeded" having read nothing is how a table stays stale while an operator believes
    it is being maintained. Requires staff + `plans.edit`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminAiModelPriceRefresh | Error]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> AdminAiModelPriceRefresh | Error | None:
    """Re-read published AI model pricing now (staff).

     Runs the same refresh the nightly model-catalogue pass runs. It fills what no operator has set by
    hand, moves the capture date on figures that have not changed — *"we checked today and it is the
    same"* is a different fact from *"nobody has checked since August"* — and **never overwrites an
    operator's figure**: a vendor price that disagrees with one is recorded on the row and returned in
    `operator_disagreements` for a human to settle.

    Answers `502` when the published pricing could not be read, rather than `200` with an empty result:
    a refresh that "succeeded" having read nothing is how a table stays stale while an operator believes
    it is being maintained. Requires staff + `plans.edit`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminAiModelPriceRefresh | Error
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
