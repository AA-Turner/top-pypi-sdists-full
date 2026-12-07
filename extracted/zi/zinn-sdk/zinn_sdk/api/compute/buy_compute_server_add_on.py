from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.buy_compute_server_add_on_body import BuyComputeServerAddOnBody
from ...models.buy_compute_server_add_on_response_200 import BuyComputeServerAddOnResponse200
from ...models.buy_compute_server_add_on_response_201 import BuyComputeServerAddOnResponse201
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    server_id: UUID,
    *,
    body: BuyComputeServerAddOnBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/compute/servers/{server_id}/add-on".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> BuyComputeServerAddOnResponse200 | BuyComputeServerAddOnResponse201 | Error | None:
    if response.status_code == 200:
        response_200 = BuyComputeServerAddOnResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 201:
        response_201 = BuyComputeServerAddOnResponse201.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[BuyComputeServerAddOnResponse200 | BuyComputeServerAddOnResponse201 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: BuyComputeServerAddOnBody,
) -> Response[BuyComputeServerAddOnResponse200 | BuyComputeServerAddOnResponse201 | Error]:
    """Buy an add-on for this machine.

     Requires `sites.view` and `billing.payment.manage`. ⛔⛔ **It was `billing.entitlement.manage` until
    2026-08-17, which no customer role holds**, so the add-on designed to be turned on later could be
    turned on by nobody who owns a machine. The gate moved because the property behind it did: the add-
    on's price now joins the machine's subscription (priced into the cart line at order, moved from the
    next period when taken later), so this no longer spends Zinn®'s money and bills nobody.

    ⚖️ `billing.payment.manage` is the key the owner ruled for this class of control on 2026-08-17 —
    `owner` and `billing`, and deliberately **not** `dev`: a developer creates sites, and does not
    commit the organisation to a recurring licence.

    ⛔ **A machine with no subscription is refused `422`** unless the caller also holds
    `billing.entitlement.manage`. Nothing would charge for the add-on there — that is the staff "on the
    house" path, and it stays deliberate rather than accidental.

    ⭐ **A connected server (P3-010)**, the customer's own machine on the Zinn® panel, may buy
    KernelCare. It is its own monthly charge from a verified install (nothing for a failed one) and
    stops when the add-on is released or the server is disconnected. Refused `422` with
    `refusal.compute.addOnsNeedPanel` until the panel is built (a watch-only server cannot install
    software), `refusal.compute.addOnNotForConnected` for Plesk or care, the LiteSpeed and CloudLinux
    refusals below, and `refusal.compute.accountSuspendedActiveSubscription` while its billing is held.
    No `access` is needed: the install signs in with the server's own pinned login.

    ⛔ **LiteSpeed Enterprise on a Zinn® panel server (BUILD-P3 r2).** A machine whose panel is built or
    being built (`panel_state` `managed`/`enrolling`, and every connected server) already serves its
    sites with OpenLiteSpeed, so `litespeed` and `litespeed_site_owner_plus` are refused `422`
    `refusal.compute.litespeedNotOnPanelServer` before anything is recorded or charged. An order that
    carries the licence at build is still sold: the panel enrols with LiteSpeed Enterprise from the
    start.

    ⛔ **CloudLinux on a Zinn® panel server (BUILD-P3 r3).** The panel does not run on CloudLinux yet, so
    on the same machines `cloudlinux` is refused `422` `refusal.compute.panelCloudLinuxNotYet` before
    anything is recorded or charged (the refusal an order asking for both already gets). A machine
    without the panel still buys it.

    ⭐ **CloudLinux FOR the Zinn® panel (PANEL-F, ANS-044).** `cloudlinux_panel_5` (up to 5 hosting
    accounts) and `cloudlinux_panel_unlimited` are sold only on a machine whose panel is built, for an
    org the `panel_cloudlinux` launch switch reaches (`ServerView.panel_cloudlinux_offered`); elsewhere
    `422` `refusal.compute.panelCloudLinuxNotOffered`, and more than 5 sites refuses the 5-account code
    with `refusal.compute.panelCloudLinuxTooManyAccounts`. Nothing is recorded or charged on a refusal.

    ⭐ **Staff move access.** Staff acting through a staff-arranged delegation (`X-Zinn-Org` names the
    account) may buy with `billing.entitlement.manage` alone, in that one account only, and the add-on
    is then **forced on the house**: a machine that has a subscription is refused `422`
    `refusal.computeAddon.delegationBillableMachine`, because an add-on there would move the customer's
    recurring price. Audited with `staff_delegation_id` and `on_the_house: true`.

    ⛔⛤ **AN ADD-ON WITH `applies_at` OF `running` OR `running_reboot` IS INSTALLED ON THE MACHINE AS IT
    STANDS, AND THE DATA ON IT IS NOT TOUCHED.** Until 2026-08-31 this endpoint refused every one of
    them with a sentence about rebuilding the disk. That sentence described a limitation of **cloud-
    init**, which runs only at create, and not of Plesk or CloudLinux — both of which ship installers
    whose documented purpose is converting a server that is already running. carries the vendor
    evidence.

    Such a request starts a Temporal workflow and answers `201` with `state` of `installing` (or
    `queued`, when a pooled licence is out of stock). The client polls `GET` for `install_step`. Plesk
    takes around fifteen minutes; CloudLinux restarts the machine once.

    ⛔⛔ **It requires `access` — one-time root credentials — and it is refused `422` without them.** This
    range hands SSH keys to the *customer* at build and the platform holds no key to any machine on it,
    so there is no standing credential to reach a running box with, and D4 chose deliberately never to
    create one. The credential is written to Vault under a path scoped to this one assignment, read only
    inside the install activities, kept out of the workflow history, and **deleted on every terminal
    outcome** — success, failure or refusal.

    ⛔ **A genuinely build-only add-on is still refused `422`** with a sentence naming the remedy.
    Nothing in the catalogue is build-only today; the refusal is kept for the day something is.

    ⛔ `503`, not `422`, when a pooled licence is out of stock **at order time**: the customer's next
    action is to try again, not to change their order. ⚖️ On a machine that is already running the same
    condition **queues** instead, by the owner's ruling of 2026-08-31 — the two paths differ because the
    moment differs, and at order time a refusal still reaches the customer before they have committed.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (BuyComputeServerAddOnBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BuyComputeServerAddOnResponse200 | BuyComputeServerAddOnResponse201 | Error]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: BuyComputeServerAddOnBody,
) -> BuyComputeServerAddOnResponse200 | BuyComputeServerAddOnResponse201 | Error | None:
    """Buy an add-on for this machine.

     Requires `sites.view` and `billing.payment.manage`. ⛔⛔ **It was `billing.entitlement.manage` until
    2026-08-17, which no customer role holds**, so the add-on designed to be turned on later could be
    turned on by nobody who owns a machine. The gate moved because the property behind it did: the add-
    on's price now joins the machine's subscription (priced into the cart line at order, moved from the
    next period when taken later), so this no longer spends Zinn®'s money and bills nobody.

    ⚖️ `billing.payment.manage` is the key the owner ruled for this class of control on 2026-08-17 —
    `owner` and `billing`, and deliberately **not** `dev`: a developer creates sites, and does not
    commit the organisation to a recurring licence.

    ⛔ **A machine with no subscription is refused `422`** unless the caller also holds
    `billing.entitlement.manage`. Nothing would charge for the add-on there — that is the staff "on the
    house" path, and it stays deliberate rather than accidental.

    ⭐ **A connected server (P3-010)**, the customer's own machine on the Zinn® panel, may buy
    KernelCare. It is its own monthly charge from a verified install (nothing for a failed one) and
    stops when the add-on is released or the server is disconnected. Refused `422` with
    `refusal.compute.addOnsNeedPanel` until the panel is built (a watch-only server cannot install
    software), `refusal.compute.addOnNotForConnected` for Plesk or care, the LiteSpeed and CloudLinux
    refusals below, and `refusal.compute.accountSuspendedActiveSubscription` while its billing is held.
    No `access` is needed: the install signs in with the server's own pinned login.

    ⛔ **LiteSpeed Enterprise on a Zinn® panel server (BUILD-P3 r2).** A machine whose panel is built or
    being built (`panel_state` `managed`/`enrolling`, and every connected server) already serves its
    sites with OpenLiteSpeed, so `litespeed` and `litespeed_site_owner_plus` are refused `422`
    `refusal.compute.litespeedNotOnPanelServer` before anything is recorded or charged. An order that
    carries the licence at build is still sold: the panel enrols with LiteSpeed Enterprise from the
    start.

    ⛔ **CloudLinux on a Zinn® panel server (BUILD-P3 r3).** The panel does not run on CloudLinux yet, so
    on the same machines `cloudlinux` is refused `422` `refusal.compute.panelCloudLinuxNotYet` before
    anything is recorded or charged (the refusal an order asking for both already gets). A machine
    without the panel still buys it.

    ⭐ **CloudLinux FOR the Zinn® panel (PANEL-F, ANS-044).** `cloudlinux_panel_5` (up to 5 hosting
    accounts) and `cloudlinux_panel_unlimited` are sold only on a machine whose panel is built, for an
    org the `panel_cloudlinux` launch switch reaches (`ServerView.panel_cloudlinux_offered`); elsewhere
    `422` `refusal.compute.panelCloudLinuxNotOffered`, and more than 5 sites refuses the 5-account code
    with `refusal.compute.panelCloudLinuxTooManyAccounts`. Nothing is recorded or charged on a refusal.

    ⭐ **Staff move access.** Staff acting through a staff-arranged delegation (`X-Zinn-Org` names the
    account) may buy with `billing.entitlement.manage` alone, in that one account only, and the add-on
    is then **forced on the house**: a machine that has a subscription is refused `422`
    `refusal.computeAddon.delegationBillableMachine`, because an add-on there would move the customer's
    recurring price. Audited with `staff_delegation_id` and `on_the_house: true`.

    ⛔⛤ **AN ADD-ON WITH `applies_at` OF `running` OR `running_reboot` IS INSTALLED ON THE MACHINE AS IT
    STANDS, AND THE DATA ON IT IS NOT TOUCHED.** Until 2026-08-31 this endpoint refused every one of
    them with a sentence about rebuilding the disk. That sentence described a limitation of **cloud-
    init**, which runs only at create, and not of Plesk or CloudLinux — both of which ship installers
    whose documented purpose is converting a server that is already running. carries the vendor
    evidence.

    Such a request starts a Temporal workflow and answers `201` with `state` of `installing` (or
    `queued`, when a pooled licence is out of stock). The client polls `GET` for `install_step`. Plesk
    takes around fifteen minutes; CloudLinux restarts the machine once.

    ⛔⛔ **It requires `access` — one-time root credentials — and it is refused `422` without them.** This
    range hands SSH keys to the *customer* at build and the platform holds no key to any machine on it,
    so there is no standing credential to reach a running box with, and D4 chose deliberately never to
    create one. The credential is written to Vault under a path scoped to this one assignment, read only
    inside the install activities, kept out of the workflow history, and **deleted on every terminal
    outcome** — success, failure or refusal.

    ⛔ **A genuinely build-only add-on is still refused `422`** with a sentence naming the remedy.
    Nothing in the catalogue is build-only today; the refusal is kept for the day something is.

    ⛔ `503`, not `422`, when a pooled licence is out of stock **at order time**: the customer's next
    action is to try again, not to change their order. ⚖️ On a machine that is already running the same
    condition **queues** instead, by the owner's ruling of 2026-08-31 — the two paths differ because the
    moment differs, and at order time a refusal still reaches the customer before they have committed.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (BuyComputeServerAddOnBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BuyComputeServerAddOnResponse200 | BuyComputeServerAddOnResponse201 | Error
    """

    return sync_detailed(
        server_id=server_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: BuyComputeServerAddOnBody,
) -> Response[BuyComputeServerAddOnResponse200 | BuyComputeServerAddOnResponse201 | Error]:
    """Buy an add-on for this machine.

     Requires `sites.view` and `billing.payment.manage`. ⛔⛔ **It was `billing.entitlement.manage` until
    2026-08-17, which no customer role holds**, so the add-on designed to be turned on later could be
    turned on by nobody who owns a machine. The gate moved because the property behind it did: the add-
    on's price now joins the machine's subscription (priced into the cart line at order, moved from the
    next period when taken later), so this no longer spends Zinn®'s money and bills nobody.

    ⚖️ `billing.payment.manage` is the key the owner ruled for this class of control on 2026-08-17 —
    `owner` and `billing`, and deliberately **not** `dev`: a developer creates sites, and does not
    commit the organisation to a recurring licence.

    ⛔ **A machine with no subscription is refused `422`** unless the caller also holds
    `billing.entitlement.manage`. Nothing would charge for the add-on there — that is the staff "on the
    house" path, and it stays deliberate rather than accidental.

    ⭐ **A connected server (P3-010)**, the customer's own machine on the Zinn® panel, may buy
    KernelCare. It is its own monthly charge from a verified install (nothing for a failed one) and
    stops when the add-on is released or the server is disconnected. Refused `422` with
    `refusal.compute.addOnsNeedPanel` until the panel is built (a watch-only server cannot install
    software), `refusal.compute.addOnNotForConnected` for Plesk or care, the LiteSpeed and CloudLinux
    refusals below, and `refusal.compute.accountSuspendedActiveSubscription` while its billing is held.
    No `access` is needed: the install signs in with the server's own pinned login.

    ⛔ **LiteSpeed Enterprise on a Zinn® panel server (BUILD-P3 r2).** A machine whose panel is built or
    being built (`panel_state` `managed`/`enrolling`, and every connected server) already serves its
    sites with OpenLiteSpeed, so `litespeed` and `litespeed_site_owner_plus` are refused `422`
    `refusal.compute.litespeedNotOnPanelServer` before anything is recorded or charged. An order that
    carries the licence at build is still sold: the panel enrols with LiteSpeed Enterprise from the
    start.

    ⛔ **CloudLinux on a Zinn® panel server (BUILD-P3 r3).** The panel does not run on CloudLinux yet, so
    on the same machines `cloudlinux` is refused `422` `refusal.compute.panelCloudLinuxNotYet` before
    anything is recorded or charged (the refusal an order asking for both already gets). A machine
    without the panel still buys it.

    ⭐ **CloudLinux FOR the Zinn® panel (PANEL-F, ANS-044).** `cloudlinux_panel_5` (up to 5 hosting
    accounts) and `cloudlinux_panel_unlimited` are sold only on a machine whose panel is built, for an
    org the `panel_cloudlinux` launch switch reaches (`ServerView.panel_cloudlinux_offered`); elsewhere
    `422` `refusal.compute.panelCloudLinuxNotOffered`, and more than 5 sites refuses the 5-account code
    with `refusal.compute.panelCloudLinuxTooManyAccounts`. Nothing is recorded or charged on a refusal.

    ⭐ **Staff move access.** Staff acting through a staff-arranged delegation (`X-Zinn-Org` names the
    account) may buy with `billing.entitlement.manage` alone, in that one account only, and the add-on
    is then **forced on the house**: a machine that has a subscription is refused `422`
    `refusal.computeAddon.delegationBillableMachine`, because an add-on there would move the customer's
    recurring price. Audited with `staff_delegation_id` and `on_the_house: true`.

    ⛔⛤ **AN ADD-ON WITH `applies_at` OF `running` OR `running_reboot` IS INSTALLED ON THE MACHINE AS IT
    STANDS, AND THE DATA ON IT IS NOT TOUCHED.** Until 2026-08-31 this endpoint refused every one of
    them with a sentence about rebuilding the disk. That sentence described a limitation of **cloud-
    init**, which runs only at create, and not of Plesk or CloudLinux — both of which ship installers
    whose documented purpose is converting a server that is already running. carries the vendor
    evidence.

    Such a request starts a Temporal workflow and answers `201` with `state` of `installing` (or
    `queued`, when a pooled licence is out of stock). The client polls `GET` for `install_step`. Plesk
    takes around fifteen minutes; CloudLinux restarts the machine once.

    ⛔⛔ **It requires `access` — one-time root credentials — and it is refused `422` without them.** This
    range hands SSH keys to the *customer* at build and the platform holds no key to any machine on it,
    so there is no standing credential to reach a running box with, and D4 chose deliberately never to
    create one. The credential is written to Vault under a path scoped to this one assignment, read only
    inside the install activities, kept out of the workflow history, and **deleted on every terminal
    outcome** — success, failure or refusal.

    ⛔ **A genuinely build-only add-on is still refused `422`** with a sentence naming the remedy.
    Nothing in the catalogue is build-only today; the refusal is kept for the day something is.

    ⛔ `503`, not `422`, when a pooled licence is out of stock **at order time**: the customer's next
    action is to try again, not to change their order. ⚖️ On a machine that is already running the same
    condition **queues** instead, by the owner's ruling of 2026-08-31 — the two paths differ because the
    moment differs, and at order time a refusal still reaches the customer before they have committed.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (BuyComputeServerAddOnBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BuyComputeServerAddOnResponse200 | BuyComputeServerAddOnResponse201 | Error]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: BuyComputeServerAddOnBody,
) -> BuyComputeServerAddOnResponse200 | BuyComputeServerAddOnResponse201 | Error | None:
    """Buy an add-on for this machine.

     Requires `sites.view` and `billing.payment.manage`. ⛔⛔ **It was `billing.entitlement.manage` until
    2026-08-17, which no customer role holds**, so the add-on designed to be turned on later could be
    turned on by nobody who owns a machine. The gate moved because the property behind it did: the add-
    on's price now joins the machine's subscription (priced into the cart line at order, moved from the
    next period when taken later), so this no longer spends Zinn®'s money and bills nobody.

    ⚖️ `billing.payment.manage` is the key the owner ruled for this class of control on 2026-08-17 —
    `owner` and `billing`, and deliberately **not** `dev`: a developer creates sites, and does not
    commit the organisation to a recurring licence.

    ⛔ **A machine with no subscription is refused `422`** unless the caller also holds
    `billing.entitlement.manage`. Nothing would charge for the add-on there — that is the staff "on the
    house" path, and it stays deliberate rather than accidental.

    ⭐ **A connected server (P3-010)**, the customer's own machine on the Zinn® panel, may buy
    KernelCare. It is its own monthly charge from a verified install (nothing for a failed one) and
    stops when the add-on is released or the server is disconnected. Refused `422` with
    `refusal.compute.addOnsNeedPanel` until the panel is built (a watch-only server cannot install
    software), `refusal.compute.addOnNotForConnected` for Plesk or care, the LiteSpeed and CloudLinux
    refusals below, and `refusal.compute.accountSuspendedActiveSubscription` while its billing is held.
    No `access` is needed: the install signs in with the server's own pinned login.

    ⛔ **LiteSpeed Enterprise on a Zinn® panel server (BUILD-P3 r2).** A machine whose panel is built or
    being built (`panel_state` `managed`/`enrolling`, and every connected server) already serves its
    sites with OpenLiteSpeed, so `litespeed` and `litespeed_site_owner_plus` are refused `422`
    `refusal.compute.litespeedNotOnPanelServer` before anything is recorded or charged. An order that
    carries the licence at build is still sold: the panel enrols with LiteSpeed Enterprise from the
    start.

    ⛔ **CloudLinux on a Zinn® panel server (BUILD-P3 r3).** The panel does not run on CloudLinux yet, so
    on the same machines `cloudlinux` is refused `422` `refusal.compute.panelCloudLinuxNotYet` before
    anything is recorded or charged (the refusal an order asking for both already gets). A machine
    without the panel still buys it.

    ⭐ **CloudLinux FOR the Zinn® panel (PANEL-F, ANS-044).** `cloudlinux_panel_5` (up to 5 hosting
    accounts) and `cloudlinux_panel_unlimited` are sold only on a machine whose panel is built, for an
    org the `panel_cloudlinux` launch switch reaches (`ServerView.panel_cloudlinux_offered`); elsewhere
    `422` `refusal.compute.panelCloudLinuxNotOffered`, and more than 5 sites refuses the 5-account code
    with `refusal.compute.panelCloudLinuxTooManyAccounts`. Nothing is recorded or charged on a refusal.

    ⭐ **Staff move access.** Staff acting through a staff-arranged delegation (`X-Zinn-Org` names the
    account) may buy with `billing.entitlement.manage` alone, in that one account only, and the add-on
    is then **forced on the house**: a machine that has a subscription is refused `422`
    `refusal.computeAddon.delegationBillableMachine`, because an add-on there would move the customer's
    recurring price. Audited with `staff_delegation_id` and `on_the_house: true`.

    ⛔⛤ **AN ADD-ON WITH `applies_at` OF `running` OR `running_reboot` IS INSTALLED ON THE MACHINE AS IT
    STANDS, AND THE DATA ON IT IS NOT TOUCHED.** Until 2026-08-31 this endpoint refused every one of
    them with a sentence about rebuilding the disk. That sentence described a limitation of **cloud-
    init**, which runs only at create, and not of Plesk or CloudLinux — both of which ship installers
    whose documented purpose is converting a server that is already running. carries the vendor
    evidence.

    Such a request starts a Temporal workflow and answers `201` with `state` of `installing` (or
    `queued`, when a pooled licence is out of stock). The client polls `GET` for `install_step`. Plesk
    takes around fifteen minutes; CloudLinux restarts the machine once.

    ⛔⛔ **It requires `access` — one-time root credentials — and it is refused `422` without them.** This
    range hands SSH keys to the *customer* at build and the platform holds no key to any machine on it,
    so there is no standing credential to reach a running box with, and D4 chose deliberately never to
    create one. The credential is written to Vault under a path scoped to this one assignment, read only
    inside the install activities, kept out of the workflow history, and **deleted on every terminal
    outcome** — success, failure or refusal.

    ⛔ **A genuinely build-only add-on is still refused `422`** with a sentence naming the remedy.
    Nothing in the catalogue is build-only today; the refusal is kept for the day something is.

    ⛔ `503`, not `422`, when a pooled licence is out of stock **at order time**: the customer's next
    action is to try again, not to change their order. ⚖️ On a machine that is already running the same
    condition **queues** instead, by the owner's ruling of 2026-08-31 — the two paths differ because the
    moment differs, and at order time a refusal still reaches the customer before they have committed.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (BuyComputeServerAddOnBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BuyComputeServerAddOnResponse200 | BuyComputeServerAddOnResponse201 | Error
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
            body=body,
        )
    ).parsed
