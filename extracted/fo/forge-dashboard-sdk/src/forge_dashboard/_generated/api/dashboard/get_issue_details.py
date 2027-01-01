from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ...client import AuthenticatedClient, Client
from ...types import Response, UNSET
from ... import errors

from ...models.error import Error
from ...models.forge import Forge
from ...models.issue_details import IssueDetails
from ...models.rate_limited_error import RateLimitedError
from ...types import UNSET, Unset
from typing import cast



def _get_kwargs(
    *,
    forge: Forge,
    full_name: str,
    number: int,
    cached: bool | Unset = UNSET,

) -> dict[str, Any]:
    

    

    params: dict[str, Any] = {}

    json_forge = forge.value
    params["forge"] = json_forge

    params["fullName"] = full_name

    params["number"] = number

    params["cached"] = cached


    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}


    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/api/v1/issues/details",
        "params": params,
    }


    return _kwargs



def _parse_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Error | IssueDetails | RateLimitedError | None:
    if response.status_code == 200:
        response_200 = IssueDetails.from_dict(response.json())



        return response_200

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())



        return response_400

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())



        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())



        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())



        return response_404

    if response.status_code == 429:
        response_429 = RateLimitedError.from_dict(response.json())



        return response_429

    if response.status_code == 502:
        response_502 = Error.from_dict(response.json())



        return response_502

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Response[Error | IssueDetails | RateLimitedError]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    forge: Forge,
    full_name: str,
    number: int,
    cached: bool | Unset = UNSET,

) -> Response[Error | IssueDetails | RateLimitedError]:
    """ Read an issue's description, comments and reactions, on demand

     What the issue dialog shows: the description, the conversation in
    order, and the thumbs up and thumbs down reactions on each with who
    gave them. The same shape and rules as GET /api/v1/pull-requests/details
    without the release notes, which only a pull request has. Fetched live
    on every call, never as part of GET /api/v1/dashboard's snapshot.

    GitHub answers with one GraphQL query. Forgejo costs one call for the
    issue, one for its comments, one for the description's reactions and
    one for each comment's reactions (up to 50), so the reaction calls run
    at most eight at a time and stop at the first rate limit. A number
    that is a pull request costs Forgejo one more per page of its reviews,
    whose line comment counts are added up
    (`pullRequest.reviewCommentCount`).

    `references` lists the items that refer to the issue. GitHub adds
    them to the same query; Forgejo reads the issue's timeline once more, one
    request per page of 50 events and an empty one to end on, and only the
    first 10 pages of 50 (the oldest events; Forgejo can return short
    pages), so the newest references of a longer thread are left out. A
    timeline that fails leaves the references read before the failure, or
    none, without failing the read.

    `timeSpentSeconds` is Forgejo's tracked time. The same timeline shows
    whether any was logged, so an issue with none costs no further request.
    One with some, or with a timeline longer than the pages read, costs one
    request per page of tracked times, at most 10. A repository with time
    tracking off answers that request with a 404, and the field is left out.

    Every text is Markdown exactly as the forge stores it (`format` is
    always `markdown`). The server neither converts nor sanitises it, so a
    client must render it with raw HTML disabled. Each text is cut at
    20,000 characters (`truncated`), the conversation keeps its first 50
    comments (`commentsTruncated`, with the full `commentCount`), and a
    reaction names at most its first 10 people while `count` is the full
    number. An avatar is the forge's own URL, passed through unchanged;
    the page loads it through GET /api/v1/images.

    The error answers are those of GET /api/v1/pull-requests/details, with
    the same codes. An issue that doesn't exist is a 404, and a forge that
    can't be read is an error, never an empty thread.

    The number may also be a pull request, which GitHub and Forgejo both
    answer here with `kind: pullRequest`. A number that is neither is a 404
    in plain words, never the forge's raw error text.

    Args:
        forge (Forge):
        full_name (str):
        number (int):
        cached (bool | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | IssueDetails | RateLimitedError]
     """


    kwargs = _get_kwargs(
        forge=forge,
full_name=full_name,
number=number,
cached=cached,

    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)

