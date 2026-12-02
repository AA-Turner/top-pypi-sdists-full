from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.email_marketing_form_submit_data_body import EmailMarketingFormSubmitDataBody
from ...models.email_marketing_form_submit_json_body import EmailMarketingFormSubmitJsonBody
from ...models.email_marketing_form_submit_response_202 import EmailMarketingFormSubmitResponse202
from ...models.email_marketing_form_submit_response_410 import EmailMarketingFormSubmitResponse410
from ...models.error import Error
from ...types import UNSET, Response


def _get_kwargs(
    public_id: str,
    *,
    body: EmailMarketingFormSubmitDataBody | EmailMarketingFormSubmitJsonBody | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/email-marketing/f/{public_id}".format(
            public_id=quote(str(public_id), safe=""),
        ),
    }

    if isinstance(body, EmailMarketingFormSubmitDataBody):
        _kwargs["data"] = body.to_dict()
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    if isinstance(body, EmailMarketingFormSubmitJsonBody):
        _kwargs["json"] = body.to_dict()

        headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | EmailMarketingFormSubmitResponse202 | EmailMarketingFormSubmitResponse410 | Error | str | None:
    if response.status_code == 200:
        response_200 = response.text
        return response_200

    if response.status_code == 202:
        response_202 = EmailMarketingFormSubmitResponse202.from_dict(response.json())

        return response_202

    if response.status_code == 302:
        response_302 = cast(Any, None)
        return response_302

    if response.status_code == 410:
        response_410 = EmailMarketingFormSubmitResponse410.from_dict(response.json())

        return response_410

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Any | EmailMarketingFormSubmitResponse202 | EmailMarketingFormSubmitResponse410 | Error | str]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    public_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingFormSubmitDataBody | EmailMarketingFormSubmitJsonBody | Unset = UNSET,
) -> Response[Any | EmailMarketingFormSubmitResponse202 | EmailMarketingFormSubmitResponse410 | Error | str]:
    """Submit a sign-up form (hosted page, embed or JSON).

     Records the request and e-mails a confirmation link (double opt-in). Every outcome but a closed form
    answers the same (no address oracle): a JSON caller gets `202`, a browser the form's redirect or a
    "check your inbox" page. Rate-limited per client; at most 3 confirmation mails per address a day.

    Args:
        public_id (str):
        body (EmailMarketingFormSubmitDataBody):
        body (EmailMarketingFormSubmitJsonBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | EmailMarketingFormSubmitResponse202 | EmailMarketingFormSubmitResponse410 | Error | str]
    """

    kwargs = _get_kwargs(
        public_id=public_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    public_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingFormSubmitDataBody | EmailMarketingFormSubmitJsonBody | Unset = UNSET,
) -> Any | EmailMarketingFormSubmitResponse202 | EmailMarketingFormSubmitResponse410 | Error | str | None:
    """Submit a sign-up form (hosted page, embed or JSON).

     Records the request and e-mails a confirmation link (double opt-in). Every outcome but a closed form
    answers the same (no address oracle): a JSON caller gets `202`, a browser the form's redirect or a
    "check your inbox" page. Rate-limited per client; at most 3 confirmation mails per address a day.

    Args:
        public_id (str):
        body (EmailMarketingFormSubmitDataBody):
        body (EmailMarketingFormSubmitJsonBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | EmailMarketingFormSubmitResponse202 | EmailMarketingFormSubmitResponse410 | Error | str
    """

    return sync_detailed(
        public_id=public_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    public_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingFormSubmitDataBody | EmailMarketingFormSubmitJsonBody | Unset = UNSET,
) -> Response[Any | EmailMarketingFormSubmitResponse202 | EmailMarketingFormSubmitResponse410 | Error | str]:
    """Submit a sign-up form (hosted page, embed or JSON).

     Records the request and e-mails a confirmation link (double opt-in). Every outcome but a closed form
    answers the same (no address oracle): a JSON caller gets `202`, a browser the form's redirect or a
    "check your inbox" page. Rate-limited per client; at most 3 confirmation mails per address a day.

    Args:
        public_id (str):
        body (EmailMarketingFormSubmitDataBody):
        body (EmailMarketingFormSubmitJsonBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | EmailMarketingFormSubmitResponse202 | EmailMarketingFormSubmitResponse410 | Error | str]
    """

    kwargs = _get_kwargs(
        public_id=public_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    public_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingFormSubmitDataBody | EmailMarketingFormSubmitJsonBody | Unset = UNSET,
) -> Any | EmailMarketingFormSubmitResponse202 | EmailMarketingFormSubmitResponse410 | Error | str | None:
    """Submit a sign-up form (hosted page, embed or JSON).

     Records the request and e-mails a confirmation link (double opt-in). Every outcome but a closed form
    answers the same (no address oracle): a JSON caller gets `202`, a browser the form's redirect or a
    "check your inbox" page. Rate-limited per client; at most 3 confirmation mails per address a day.

    Args:
        public_id (str):
        body (EmailMarketingFormSubmitDataBody):
        body (EmailMarketingFormSubmitJsonBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | EmailMarketingFormSubmitResponse202 | EmailMarketingFormSubmitResponse410 | Error | str
    """

    return (
        await asyncio_detailed(
            public_id=public_id,
            client=client,
            body=body,
        )
    ).parsed
