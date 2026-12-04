from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.survey_dismissal_ack import SurveyDismissalAck
from ...models.survey_dismissal_create import SurveyDismissalCreate
from ...types import Response


def _get_kwargs(
    survey_id: str,
    *,
    body: SurveyDismissalCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/surveys/{survey_id}/dismissals".format(
            survey_id=quote(str(survey_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SurveyDismissalAck | None:
    if response.status_code == 200:
        response_200 = SurveyDismissalAck.from_dict(response.json())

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
) -> Response[Error | SurveyDismissalAck]:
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
    body: SurveyDismissalCreate,
) -> Response[Error | SurveyDismissalAck]:
    """Remember that one person said "No thanks" to one survey.

     Stored per person (`distinct_id`) in the organisation, so `GET /v1/surveys/active` stops serving
    that survey to them on every device, exactly as it stops serving one they answered. A colleague in
    the same organisation is not affected. Saying no again (a retry, or a second device) returns `200`
    with `duplicate: true`. The survey is re-fetched from the store, so an unknown id is `404`. A
    dismissal is not an answer and never appears in the results count. Requires `org.read`.

    Args:
        survey_id (str):
        body (SurveyDismissalCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SurveyDismissalAck]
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
    body: SurveyDismissalCreate,
) -> Error | SurveyDismissalAck | None:
    """Remember that one person said "No thanks" to one survey.

     Stored per person (`distinct_id`) in the organisation, so `GET /v1/surveys/active` stops serving
    that survey to them on every device, exactly as it stops serving one they answered. A colleague in
    the same organisation is not affected. Saying no again (a retry, or a second device) returns `200`
    with `duplicate: true`. The survey is re-fetched from the store, so an unknown id is `404`. A
    dismissal is not an answer and never appears in the results count. Requires `org.read`.

    Args:
        survey_id (str):
        body (SurveyDismissalCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SurveyDismissalAck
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
    body: SurveyDismissalCreate,
) -> Response[Error | SurveyDismissalAck]:
    """Remember that one person said "No thanks" to one survey.

     Stored per person (`distinct_id`) in the organisation, so `GET /v1/surveys/active` stops serving
    that survey to them on every device, exactly as it stops serving one they answered. A colleague in
    the same organisation is not affected. Saying no again (a retry, or a second device) returns `200`
    with `duplicate: true`. The survey is re-fetched from the store, so an unknown id is `404`. A
    dismissal is not an answer and never appears in the results count. Requires `org.read`.

    Args:
        survey_id (str):
        body (SurveyDismissalCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SurveyDismissalAck]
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
    body: SurveyDismissalCreate,
) -> Error | SurveyDismissalAck | None:
    """Remember that one person said "No thanks" to one survey.

     Stored per person (`distinct_id`) in the organisation, so `GET /v1/surveys/active` stops serving
    that survey to them on every device, exactly as it stops serving one they answered. A colleague in
    the same organisation is not affected. Saying no again (a retry, or a second device) returns `200`
    with `duplicate: true`. The survey is re-fetched from the store, so an unknown id is `404`. A
    dismissal is not an answer and never appears in the results count. Requires `org.read`.

    Args:
        survey_id (str):
        body (SurveyDismissalCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SurveyDismissalAck
    """

    return (
        await asyncio_detailed(
            survey_id=survey_id,
            client=client,
            body=body,
        )
    ).parsed