def sync(
    *,
    client: AuthenticatedClient,
    forge: Forge,
    full_name: str,
    number: int,
    cached: bool | Unset = UNSET,

) -> Error | IssueDetails | RateLimitedError | None:
    """ Read an issue's description, comments and reactions, on demand

     What the issue dialog shows: the description, the conversation in
    order, and the thumbs up and thumbs down reactions on each with who
    gave them. The same shape and rules as GET /api/v1/pull-requests/details
    without the release notes, which only a pull request has. Fetched live
    on every call, never as part of GET /api/v1/dashboard's snapshot.

    GitHub answers with one GraphQL query. Forgejo costs one call for the
    issue, one for its comments, one for the description's reactions and
    one for each comment's reactions (up to 50), so the reaction calls run
    at most eight at a time and stop at the first rate limit. A number
    that is a pull request costs Forgejo one more per page of its reviews,
    whose line comment counts are added up
    (`pullRequest.reviewCommentCount`).

    `references` lists the items that refer to the issue. GitHub adds
    them to the same query; Forgejo reads the issue's timeline once more, one
    request per page of 50 events and an empty one to end on, and only the
    first 10 pages of 50 (the oldest events; Forgejo can return short
    pages), so the newest references of a longer thread are left out. A
    timeline that fails leaves the references read before the failure, or
    none, without failing the read.

    `timeSpentSeconds` is Forgejo's tracked time. The same timeline shows
    whether any was logged, so an issue with none costs no further request.
    One with some, or with a timeline longer than the pages read, costs one
    request per page of tracked times, at most 10. A repository with time
    tracking off answers that request with a 404, and the field is left out.

    Every text is Markdown exactly as the forge stores it (`format` is
    always `markdown`). The server neither converts nor sanitises it, so a
    client must render it with raw HTML disabled. Each text is cut at
    20,000 characters (`truncated`), the conversation keeps its first 50
    comments (`commentsTruncated`, with the full `commentCount`), and a
    reaction names at most its first 10 people while `count` is the full
    number. An avatar is the forge's own URL, passed through unchanged;
    the page loads it through GET /api/v1/images.

    The error answers are those of GET /api/v1/pull-requests/details, with
    the same codes. An issue that doesn't exist is a 404, and a forge that
    can't be read is an error, never an empty thread.

    The number may also be a pull request, which GitHub and Forgejo both
    answer here with `kind: pullRequest`. A number that is neither is a 404
    in plain words, never the forge's raw error text.

    Args:
        forge (Forge):
        full_name (str):
        number (int):
        cached (bool | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | IssueDetails | RateLimitedError
     """


    return sync_detailed(
        client=client,
forge=forge,
full_name=full_name,
number=number,
cached=cached,

    ).parsed

async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    forge: Forge,
    full_name: str,
    number: int,
    cached: bool | Unset = UNSET,

) -> Response[Error | IssueDetails | RateLimitedError]:
    """ Read an issue's description, comments and reactions, on demand

     What the issue dialog shows: the description, the conversation in
    order, and the thumbs up and thumbs down reactions on each with who
    gave them. The same shape and rules as GET /api/v1/pull-requests/details
    without the release notes, which only a pull request has. Fetched live
    on every call, never as part of GET /api/v1/dashboard's snapshot.

    GitHub answers with one GraphQL query. Forgejo costs one call for the
    issue, one for its comments, one for the description's reactions and
    one for each comment's reactions (up to 50), so the reaction calls run
    at most eight at a time and stop at the first rate limit. A number
    that is a pull request costs Forgejo one more per page of its reviews,
    whose line comment counts are added up
    (`pullRequest.reviewCommentCount`).

    `references` lists the items that refer to the issue. GitHub adds
    them to the same query; Forgejo reads the issue's timeline once more, one
    request per page of 50 events and an empty one to end on, and only the
    first 10 pages of 50 (the oldest events; Forgejo can return short
    pages), so the newest references of a longer thread are left out. A
    timeline that fails leaves the references read before the failure, or
    none, without failing the read.

    `timeSpentSeconds` is Forgejo's tracked time. The same timeline shows
    whether any was logged, so an issue with none costs no further request.
    One with some, or with a timeline longer than the pages read, costs one
    request per page of tracked times, at most 10. A repository with time
    tracking off answers that request with a 404, and the field is left out.

    Every text is Markdown exactly as the forge stores it (`format` is
    always `markdown`). The server neither converts nor sanitises it, so a
    client must render it with raw HTML disabled. Each text is cut at
    20,000 characters (`truncated`), the conversation keeps its first 50
    comments (`commentsTruncated`, with the full `commentCount`), and a
    reaction names at most its first 10 people while `count` is the full
    number. An avatar is the forge's own URL, passed through unchanged;
    the page loads it through GET /api/v1/images.

    The error answers are those of GET /api/v1/pull-requests/details, with
    the same codes. An issue that doesn't exist is a 404, and a forge that
    can't be read is an error, never an empty thread.

    The number may also be a pull request, which GitHub and Forgejo both
    answer here with `kind: pullRequest`. A number that is neither is a 404
    in plain words, never the forge's raw error text.

    Args:
        forge (Forge):
        full_name (str):
        number (int):
        cached (bool | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | IssueDetails | RateLimitedError]
     """


    kwargs = _get_kwargs(
        forge=forge,
full_name=full_name,
number=number,
cached=cached,

    )

    response = await client.get_async_httpx_client().request(
        **kwargs
    )

    return _build_response(client=client, response=response)

