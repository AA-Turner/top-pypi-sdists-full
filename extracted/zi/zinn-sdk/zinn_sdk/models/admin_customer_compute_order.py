from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.admin_customer_compute_order_blueprint import AdminCustomerComputeOrderBlueprint
from ..models.admin_customer_compute_order_management import AdminCustomerComputeOrderManagement
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminCustomerComputeOrder")


@_attrs_define
class AdminCustomerComputeOrder:
    """The ordinary order body (orderComputeServer) without org_id (the path names the account), plus the reason staff must
    give.

        Attributes:
            name (str): What to call the machine. It is also the name at the provider, which is what lets a retried purchase
                find the machine it already bought instead of buying a second.
            zone (str): The data centre, as `getComputeCatalogue` reported it.
            reason (str): Why staff place this order (for example: complimentary account). Stored in the audit row and, as
                `comp_reason`, on the server row (staff-only; never in the customer's view).
            spec (str | Unset): The machine size, as the configurator reported it. ⭐ **Either this or `plan_code`, not
                both** — and where the provider publishes no sizes the two collapse into one, because the configurator's size
                ids are our plan codes.
            plan_code (str | Unset): The tier to buy, for a catalogue-aware caller. Either this or `spec`.
            provider (str | Unset): Which platform to place it on. Omitted, the engine resolves the range's default — ⛔
                **except on a range priced per data centre** (`ComputeTier.zoned`), where omitting it is refused `422`: every
                platform there is one data centre with its own price, so "the default" would be picking a price on the
                customer's behalf.
            image (str | Unset): The operating system or one-click application the machine boots, as `getComputeCatalogue`
                reported it in `ComputeProvider.images`.

                ⛔ Required — `422` — on any range that publishes images, and meaningless on one that does not. It is not marked
                required here because which ranges publish them is a live provider fact a schema cannot know. ⛔⛔ Check the
                image's `architecture` against the chosen size: ARM and x86 images are separate entries with the **same name**,
                and a mismatch is refused *after* the customer has paid.
            ssh_keys (list[str] | Unset): The ids of the authorised keys to install at build time, from
                `listComputeSshKeys`. Every id must be one of the ordering organisation's own registered keys
                (`listComputeSshKeys` for that org); any other id — another organisation's key, a key name, an unregistered
                vendor id — is refused `422` `refusal.compute.sshKeyNotYours` and nothing is built.

                ⛔⛔ **Required on the Zinn® Private Cloud range, and the refusal is a security control rather than a
                convenience.** That provider answers a build with no key by returning a **root password** in its response body,
                and `null` when a key is sent. An order with no key therefore mints a root credential that would exist in our
                process, our logs and our exception reports; refusing is how it never exists.
            management (AdminCustomerComputeOrderManagement | Unset): CLOUD-U2 (P3-007). How the server is run: `panel` =
                With the Zinn® panel (our free web stack converged on it and managed from the dashboard), `bare` = Bare server,
                I manage it. Omitted or blank = `bare` (R2: the panel is only ever given when the order names it; the
                dashboard's order form always sends the choice). An explicit `panel` that cannot run (Windows, under 2 GB or an
                unknown size, a range we do not hold the account for, or with a Docker or Kubernetes `blueprint`) is refused
                `422` (`refusal.compute.panel*`) and nothing is charged.
            blueprint (AdminCustomerComputeOrderBlueprint | Unset): W43-49 (`docs/689`). The software stack installed at
                first boot on a Zinn® Cloud machine: Docker Engine, single-machine k3s, or k3s with Argo CD. Refused on a range
                whose first boot we do not write. Default: AdminCustomerComputeOrderBlueprint.VALUE_0.
            term_months (int | Unset): How many months to buy up front. Outside 1…36 is refused `422` before a single vendor
                write, the same bound `renewComputeServer` applies. Default: 1.
            optimisation (str | Unset): A stack optimisation profile, as the configurator reported it.
            disk (str | Unset): An explicit disk allocation, for a provider whose `supports_disk_and_bandwidth` is true.
                Sending it to one whose is false is refused.
            bandwidth (str | Unset): An explicit transfer allocation, for a provider whose `supports_disk_and_bandwidth` is
                true.
            review_on (datetime.date | Unset): The day staff look at this free server again: after today and at most 366
                days out. Absent means 30 days from today. Stored on the server row; the admin server list's `comp=due` filter
                returns every free server whose day has come.
            backups_free (bool | Unset): DAY-0157 (owner ruling 2026-11-18) — tick FREE BACKUPS for this server. Off by
                default: a free server without the tick buys backups at the normal price, after the good-standing check every
                purchase gets. Default: False.
    """

    name: str
    zone: str
    reason: str
    spec: str | Unset = UNSET
    plan_code: str | Unset = UNSET
    provider: str | Unset = UNSET
    image: str | Unset = UNSET
    ssh_keys: list[str] | Unset = UNSET
    management: AdminCustomerComputeOrderManagement | Unset = UNSET
    blueprint: AdminCustomerComputeOrderBlueprint | Unset = AdminCustomerComputeOrderBlueprint.VALUE_0
    term_months: int | Unset = 1
    optimisation: str | Unset = UNSET
    disk: str | Unset = UNSET
    bandwidth: str | Unset = UNSET
    review_on: datetime.date | Unset = UNSET
    backups_free: bool | Unset = False

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        zone = self.zone

        reason = self.reason

        spec = self.spec

        plan_code = self.plan_code

        provider = self.provider

        image = self.image

        ssh_keys: list[str] | Unset = UNSET
        if not isinstance(self.ssh_keys, Unset):
            ssh_keys = self.ssh_keys

        management: str | Unset = UNSET
        if not isinstance(self.management, Unset):
            management = self.management.value

        blueprint: str | Unset = UNSET
        if not isinstance(self.blueprint, Unset):
            blueprint = self.blueprint.value

        term_months = self.term_months

        optimisation = self.optimisation

        disk = self.disk

        bandwidth = self.bandwidth

        review_on: str | Unset = UNSET
        if not isinstance(self.review_on, Unset):
            review_on = self.review_on.isoformat()

        backups_free = self.backups_free

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "name": name,
                "zone": zone,
                "reason": reason,
            }
        )
        if spec is not UNSET:
            field_dict["spec"] = spec
        if plan_code is not UNSET:
            field_dict["plan_code"] = plan_code
        if provider is not UNSET:
            field_dict["provider"] = provider
        if image is not UNSET:
            field_dict["image"] = image
        if ssh_keys is not UNSET:
            field_dict["ssh_keys"] = ssh_keys
        if management is not UNSET:
            field_dict["management"] = management
        if blueprint is not UNSET:
            field_dict["blueprint"] = blueprint
        if term_months is not UNSET:
            field_dict["term_months"] = term_months
        if optimisation is not UNSET:
            field_dict["optimisation"] = optimisation
        if disk is not UNSET:
            field_dict["disk"] = disk
        if bandwidth is not UNSET:
            field_dict["bandwidth"] = bandwidth
        if review_on is not UNSET:
            field_dict["review_on"] = review_on
        if backups_free is not UNSET:
            field_dict["backups_free"] = backups_free

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        zone = d.pop("zone")

        reason = d.pop("reason")

        spec = d.pop("spec", UNSET)

        plan_code = d.pop("plan_code", UNSET)

        provider = d.pop("provider", UNSET)

        image = d.pop("image", UNSET)

        ssh_keys = cast(list[str], d.pop("ssh_keys", UNSET))

        _management = d.pop("management", UNSET)
        management: AdminCustomerComputeOrderManagement | Unset
        if isinstance(_management, Unset):
            management = UNSET
        else:
            management = AdminCustomerComputeOrderManagement(_management)

        _blueprint = d.pop("blueprint", UNSET)
        blueprint: AdminCustomerComputeOrderBlueprint | Unset
        if isinstance(_blueprint, Unset):
            blueprint = UNSET
        else:
            blueprint = AdminCustomerComputeOrderBlueprint(_blueprint)

        term_months = d.pop("term_months", UNSET)

        optimisation = d.pop("optimisation", UNSET)

        disk = d.pop("disk", UNSET)

        bandwidth = d.pop("bandwidth", UNSET)

        _review_on = d.pop("review_on", UNSET)
        review_on: datetime.date | Unset
        if isinstance(_review_on, Unset):
            review_on = UNSET
        else:
            review_on = datetime.date.fromisoformat(_review_on)

        backups_free = d.pop("backups_free", UNSET)

        admin_customer_compute_order = cls(
            name=name,
            zone=zone,
            reason=reason,
            spec=spec,
            plan_code=plan_code,
            provider=provider,
            image=image,
            ssh_keys=ssh_keys,
            management=management,
            blueprint=blueprint,
            term_months=term_months,
            optimisation=optimisation,
            disk=disk,
            bandwidth=bandwidth,
            review_on=review_on,
            backups_free=backups_free,
        )

        return admin_customer_compute_order
