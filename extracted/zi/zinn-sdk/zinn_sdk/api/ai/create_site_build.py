from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_build_create import SiteBuildCreate
from ...models.site_build_envelope import SiteBuildEnvelope
from ...types import Response


def _get_kwargs(
    *,
    body: SiteBuildCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ai/site-builds",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteBuildEnvelope | None:
    if response.status_code == 201:
        response_201 = SiteBuildEnvelope.from_dict(response.json())

        return response_201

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteBuildEnvelope]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SiteBuildCreate,
) -> Response[Error | SiteBuildEnvelope]:
    """Describe a site and the AI builds it.

     Accepts a brief and returns the new draft **at once, in `generating`, with no files yet**. A durable
    workflow writes the site — a real multi-page site takes one to three minutes, which no request can
    hold — and the row settles to `drafted`, or to `failed` with a reason in `error`. Poll
    `listSiteBuilds` or `getSiteBuild` to watch it. Nothing is public until `publishSiteBuild` is
    called.

    The model is the **cheapest priced one the catalogue has verified** for the funding provider unless
    `model` names another; the choice is recorded on the row.

    When the organization's own key for the provider is broken, the build is paused before anything
    runs: `422` with code `AI_KEY_BROKEN`, a `credential_problem` `failure`, and (when we can run it on
    our key) a priced `credits_offer` (the cheapest verified priced model, else our priced default for
    that provider). Resend with `use_credits: true` to run that one build on Zinn® credits.

    **A build posts no free allowance.** The one-time USD 2 welcome credit is added to the Zinn® credit
    wallet when the organization takes its first paid plan, never at signup or on a first build; an
    organization with no paid plan builds on its own provider key or on credit it bought. The grant is
    made one-time by a database constraint, not by application code.

    Billed on **actual** token usage against the ordinary AI credit balance, or against the customer's
    own provider key when they have one — the same one meter every other AI surface uses.

    **The brief is classified first, with no model call.** A brief that asks for a WordPress plugin or
    theme, a change to an existing site's code, or a full app is answered at once with a `422` whose
    refusal key is `refusal.ai.briefIsPluginOrTheme`, `refusal.ai.briefIsCustomCode` or
    `refusal.ai.briefIsApp` (code `brief_is_<kind>`): it says the builder makes websites and offers the
    web editor's Zinn® assistant and Code Care. No draft is created and nothing is charged. A website
    brief (including a site FOR a plugin or an app) builds as before.

    Refuses rather than truncating: a site that overran the size cap, that named an unusable file path,
    or that came back without a home page is reported as a `422` with a reason, because a half-written
    site that renders is worse than none — the customer would publish it.

    Requires `sites.create`, which is a stronger authority than reading a draft needs: this call spends
    the organization's money.

    Args:
        body (SiteBuildCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteBuildEnvelope]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: SiteBuildCreate,
) -> Error | SiteBuildEnvelope | None:
    """Describe a site and the AI builds it.

     Accepts a brief and returns the new draft **at once, in `generating`, with no files yet**. A durable
    workflow writes the site — a real multi-page site takes one to three minutes, which no request can
    hold — and the row settles to `drafted`, or to `failed` with a reason in `error`. Poll
    `listSiteBuilds` or `getSiteBuild` to watch it. Nothing is public until `publishSiteBuild` is
    called.

    The model is the **cheapest priced one the catalogue has verified** for the funding provider unless
    `model` names another; the choice is recorded on the row.

    When the organization's own key for the provider is broken, the build is paused before anything
    runs: `422` with code `AI_KEY_BROKEN`, a `credential_problem` `failure`, and (when we can run it on
    our key) a priced `credits_offer` (the cheapest verified priced model, else our priced default for
    that provider). Resend with `use_credits: true` to run that one build on Zinn® credits.

    **A build posts no free allowance.** The one-time USD 2 welcome credit is added to the Zinn® credit
    wallet when the organization takes its first paid plan, never at signup or on a first build; an
    organization with no paid plan builds on its own provider key or on credit it bought. The grant is
    made one-time by a database constraint, not by application code.

    Billed on **actual** token usage against the ordinary AI credit balance, or against the customer's
    own provider key when they have one — the same one meter every other AI surface uses.

    **The brief is classified first, with no model call.** A brief that asks for a WordPress plugin or
    theme, a change to an existing site's code, or a full app is answered at once with a `422` whose
    refusal key is `refusal.ai.briefIsPluginOrTheme`, `refusal.ai.briefIsCustomCode` or
    `refusal.ai.briefIsApp` (code `brief_is_<kind>`): it says the builder makes websites and offers the
    web editor's Zinn® assistant and Code Care. No draft is created and nothing is charged. A website
    brief (including a site FOR a plugin or an app) builds as before.

    Refuses rather than truncating: a site that overran the size cap, that named an unusable file path,
    or that came back without a home page is reported as a `422` with a reason, because a half-written
    site that renders is worse than none — the customer would publish it.

    Requires `sites.create`, which is a stronger authority than reading a draft needs: this call spends
    the organization's money.

    Args:
        body (SiteBuildCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteBuildEnvelope
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SiteBuildCreate,
) -> Response[Error | SiteBuildEnvelope]:
    """Describe a site and the AI builds it.

     Accepts a brief and returns the new draft **at once, in `generating`, with no files yet**. A durable
    workflow writes the site — a real multi-page site takes one to three minutes, which no request can
    hold — and the row settles to `drafted`, or to `failed` with a reason in `error`. Poll
    `listSiteBuilds` or `getSiteBuild` to watch it. Nothing is public until `publishSiteBuild` is
    called.

    The model is the **cheapest priced one the catalogue has verified** for the funding provider unless
    `model` names another; the choice is recorded on the row.

    When the organization's own key for the provider is broken, the build is paused before anything
    runs: `422` with code `AI_KEY_BROKEN`, a `credential_problem` `failure`, and (when we can run it on
    our key) a priced `credits_offer` (the cheapest verified priced model, else our priced default for
    that provider). Resend with `use_credits: true` to run that one build on Zinn® credits.

    **A build posts no free allowance.** The one-time USD 2 welcome credit is added to the Zinn® credit
    wallet when the organization takes its first paid plan, never at signup or on a first build; an
    organization with no paid plan builds on its own provider key or on credit it bought. The grant is
    made one-time by a database constraint, not by application code.

    Billed on **actual** token usage against the ordinary AI credit balance, or against the customer's
    own provider key when they have one — the same one meter every other AI surface uses.

    **The brief is classified first, with no model call.** A brief that asks for a WordPress plugin or
    theme, a change to an existing site's code, or a full app is answered at once with a `422` whose
    refusal key is `refusal.ai.briefIsPluginOrTheme`, `refusal.ai.briefIsCustomCode` or
    `refusal.ai.briefIsApp` (code `brief_is_<kind>`): it says the builder makes websites and offers the
    web editor's Zinn® assistant and Code Care. No draft is created and nothing is charged. A website
    brief (including a site FOR a plugin or an app) builds as before.

    Refuses rather than truncating: a site that overran the size cap, that named an unusable file path,
    or that came back without a home page is reported as a `422` with a reason, because a half-written
    site that renders is worse than none — the customer would publish it.

    Requires `sites.create`, which is a stronger authority than reading a draft needs: this call spends
    the organization's money.

    Args:
        body (SiteBuildCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteBuildEnvelope]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: SiteBuildCreate,
) -> Error | SiteBuildEnvelope | None:
    """Describe a site and the AI builds it.

     Accepts a brief and returns the new draft **at once, in `generating`, with no files yet**. A durable
    workflow writes the site — a real multi-page site takes one to three minutes, which no request can
    hold — and the row settles to `drafted`, or to `failed` with a reason in `error`. Poll
    `listSiteBuilds` or `getSiteBuild` to watch it. Nothing is public until `publishSiteBuild` is
    called.

    The model is the **cheapest priced one the catalogue has verified** for the funding provider unless
    `model` names another; the choice is recorded on the row.

    When the organization's own key for the provider is broken, the build is paused before anything
    runs: `422` with code `AI_KEY_BROKEN`, a `credential_problem` `failure`, and (when we can run it on
    our key) a priced `credits_offer` (the cheapest verified priced model, else our priced default for
    that provider). Resend with `use_credits: true` to run that one build on Zinn® credits.

    **A build posts no free allowance.** The one-time USD 2 welcome credit is added to the Zinn® credit
    wallet when the organization takes its first paid plan, never at signup or on a first build; an
    organization with no paid plan builds on its own provider key or on credit it bought. The grant is
    made one-time by a database constraint, not by application code.

    Billed on **actual** token usage against the ordinary AI credit balance, or against the customer's
    own provider key when they have one — the same one meter every other AI surface uses.

    **The brief is classified first, with no model call.** A brief that asks for a WordPress plugin or
    theme, a change to an existing site's code, or a full app is answered at once with a `422` whose
    refusal key is `refusal.ai.briefIsPluginOrTheme`, `refusal.ai.briefIsCustomCode` or
    `refusal.ai.briefIsApp` (code `brief_is_<kind>`): it says the builder makes websites and offers the
    web editor's Zinn® assistant and Code Care. No draft is created and nothing is charged. A website
    brief (including a site FOR a plugin or an app) builds as before.

    Refuses rather than truncating: a site that overran the size cap, that named an unusable file path,
    or that came back without a home page is reported as a `422` with a reason, because a half-written
    site that renders is worse than none — the customer would publish it.

    Requires `sites.create`, which is a stronger authority than reading a draft needs: this call spends
    the organization's money.

    Args:
        body (SiteBuildCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteBuildEnvelope
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
