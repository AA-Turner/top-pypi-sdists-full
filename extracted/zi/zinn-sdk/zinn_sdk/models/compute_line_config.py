from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.compute_line_config_architecture import ComputeLineConfigArchitecture
from ..models.compute_line_config_blueprint import ComputeLineConfigBlueprint
from ..models.compute_line_config_management import ComputeLineConfigManagement
from ..types import UNSET, Unset

T = TypeVar("T", bound="ComputeLineConfig")


@_attrs_define
class ComputeLineConfig:
    """How one machine on a `compute_server` cart line is built.

    The values are **not trusted from here**: the engine re-resolves the whole order against the live vendor before the
    line is priced, so a zone the provider does not have, a size it no longer offers, or a field it rejects is a 422 at
    add-to-cart — while the customer can still fix it, and before any money moves. That ordering is the point of the
    schema: the same refusals used to be reachable only from inside fulfilment, i.e. after the card had been captured.

        Attributes:
            name (str): What the customer calls the machine. Theirs, shown back verbatim, and never sent to the vendor — on
                the managed platform a machine's name is the platform's own row id.
            zone (str): The data centre. ⛔ Zone counts are wildly asymmetric between providers (Zinn® Cloud has 8 where AWS
                and GCP have dozens), so a picker must read the catalogue rather than imply parity.
            plan_code (str | Unset): The catalogue plan (e.g. `zinn_cloud_business`) — **our** product, which is what
                carries a price. The vendor's spec token is resolved from it and is never accepted from a client.

                ⛔ **One of `plan_code` or `spec` is required, and `plan_code` is authoritative**: if it is sent and names no
                plan we sell, the line is refused rather than falling back to `spec`. A configurator's spec ids are our plan
                codes only while the provider publishes no spec list of its own (`spec_source: "catalogue"`) — once it publishes
                one they become vendor tokens, so a client must send `spec` and add `plan_code` only when it genuinely resolved
                a catalogue tier, never as a copy of the size id.
            provider (str | Unset): The cloud the machine runs on, as the compute catalogue names it (`aws` or `gcp` on
                those ranges). Optional: the engine picks the plan's only provider when there is one.
            spec (str | Unset): A size taken straight from the vendor's own published list, when the configurator showed
                one. Confirmed against that list — never used to invent a token, which is a guess that would only be
                contradicted after the charge.
            optimisation (str | Unset): The stack to tune for (PHP, WordPress, Magento, …).
            disk (str | Unset): AWS/GCP only. ⛔ Zinn® Cloud derives disk from the machine size and **rejects** an explicit
                value, so sending one to it is refused with a sentence.
            bandwidth (str | Unset): AWS/GCP only, and pay-as-you-go rather than an allowance — a provisioning input, never
                a quota anything may meter against.
            image (str | Unset): The operating system or one-click application the machine boots, as `getComputeCatalogue`
                reported it in `ComputeProvider.images`.

                ⛔ Required — `422` at add-to-cart — on any range that publishes images, and meaningless on one that does not. ⛔⛔
                Check the image's `architecture` against the chosen size's: ARM and x86 images are separate entries with the
                **same name**, and a mismatch is refused *after* the customer has paid.
            ssh_keys (list[str] | Unset): The ids of the authorised keys to install, from `listComputeSshKeys`. Every id
                must be one of the ordering organisation's own registered keys (`listComputeSshKeys` for that org); any other id
                — another organisation's key, a key name, an unregistered vendor id — is refused `422`
                `refusal.compute.sshKeyNotYours` and nothing is built.
            management (ComputeLineConfigManagement | Unset): How the server is run: `panel` = With the Zinn® panel (our
                free web stack converged on it and managed from the dashboard), `bare` = Bare server, I manage it. Omitted or
                blank = `bare` (R2: the panel is only ever given when the order names it; the dashboard's order form always
                sends the choice). An explicit `panel` that cannot run (Windows, under 2 GB or an unknown size, a range we do
                not hold the account for, or with a Docker or Kubernetes `blueprint`) is refused `422`
                (`refusal.compute.panel*`) and nothing is charged.
            architecture (ComputeLineConfigArchitecture | Unset): BUILD-CLOUD r396. The CPU family of the machine the order
                screen showed for this size and location. The order is PINNED to it: when the supplier's stock has moved since
                the page loaded and only the other family can be built here, the order is refused `422`
                (`refusal.compute.machineFamilyChanged`) before anything is charged, never silently built on the other family.
                Blank = the family the engine resolves at the order, which is then stamped on the line and held to at payment
                and at build (a paid line whose family can no longer be built is HELD, never refunded).
            blueprint (ComputeLineConfigBlueprint | Unset): The software stack installed at first boot on a Zinn® Cloud
                machine. Refused at add-to-cart on a range whose first boot we do not write.
            managed_care (bool | Unset): SERVERCARE-r1: order the machine Zinn® Managed (patching, monitoring, on-call) from
                day one (absent means self-managed). Priced from the live `managed` add-on row and added to the machine's line;
                refused at add-to-cart when the range or currency cannot take it. Coexists with `add_on`. Refused on a website's
                own server (`own_vps_site_id`) with `refusal.ownVps.managedCareNotOnMove`, at add-to-cart and again at checkout:
                that server is already run by us.
            server_watch (bool | Unset): SERVERWATCH r2: order the machine with Zinn® Server Watch from day one (an alert
                when it goes silent, plus daily backups with 50 GB included; absent means none). Priced from the live `watch`
                add-on row and added to the machine's line. Zinn® Private Cloud only, on a monthly or longer term (a pay-by-the-
                hour machine adds it from its page). Refused `422` with `refusal.compute.machineAlreadyAddCancel` beside
                `managed_care` (one care choice per machine), `refusal.cart.serverAddOnUnknown` when the range or currency
                cannot take it, and `refusal.ownVps.basketShape` on a website's own server. `add_on: watch` is refused; use
                this.
            add_on (str | Unset): The add-on to install while the machine is built — `cloudlinux`, `plesk_web_pro`,
                `plesk_web_host`, or omitted for a bare machine.

                ⛔⛔ **This is the ONLY way a cloud-init add-on can be bought.** The provider runs `user_data` once at first boot
                and `POST /servers/{id}/rebuild` takes no user data, so adding CloudLinux or Plesk to a machine that already
                exists means rebuilding it and erasing the disk. The per-server endpoint refuses one for exactly that reason;
                this field is where the choice is made.

                ⛔ Re-validated against live stock at checkout rather than trusted from the order screen's render: a pooled
                serial can be taken by another customer in between, and selling from a stale catalogue is how somebody pays for
                something no automation can deliver.

                ⛔⛔ **Required on the Zinn® Private Cloud range, and the refusal is a security control.** That provider answers a
                build with no key by returning a **root password** in its response body — a credential that would then exist in
                our process, our logs and our exception reports. Refusing at add-to-cart is how it never exists.
    """

    name: str
    zone: str
    plan_code: str | Unset = UNSET
    provider: str | Unset = UNSET
    spec: str | Unset = UNSET
    optimisation: str | Unset = UNSET
    disk: str | Unset = UNSET
    bandwidth: str | Unset = UNSET
    image: str | Unset = UNSET
    ssh_keys: list[str] | Unset = UNSET
    management: ComputeLineConfigManagement | Unset = UNSET
    architecture: ComputeLineConfigArchitecture | Unset = UNSET
    blueprint: ComputeLineConfigBlueprint | Unset = UNSET
    managed_care: bool | Unset = UNSET
    server_watch: bool | Unset = UNSET
    add_on: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        zone = self.zone

        plan_code = self.plan_code

        provider = self.provider

        spec = self.spec

        optimisation = self.optimisation

        disk = self.disk

        bandwidth = self.bandwidth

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

        blueprint: str | Unset = UNSET
        if not isinstance(self.blueprint, Unset):
            blueprint = self.blueprint.value

        managed_care = self.managed_care

        server_watch = self.server_watch

        add_on = self.add_on

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "zone": zone,
            }
        )
        if plan_code is not UNSET:
            field_dict["plan_code"] = plan_code
        if provider is not UNSET:
            field_dict["provider"] = provider
        if spec is not UNSET:
            field_dict["spec"] = spec
        if optimisation is not UNSET:
            field_dict["optimisation"] = optimisation
        if disk is not UNSET:
            field_dict["disk"] = disk
        if bandwidth is not UNSET:
            field_dict["bandwidth"] = bandwidth
        if image is not UNSET:
            field_dict["image"] = image
        if ssh_keys is not UNSET:
            field_dict["ssh_keys"] = ssh_keys
        if management is not UNSET:
            field_dict["management"] = management
        if architecture is not UNSET:
            field_dict["architecture"] = architecture
        if blueprint is not UNSET:
            field_dict["blueprint"] = blueprint
        if managed_care is not UNSET:
            field_dict["managed_care"] = managed_care
        if server_watch is not UNSET:
            field_dict["server_watch"] = server_watch
        if add_on is not UNSET:
            field_dict["add_on"] = add_on

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        zone = d.pop("zone")

        plan_code = d.pop("plan_code", UNSET)

        provider = d.pop("provider", UNSET)

        spec = d.pop("spec", UNSET)

        optimisation = d.pop("optimisation", UNSET)

        disk = d.pop("disk", UNSET)

        bandwidth = d.pop("bandwidth", UNSET)

        image = d.pop("image", UNSET)

        ssh_keys = cast(list[str], d.pop("ssh_keys", UNSET))

        _management = d.pop("management", UNSET)
        management: ComputeLineConfigManagement | Unset
        if isinstance(_management, Unset):
            management = UNSET
        else:
            management = ComputeLineConfigManagement(_management)

        _architecture = d.pop("architecture", UNSET)
        architecture: ComputeLineConfigArchitecture | Unset
        if isinstance(_architecture, Unset):
            architecture = UNSET
        else:
            architecture = ComputeLineConfigArchitecture(_architecture)

        _blueprint = d.pop("blueprint", UNSET)
        blueprint: ComputeLineConfigBlueprint | Unset
        if isinstance(_blueprint, Unset):
            blueprint = UNSET
        else:
            blueprint = ComputeLineConfigBlueprint(_blueprint)

        managed_care = d.pop("managed_care", UNSET)

        server_watch = d.pop("server_watch", UNSET)

        add_on = d.pop("add_on", UNSET)

        compute_line_config = cls(
            name=name,
            zone=zone,
            plan_code=plan_code,
            provider=provider,
            spec=spec,
            optimisation=optimisation,
            disk=disk,
            bandwidth=bandwidth,
            image=image,
            ssh_keys=ssh_keys,
            management=management,
            architecture=architecture,
            blueprint=blueprint,
            managed_care=managed_care,
            server_watch=server_watch,
            add_on=add_on,
        )

        compute_line_config.additional_properties = d
        return compute_line_config

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
