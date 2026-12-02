from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_admin_survey_responses_export import ListAdminSurveyResponsesExport
from ...models.survey_responses_page import SurveyResponsesPage
from ...types import UNSET, Response, Unset


def _get_kwargs(
    survey_id: str,
    *,
    offset: int | Unset = UNSET,
    export: ListAdminSurveyResponsesExport | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["offset"] = offset

    json_export: str | Unset = UNSET
    if not isinstance(export, Unset):
        json_export = export.value

    params["export"] = json_export

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/surveys/{survey_id}/responses".format(
            survey_id=quote(str(survey_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SurveyResponsesPage | None:
    if response.status_code == 200:
        response_200 = SurveyResponsesPage.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SurveyResponsesPage]:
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
    offset: int | Unset = UNSET,
    export: ListAdminSurveyResponsesExport | Unset = UNSET,
) -> Response[Error | SurveyResponsesPage]:
    """What people answered, with per-question tallies and a CSV export.

     ⚖️ Owner, 2026-08-26: *"see the results"*.

    ⛔ `export=csv` returns the file rather than JSON — and it is `export`, NOT `format`, because
    `format` is DRF's own reserved renderer-selection parameter and `?format=csv` answers 404 before
    this view is ever entered. The CSV reports what it truncated in `X-Zinn-Export-Total` / `X-Zinn-
    Export-Rows` / `X-Zinn-Export-Truncated`: a truncation nobody counts reads as a complete list, which
    is worse than the failure it replaces.

    ⛔ Free-text answers are NOT tallied into `summary` — a hundred unique sentences is not a chart, it
    is a hundred bars of height one pushing the real distributions off the screen. Requires staff +
    `analytics.view`.

    Args:
        survey_id (str):
        offset (int | Unset):
        export (ListAdminSurveyResponsesExport | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SurveyResponsesPage]
    """

    kwargs = _get_kwargs(
        survey_id=survey_id,
        offset=offset,
        export=export,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    survey_id: str,
    *,
    client: AuthenticatedClient | Client,
    offset: int | Unset = UNSET,
    export: ListAdminSurveyResponsesExport | Unset = UNSET,
) -> Error | SurveyResponsesPage | None:
    """What people answered, with per-question tallies and a CSV export.

     ⚖️ Owner, 2026-08-26: *"see the results"*.

    ⛔ `export=csv` returns the file rather than JSON — and it is `export`, NOT `format`, because
    `format` is DRF's own reserved renderer-selection parameter and `?format=csv` answers 404 before
    this view is ever entered. The CSV reports what it truncated in `X-Zinn-Export-Total` / `X-Zinn-
    Export-Rows` / `X-Zinn-Export-Truncated`: a truncation nobody counts reads as a complete list, which
    is worse than the failure it replaces.

    ⛔ Free-text answers are NOT tallied into `summary` — a hundred unique sentences is not a chart, it
    is a hundred bars of height one pushing the real distributions off the screen. Requires staff +
    `analytics.view`.

    Args:
        survey_id (str):
        offset (int | Unset):
        export (ListAdminSurveyResponsesExport | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SurveyResponsesPage
    """

    return sync_detailed(
        survey_id=survey_id,
        client=client,
        offset=offset,
        export=export,
    ).parsed


async def asyncio_detailed(
    survey_id: str,
    *,
    client: AuthenticatedClient | Client,
    offset: int | Unset = UNSET,
    export: ListAdminSurveyResponsesExport | Unset = UNSET,
) -> Response[Error | SurveyResponsesPage]:
    """What people answered, with per-question tallies and a CSV export.

     ⚖️ Owner, 2026-08-26: *"see the results"*.

    ⛔ `export=csv` returns the file rather than JSON — and it is `export`, NOT `format`, because
    `format` is DRF's own reserved renderer-selection parameter and `?format=csv` answers 404 before
    this view is ever entered. The CSV reports what it truncated in `X-Zinn-Export-Total` / `X-Zinn-
    Export-Rows` / `X-Zinn-Export-Truncated`: a truncation nobody counts reads as a complete list, which
    is worse than the failure it replaces.

    ⛔ Free-text answers are NOT tallied into `summary` — a hundred unique sentences is not a chart, it
    is a hundred bars of height one pushing the real distributions off the screen. Requires staff +
    `analytics.view`.

    Args:
        survey_id (str):
        offset (int | Unset):
        export (ListAdminSurveyResponsesExport | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SurveyResponsesPage]
    """

    kwargs = _get_kwargs(
        survey_id=survey_id,
        offset=offset,
        export=export,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    survey_id: str,
    *,
    client: AuthenticatedClient | Client,
    offset: int | Unset = UNSET,
    export: ListAdminSurveyResponsesExport | Unset = UNSET,
) -> Error | SurveyResponsesPage | None:
    """What people answered, with per-question tallies and a CSV export.

     ⚖️ Owner, 2026-08-26: *"see the results"*.

    ⛔ `export=csv` returns the file rather than JSON — and it is `export`, NOT `format`, because
    `format` is DRF's own reserved renderer-selection parameter and `?format=csv` answers 404 before
    this view is ever entered. The CSV reports what it truncated in `X-Zinn-Export-Total` / `X-Zinn-
    Export-Rows` / `X-Zinn-Export-Truncated`: a truncation nobody counts reads as a complete list, which
    is worse than the failure it replaces.

    ⛔ Free-text answers are NOT tallied into `summary` — a hundred unique sentences is not a chart, it
    is a hundred bars of height one pushing the real distributions off the screen. Requires staff +
    `analytics.view`.

    Args:
        survey_id (str):
        offset (int | Unset):
        export (ListAdminSurveyResponsesExport | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SurveyResponsesPage
    """

    return (
        await asyncio_detailed(
            survey_id=survey_id,
            client=client,
            offset=offset,
            export=export,
        )
    ).parsed