async def asyncio(
    *,
    client: AuthenticatedClient,
    forge: Forge,
    full_name: str,
    number: int,
    cached: bool | Unset = UNSET,

) -> Error | IssueDetails | RateLimitedError | None:
    """ Read an issue's description, comments and reactions, on demand

     What the issue dialog shows: the description, the conversation in
    order, and the thumbs up and thumbs down reactions on each with who
    gave them. The same shape and rules as GET /api/v1/pull-requests/details
    without the release notes, which only a pull request has. Fetched live
    on every call, never as part of GET /api/v1/dashboard's snapshot.

    GitHub answers with one GraphQL query. Forgejo costs one call for the
    issue, one for its comments, one for the description's reactions and
    one for each comment's reactions (up to 50), so the reaction calls run
    at most eight at a time and stop at the first rate limit. A number
    that is a pull request costs Forgejo one more per page of its reviews,
    whose line comment counts are added up
    (`pullRequest.reviewCommentCount`).

    `references` lists the items that refer to the issue. GitHub adds
    them to the same query; Forgejo reads the issue's timeline once more, one
    request per page of 50 events and an empty one to end on, and only the
    first 10 pages of 50 (the oldest events; Forgejo can return short
    pages), so the newest references of a longer thread are left out. A
    timeline that fails leaves the references read before the failure, or
    none, without failing the read.

    `timeSpentSeconds` is Forgejo's tracked time. The same timeline shows
    whether any was logged, so an issue with none costs no further request.
    One with some, or with a timeline longer than the pages read, costs one
    request per page of tracked times, at most 10. A repository with time
    tracking off answers that request with a 404, and the field is left out.

    Every text is Markdown exactly as the forge stores it (`format` is
    always `markdown`). The server neither converts nor sanitises it, so a
    client must render it with raw HTML disabled. Each text is cut at
    20,000 characters (`truncated`), the conversation keeps its first 50
    comments (`commentsTruncated`, with the full `commentCount`), and a
    reaction names at most its first 10 people while `count` is the full
    number. An avatar is the forge's own URL, passed through unchanged;
    the page loads it through GET /api/v1/images.

    The error answers are those of GET /api/v1/pull-requests/details, with
    the same codes. An issue that doesn't exist is a 404, and a forge that
    can't be read is an error, never an empty thread.

    The number may also be a pull request, which GitHub and Forgejo both
    answer here with `kind: pullRequest`. A number that is neither is a 404
    in plain words, never the forge's raw error text.

    Args:
        forge (Forge):
        full_name (str):
        number (int):
        cached (bool | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | IssueDetails | RateLimitedError
     """


    return (await asyncio_detailed(
        client=client,
forge=forge,
full_name=full_name,
number=number,
cached=cached,

    )).parsed
