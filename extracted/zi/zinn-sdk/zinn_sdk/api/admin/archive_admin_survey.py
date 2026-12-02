from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.survey import Survey
from ...types import Response


def _get_kwargs(
    survey_id: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/admin/surveys/{survey_id}".format(
            survey_id=quote(str(survey_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | Survey | None:
    if response.status_code == 200:
        response_200 = Survey.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | Survey]:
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
) -> Response[Error | Survey]:
    """Archive a survey. It is NEVER destroyed.

     ⛔⛔ The verb is `DELETE` because that is what an admin console's destructive control maps to; the
    BEHAVIOUR is archive, and the response says `archived: true`. Stored responses key on the survey id
    and the question text a customer answered lives only in the survey record, so destroying it would
    turn a year of free-text answers into rows nobody can read the question for. There is no destroy on
    this resource at all. Requires staff + `analytics.manage`.

    Args:
        survey_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | Survey]
    """

    kwargs = _get_kwargs(
        survey_id=survey_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    survey_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Error | Survey | None:
    """Archive a survey. It is NEVER destroyed.

     ⛔⛔ The verb is `DELETE` because that is what an admin console's destructive control maps to; the
    BEHAVIOUR is archive, and the response says `archived: true`. Stored responses key on the survey id
    and the question text a customer answered lives only in the survey record, so destroying it would
    turn a year of free-text answers into rows nobody can read the question for. There is no destroy on
    this resource at all. Requires staff + `analytics.manage`.

    Args:
        survey_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | Survey
    """

    return sync_detailed(
        survey_id=survey_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    survey_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | Survey]:
    """Archive a survey. It is NEVER destroyed.

     ⛔⛔ The verb is `DELETE` because that is what an admin console's destructive control maps to; the
    BEHAVIOUR is archive, and the response says `archived: true`. Stored responses key on the survey id
    and the question text a customer answered lives only in the survey record, so destroying it would
    turn a year of free-text answers into rows nobody can read the question for. There is no destroy on
    this resource at all. Requires staff + `analytics.manage`.

    Args:
        survey_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | Survey]
    """

    kwargs = _get_kwargs(
        survey_id=survey_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    survey_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Error | Survey | None:
    """Archive a survey. It is NEVER destroyed.

     ⛔⛔ The verb is `DELETE` because that is what an admin console's destructive control maps to; the
    BEHAVIOUR is archive, and the response says `archived: true`. Stored responses key on the survey id
    and the question text a customer answered lives only in the survey record, so destroying it would
    turn a year of free-text answers into rows nobody can read the question for. There is no destroy on
    this resource at all. Requires staff + `analytics.manage`.

    Args:
        survey_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | Survey
    """

    return (
        await asyncio_detailed(
            survey_id=survey_id,
            client=client,
        )
    ).parsed
