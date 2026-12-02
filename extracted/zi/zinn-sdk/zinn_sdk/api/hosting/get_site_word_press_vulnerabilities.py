from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_word_press_vulnerability_report import SiteWordPressVulnerabilityReport
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/wordpress/vulnerabilities".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteWordPressVulnerabilityReport | None:
    if response.status_code == 200:
        response_200 = SiteWordPressVulnerabilityReport.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteWordPressVulnerabilityReport]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteWordPressVulnerabilityReport]:
    """Published advisories against the plugin and theme versions installed here.

     Joins the site's installed component versions to a public vulnerability feed, so the answer is about
    **the version this site runs** rather than about the plugin in general.

    ⛔⛔ `checked: false` means **we could not assess this component**, not "nothing found". Every bespoke
    plugin, every premium plugin with no public listing and every advisory published in the last hour
    reads as unchecked. A client that renders an unchecked row as clean is making a safety claim the
    platform has no basis for — the one output this endpoint must never produce. `unchecked` counts
    them.

    ⛔ A component the feed knows with no advisories is `checked: true` and clean; a feed that could not
    be reached leaves the row `checked: false` and is asked again on the next request rather than
    remembered as "no record".

    Only the components the customer runs are listed: must-use plugins, drop-ins, the Zinn® plugins the
    platform keeps installed and the host's security scanner plugin are platform state and are left out
    of the rows and the counts.

    ⛔ `truncated` is `true` when the site has more components than one request will look up. A bounded
    answer that does not say it is bounded reads as a complete one.

    ⛔ `fixed_in` is blank when the advisory is unfixed **or** names only an upper bound — "affected at
    or below X" does not mean "fixed in X", and reporting it as such would send a customer to a version
    that is still vulnerable.

    Available on **both** product lines: the inputs are the plugin and theme listings, which every
    WordPress surface answers. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPressVulnerabilityReport]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteWordPressVulnerabilityReport | None:
    """Published advisories against the plugin and theme versions installed here.

     Joins the site's installed component versions to a public vulnerability feed, so the answer is about
    **the version this site runs** rather than about the plugin in general.

    ⛔⛔ `checked: false` means **we could not assess this component**, not "nothing found". Every bespoke
    plugin, every premium plugin with no public listing and every advisory published in the last hour
    reads as unchecked. A client that renders an unchecked row as clean is making a safety claim the
    platform has no basis for — the one output this endpoint must never produce. `unchecked` counts
    them.

    ⛔ A component the feed knows with no advisories is `checked: true` and clean; a feed that could not
    be reached leaves the row `checked: false` and is asked again on the next request rather than
    remembered as "no record".

    Only the components the customer runs are listed: must-use plugins, drop-ins, the Zinn® plugins the
    platform keeps installed and the host's security scanner plugin are platform state and are left out
    of the rows and the counts.

    ⛔ `truncated` is `true` when the site has more components than one request will look up. A bounded
    answer that does not say it is bounded reads as a complete one.

    ⛔ `fixed_in` is blank when the advisory is unfixed **or** names only an upper bound — "affected at
    or below X" does not mean "fixed in X", and reporting it as such would send a customer to a version
    that is still vulnerable.

    Available on **both** product lines: the inputs are the plugin and theme listings, which every
    WordPress surface answers. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteWordPressVulnerabilityReport
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteWordPressVulnerabilityReport]:
    """Published advisories against the plugin and theme versions installed here.

     Joins the site's installed component versions to a public vulnerability feed, so the answer is about
    **the version this site runs** rather than about the plugin in general.

    ⛔⛔ `checked: false` means **we could not assess this component**, not "nothing found". Every bespoke
    plugin, every premium plugin with no public listing and every advisory published in the last hour
    reads as unchecked. A client that renders an unchecked row as clean is making a safety claim the
    platform has no basis for — the one output this endpoint must never produce. `unchecked` counts
    them.

    ⛔ A component the feed knows with no advisories is `checked: true` and clean; a feed that could not
    be reached leaves the row `checked: false` and is asked again on the next request rather than
    remembered as "no record".

    Only the components the customer runs are listed: must-use plugins, drop-ins, the Zinn® plugins the
    platform keeps installed and the host's security scanner plugin are platform state and are left out
    of the rows and the counts.

    ⛔ `truncated` is `true` when the site has more components than one request will look up. A bounded
    answer that does not say it is bounded reads as a complete one.

    ⛔ `fixed_in` is blank when the advisory is unfixed **or** names only an upper bound — "affected at
    or below X" does not mean "fixed in X", and reporting it as such would send a customer to a version
    that is still vulnerable.

    Available on **both** product lines: the inputs are the plugin and theme listings, which every
    WordPress surface answers. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPressVulnerabilityReport]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteWordPressVulnerabilityReport | None:
    """Published advisories against the plugin and theme versions installed here.

     Joins the site's installed component versions to a public vulnerability feed, so the answer is about
    **the version this site runs** rather than about the plugin in general.

    ⛔⛔ `checked: false` means **we could not assess this component**, not "nothing found". Every bespoke
    plugin, every premium plugin with no public listing and every advisory published in the last hour
    reads as unchecked. A client that renders an unchecked row as clean is making a safety claim the
    platform has no basis for — the one output this endpoint must never produce. `unchecked` counts
    them.

    ⛔ A component the feed knows with no advisories is `checked: true` and clean; a feed that could not
    be reached leaves the row `checked: false` and is asked again on the next request rather than
    remembered as "no record".

    Only the components the customer runs are listed: must-use plugins, drop-ins, the Zinn® plugins the
    platform keeps installed and the host's security scanner plugin are platform state and are left out
    of the rows and the counts.

    ⛔ `truncated` is `true` when the site has more components than one request will look up. A bounded
    answer that does not say it is bounded reads as a complete one.

    ⛔ `fixed_in` is blank when the advisory is unfixed **or** names only an upper bound — "affected at
    or below X" does not mean "fixed in X", and reporting it as such would send a customer to a version
    that is still vulnerable.

    Available on **both** product lines: the inputs are the plugin and theme listings, which every
    WordPress surface answers. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteWordPressVulnerabilityReport
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
