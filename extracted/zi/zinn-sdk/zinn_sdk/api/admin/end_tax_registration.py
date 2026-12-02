from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.tax_registration import TaxRegistration
from ...models.tax_registration_end import TaxRegistrationEnd
from ...types import Response


def _get_kwargs(
    registration_id: UUID,
    *,
    body: TaxRegistrationEnd,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/admin/accounting/tax/registrations/{registration_id}".format(
            registration_id=quote(str(registration_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | TaxRegistration | None:
    if response.status_code == 200:
        response_200 = TaxRegistration.from_dict(response.json())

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
) -> Response[Error | TaxRegistration]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    registration_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: TaxRegistrationEnd,
) -> Response[Error | TaxRegistration]:
    """End (or re-open) a VAT registration (staff).

     `effective_to` is the **only** editable field, and there is no delete. A registration that has
    already taxed invoices is part of the explanation for them; editing its number or start date would
    change that explanation without changing the immutable documents, and deleting it would remove the
    explanation entirely. Correct a wrong registration by ending it and adding the right one.

    Args:
        registration_id (UUID):
        body (TaxRegistrationEnd): The only mutation a registration accepts. Everything else about
            it is the explanation for invoices already issued under it, and those are immutable.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TaxRegistration]
    """

    kwargs = _get_kwargs(
        registration_id=registration_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    registration_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: TaxRegistrationEnd,
) -> Error | TaxRegistration | None:
    """End (or re-open) a VAT registration (staff).

     `effective_to` is the **only** editable field, and there is no delete. A registration that has
    already taxed invoices is part of the explanation for them; editing its number or start date would
    change that explanation without changing the immutable documents, and deleting it would remove the
    explanation entirely. Correct a wrong registration by ending it and adding the right one.

    Args:
        registration_id (UUID):
        body (TaxRegistrationEnd): The only mutation a registration accepts. Everything else about
            it is the explanation for invoices already issued under it, and those are immutable.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TaxRegistration
    """

    return sync_detailed(
        registration_id=registration_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    registration_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: TaxRegistrationEnd,
) -> Response[Error | TaxRegistration]:
    """End (or re-open) a VAT registration (staff).

     `effective_to` is the **only** editable field, and there is no delete. A registration that has
    already taxed invoices is part of the explanation for them; editing its number or start date would
    change that explanation without changing the immutable documents, and deleting it would remove the
    explanation entirely. Correct a wrong registration by ending it and adding the right one.

    Args:
        registration_id (UUID):
        body (TaxRegistrationEnd): The only mutation a registration accepts. Everything else about
            it is the explanation for invoices already issued under it, and those are immutable.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TaxRegistration]
    """

    kwargs = _get_kwargs(
        registration_id=registration_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    registration_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: TaxRegistrationEnd,
) -> Error | TaxRegistration | None:
    """End (or re-open) a VAT registration (staff).

     `effective_to` is the **only** editable field, and there is no delete. A registration that has
    already taxed invoices is part of the explanation for them; editing its number or start date would
    change that explanation without changing the immutable documents, and deleting it would remove the
    explanation entirely. Correct a wrong registration by ending it and adding the right one.

    Args:
        registration_id (UUID):
        body (TaxRegistrationEnd): The only mutation a registration accepts. Everything else about
            it is the explanation for invoices already issued under it, and those are immutable.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TaxRegistration
    """

    return (
        await asyncio_detailed(
            registration_id=registration_id,
            client=client,
            body=body,
        )
    ).parsed
