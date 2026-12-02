from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.survey_response_ack import SurveyResponseAck
from ...models.survey_response_create import SurveyResponseCreate
from ...types import Response


def _get_kwargs(
    survey_id: str,
    *,
    body: SurveyResponseCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/surveys/{survey_id}/responses".format(
            survey_id=quote(str(survey_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SurveyResponseAck | None:
    if response.status_code == 200:
        response_200 = SurveyResponseAck.from_dict(response.json())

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
) -> Response[Error | SurveyResponseAck]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    survey_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: SurveyResponseCreate,
) -> Response[Error | SurveyResponseAck]:
    """Record one person's answers to one survey.

     Stored in our own organisation-scoped table FIRST and unconditionally, then mirrored to the
    behavioural backend so the analytics join resolves. The two copies have opposite error policies
    deliberately: losing the customer's answer is unacceptable, losing the vendor's copy of an answer we
    already hold costs a join.

    ⛔ The survey is re-fetched and re-checked against the store — a client sends an id, and a client is
    a thing a person can edit. Answering an archived or stopped survey is refused. A SECOND answer from
    the same person returns `200` with `duplicate: true` rather than a conflict: the unique constraint
    exists to stop a doubled count, and the commonest way it fires is a retry after a dropped
    connection. Requires `org.read`.

    Args:
        survey_id (str):
        body (SurveyResponseCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SurveyResponseAck]
    """

    kwargs = _get_kwargs(
        survey_id=survey_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    survey_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: SurveyResponseCreate,
) -> Error | SurveyResponseAck | None:
    """Record one person's answers to one survey.

     Stored in our own organisation-scoped table FIRST and unconditionally, then mirrored to the
    behavioural backend so the analytics join resolves. The two copies have opposite error policies
    deliberately: losing the customer's answer is unacceptable, losing the vendor's copy of an answer we
    already hold costs a join.

    ⛔ The survey is re-fetched and re-checked against the store — a client sends an id, and a client is
    a thing a person can edit. Answering an archived or stopped survey is refused. A SECOND answer from
    the same person returns `200` with `duplicate: true` rather than a conflict: the unique constraint
    exists to stop a doubled count, and the commonest way it fires is a retry after a dropped
    connection. Requires `org.read`.

    Args:
        survey_id (str):
        body (SurveyResponseCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SurveyResponseAck
    """

    return sync_detailed(
        survey_id=survey_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    survey_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: SurveyResponseCreate,
) -> Response[Error | SurveyResponseAck]:
    """Record one person's answers to one survey.

     Stored in our own organisation-scoped table FIRST and unconditionally, then mirrored to the
    behavioural backend so the analytics join resolves. The two copies have opposite error policies
    deliberately: losing the customer's answer is unacceptable, losing the vendor's copy of an answer we
    already hold costs a join.

    ⛔ The survey is re-fetched and re-checked against the store — a client sends an id, and a client is
    a thing a person can edit. Answering an archived or stopped survey is refused. A SECOND answer from
    the same person returns `200` with `duplicate: true` rather than a conflict: the unique constraint
    exists to stop a doubled count, and the commonest way it fires is a retry after a dropped
    connection. Requires `org.read`.

    Args:
        survey_id (str):
        body (SurveyResponseCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SurveyResponseAck]
    """

    kwargs = _get_kwargs(
        survey_id=survey_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    survey_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: SurveyResponseCreate,
) -> Error | SurveyResponseAck | None:
    """Record one person's answers to one survey.

     Stored in our own organisation-scoped table FIRST and unconditionally, then mirrored to the
    behavioural backend so the analytics join resolves. The two copies have opposite error policies
    deliberately: losing the customer's answer is unacceptable, losing the vendor's copy of an answer we
    already hold costs a join.

    ⛔ The survey is re-fetched and re-checked against the store — a client sends an id, and a client is
    a thing a person can edit. Answering an archived or stopped survey is refused. A SECOND answer from
    the same person returns `200` with `duplicate: true` rather than a conflict: the unique constraint
    exists to stop a doubled count, and the commonest way it fires is a retry after a dropped
    connection. Requires `org.read`.

    Args:
        survey_id (str):
        body (SurveyResponseCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SurveyResponseAck
    """

    return (
        await asyncio_detailed(
            survey_id=survey_id,
            client=client,
            body=body,
        )
    ).parsed
