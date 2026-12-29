from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.order_compute_server_request_architecture import OrderComputeServerRequestArchitecture
from ..models.order_compute_server_request_blueprint import OrderComputeServerRequestBlueprint
from ..models.order_compute_server_request_management import OrderComputeServerRequestManagement
from ..types import UNSET, Unset

T = TypeVar("T", bound="OrderComputeServerRequest")


@_attrs_define
class OrderComputeServerRequest:
    """⛔ Shape only. Everything that decides whether the provider would accept the order — the provider, the zone, the
    size, the disk/bandwidth pair — is validated in the engine, because those rules must hold for a workflow activity
    and a management command too, and the sentence a customer reads must be the same whichever door they came through.

        Attributes:
            name (str): What to call the machine. It is also the name at the provider, which is what lets a retried purchase
                find the machine it already bought instead of buying a second.
            zone (str): The data centre, as `getComputeCatalogue` reported it (`falkenstein`, `london-2`), or the city slug
                `GET /v1/catalog/compute/own-cloud` lists (`falkenstein`): on a range priced per data centre a bare city slug
                means the CITY and resolves to the data centre this size is priced and buildable in there (the cheapest monthly
                price when it has two), and a city with none is refused `refusal.compute.sizeTemporarilyUnavailableHere`.
            spec (str | Unset): The machine size, as the configurator reported it. ⭐ **Either this or `plan_code`, not
                both** — and where the provider publishes no sizes the two collapse into one, because the configurator's size
                ids are our plan codes.
            plan_code (str | Unset): The tier to buy, for a catalogue-aware caller. Either this or `spec`.
            org_id (None | Unset | UUID): The organisation to buy for. Required only when the caller belongs to more than
                one — picking "the first org in scope" would buy a server on an arbitrary tenant's balance. Omitted, it is their
                own.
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
            management (OrderComputeServerRequestManagement | Unset): How the server is run: `panel` = With the Zinn® panel
                (our free web stack converged on it and managed from the dashboard), `bare` = Bare server, I manage it. Omitted
                or blank = `bare` (R2: the panel is only ever given when the order names it; the dashboard's order form always
                sends the choice). An explicit `panel` that cannot run (Windows, under 2 GB or an unknown size, a range we do
                not hold the account for, or with a Docker or Kubernetes `blueprint`) is refused `422`
                (`refusal.compute.panel*`) and nothing is charged.
            architecture (OrderComputeServerRequestArchitecture | Unset): BUILD-CLOUD r396. The CPU family of the machine
                the order screen showed for this size and location. The order is PINNED to it: when the supplier's stock has
                moved since the page loaded and only the other family can be built here, the order is refused `422`
                (`refusal.compute.machineFamilyChanged`) before anything is charged, never silently built on the other family.
                Blank = the family the engine resolves at the order, which is then stamped on the line and held to at payment
                and at build (a paid line whose family can no longer be built is HELD, never refunded).
            setup_fee_minor (int | None | Unset): Hourly orders only. The one-off setup fee the order review showed, integer
                minor units of the account's currency (0 = none). A different fee at the order refuses it `422`
                (`refusal.commerce.totalChanged`) and nothing is charged. Omitted: the fee is not compared, and the machine's
                current fee is charged. The fee is charged once, with the first settled hours. It is in the answers an order
                review is built from: `setup_fee_by_zone` and `cart_setup_fee_by_zone` of the size, `metered_setup_minor` of an
                auction offer.
            managed_care (bool | Unset): Server Care on a pay-by-the-hour machine (`orderMeteredComputeServer`; a monthly
                machine takes it on its cart line). The care's monthly price joins the meter's hourly rate (`ceil((plan + care)
                / 730)` an hour, never above the month) from the machine's first care report; nothing is charged for care before
                it connects. Refused `422` when care is not sold in the organisation's billing currency, and then no machine is
                recorded. Default: False.
            blueprint (OrderComputeServerRequestBlueprint | Unset): The software stack installed at first boot on a Zinn®
                Cloud machine: Docker Engine, single-machine k3s, or k3s with Argo CD. Refused on a range whose first boot we do
                not write. Default: OrderComputeServerRequestBlueprint.VALUE_0.
            term_months (int | Unset): How many months to buy up front. Outside 1…36 is refused `422` before a single vendor
                write, the same bound `renewComputeServer` applies. Default: 1.
            optimisation (str | Unset): A stack optimisation profile, as the configurator reported it.
            disk (str | Unset): An explicit disk allocation, for a provider whose `supports_disk_and_bandwidth` is true.
                Sending it to one whose is false is refused.
            bandwidth (str | Unset): An explicit transfer allocation, for a provider whose `supports_disk_and_bandwidth` is
                true.
    """

    name: str
    zone: str
    spec: str | Unset = UNSET
    plan_code: str | Unset = UNSET
    org_id: None | Unset | UUID = UNSET
    provider: str | Unset = UNSET
    image: str | Unset = UNSET
    ssh_keys: list[str] | Unset = UNSET
    management: OrderComputeServerRequestManagement | Unset = UNSET
    architecture: OrderComputeServerRequestArchitecture | Unset = UNSET
    setup_fee_minor: int | None | Unset = UNSET
    managed_care: bool | Unset = False
    blueprint: OrderComputeServerRequestBlueprint | Unset = OrderComputeServerRequestBlueprint.VALUE_0
    term_months: int | Unset = 1
    optimisation: str | Unset = UNSET
    disk: str | Unset = UNSET
    bandwidth: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        zone = self.zone

        spec = self.spec

        plan_code = self.plan_code

        org_id: None | str | Unset
        if isinstance(self.org_id, Unset):
            org_id = UNSET
        elif isinstance(self.org_id, UUID):
            org_id = str(self.org_id)
        else:
            org_id = self.org_id

        provider = self.provider

        image = self.image

        ssh_keys: list[str] | Unset = UNSET
        if not isinstance(self.ssh_keys, Unset):
            ssh_keys = self.ssh_keys

        management: str | Unset = UNSET
        if not isinstance(self.management, Unset):
            management = self.management.value

        architecture: str | Unset = UNSET
        if not isinstance(self.architecture, Unset):
            architecture = self.architecture.value

        setup_fee_minor: int | None | Unset
        if isinstance(self.setup_fee_minor, Unset):
            setup_fee_minor = UNSET
        else:
            setup_fee_minor = self.setup_fee_minor

        managed_care = self.managed_care

        blueprint: str | Unset = UNSET
        if not isinstance(self.blueprint, Unset):
            blueprint = self.blueprint.value

        term_months = self.term_months

        optimisation = self.optimisation

        disk = self.disk

        bandwidth = self.bandwidth

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "name": name,
                "zone": zone,
            }
        )
        if spec is not UNSET:
            field_dict["spec"] = spec
        if plan_code is not UNSET:
            field_dict["plan_code"] = plan_code
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if provider is not UNSET:
            field_dict["provider"] = provider
        if image is not UNSET:
            field_dict["image"] = image
        if ssh_keys is not UNSET:
            field_dict["ssh_keys"] = ssh_keys
        if management is not UNSET:
            field_dict["management"] = management
        if architecture is not UNSET:
            field_dict["architecture"] = architecture
        if setup_fee_minor is not UNSET:
            field_dict["setup_fee_minor"] = setup_fee_minor
        if managed_care is not UNSET:
            field_dict["managed_care"] = managed_care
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

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        zone = d.pop("zone")

        spec = d.pop("spec", UNSET)

        plan_code = d.pop("plan_code", UNSET)

        def _parse_org_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                org_id_type_1 = UUID(data)

                return org_id_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        org_id = _parse_org_id(d.pop("org_id", UNSET))

        provider = d.pop("provider", UNSET)

        image = d.pop("image", UNSET)

        ssh_keys = cast(list[str], d.pop("ssh_keys", UNSET))

        _management = d.pop("management", UNSET)
        management: OrderComputeServerRequestManagement | Unset
        if isinstance(_management, Unset):
            management = UNSET
        else:
            management = OrderComputeServerRequestManagement(_management)

        _architecture = d.pop("architecture", UNSET)
        architecture: OrderComputeServerRequestArchitecture | Unset
        if isinstance(_architecture, Unset):
            architecture = UNSET
        else:
            architecture = OrderComputeServerRequestArchitecture(_architecture)

        def _parse_setup_fee_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        setup_fee_minor = _parse_setup_fee_minor(d.pop("setup_fee_minor", UNSET))

        managed_care = d.pop("managed_care", UNSET)

        _blueprint = d.pop("blueprint", UNSET)
        blueprint: OrderComputeServerRequestBlueprint | Unset
        if isinstance(_blueprint, Unset):
            blueprint = UNSET
        else:
            blueprint = OrderComputeServerRequestBlueprint(_blueprint)

        term_months = d.pop("term_months", UNSET)

        optimisation = d.pop("optimisation", UNSET)

        disk = d.pop("disk", UNSET)

        bandwidth = d.pop("bandwidth", UNSET)

        order_compute_server_request = cls(
            name=name,
            zone=zone,
            spec=spec,
            plan_code=plan_code,
            org_id=org_id,
            provider=provider,
            image=image,
            ssh_keys=ssh_keys,
            management=management,
            architecture=architecture,
            setup_fee_minor=setup_fee_minor,
            managed_care=managed_care,
            blueprint=blueprint,
            term_months=term_months,
            optimisation=optimisation,
            disk=disk,
            bandwidth=bandwidth,
        )

        return order_compute_server_request
