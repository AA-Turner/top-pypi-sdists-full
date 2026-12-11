from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.seo_autopilot_brand_intake import SeoAutopilotBrandIntake
from ...models.seo_autopilot_brand_intake_input import SeoAutopilotBrandIntakeInput
from ...types import Response


def _get_kwargs(
    brand_id: UUID,
    *,
    body: SeoAutopilotBrandIntakeInput,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/seo-autopilot/brands/{brand_id}/intake".format(
            brand_id=quote(str(brand_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SeoAutopilotBrandIntake | None:
    if response.status_code == 200:
        response_200 = SeoAutopilotBrandIntake.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SeoAutopilotBrandIntake]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    brand_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SeoAutopilotBrandIntakeInput,
) -> Response[Error | SeoAutopilotBrandIntake]:
    """Save intake answers (the fields sent; the rest are kept).

     Saves the fields sent and answers the full intake. An empty value clears a field. An unknown or
    invalid field is a `422` naming it (a logo or social link must be `https://`, the founding year
    between 1800 and this year, at most 3 client references and 3 highlights). When every required
    answer is in, `completed_at` is stamped and the "finish your details" reminder e-mails stop. Audit-
    logged. Spends nothing.

    Args:
        brand_id (UUID):
        body (SeoAutopilotBrandIntakeInput): DAY-1160. Any subset; an empty value clears the
            field.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoAutopilotBrandIntake]
    """

    kwargs = _get_kwargs(
        brand_id=brand_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    brand_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SeoAutopilotBrandIntakeInput,
) -> Error | SeoAutopilotBrandIntake | None:
    """Save intake answers (the fields sent; the rest are kept).

     Saves the fields sent and answers the full intake. An empty value clears a field. An unknown or
    invalid field is a `422` naming it (a logo or social link must be `https://`, the founding year
    between 1800 and this year, at most 3 client references and 3 highlights). When every required
    answer is in, `completed_at` is stamped and the "finish your details" reminder e-mails stop. Audit-
    logged. Spends nothing.

    Args:
        brand_id (UUID):
        body (SeoAutopilotBrandIntakeInput): DAY-1160. Any subset; an empty value clears the
            field.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoAutopilotBrandIntake
    """

    return sync_detailed(
        brand_id=brand_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    brand_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SeoAutopilotBrandIntakeInput,
) -> Response[Error | SeoAutopilotBrandIntake]:
    """Save intake answers (the fields sent; the rest are kept).

     Saves the fields sent and answers the full intake. An empty value clears a field. An unknown or
    invalid field is a `422` naming it (a logo or social link must be `https://`, the founding year
    between 1800 and this year, at most 3 client references and 3 highlights). When every required
    answer is in, `completed_at` is stamped and the "finish your details" reminder e-mails stop. Audit-
    logged. Spends nothing.

    Args:
        brand_id (UUID):
        body (SeoAutopilotBrandIntakeInput): DAY-1160. Any subset; an empty value clears the
            field.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoAutopilotBrandIntake]
    """

    kwargs = _get_kwargs(
        brand_id=brand_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    brand_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SeoAutopilotBrandIntakeInput,
) -> Error | SeoAutopilotBrandIntake | None:
    """Save intake answers (the fields sent; the rest are kept).

     Saves the fields sent and answers the full intake. An empty value clears a field. An unknown or
    invalid field is a `422` naming it (a logo or social link must be `https://`, the founding year
    between 1800 and this year, at most 3 client references and 3 highlights). When every required
    answer is in, `completed_at` is stamped and the "finish your details" reminder e-mails stop. Audit-
    logged. Spends nothing.

    Args:
        brand_id (UUID):
        body (SeoAutopilotBrandIntakeInput): DAY-1160. Any subset; an empty value clears the
            field.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoAutopilotBrandIntake
    """

    return (
        await asyncio_detailed(
            brand_id=brand_id,
            client=client,
            body=body,
        )
    ).parsed
