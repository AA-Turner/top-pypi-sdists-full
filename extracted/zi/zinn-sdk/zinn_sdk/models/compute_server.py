from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.compute_server_architecture import ComputeServerArchitecture
from ..models.compute_server_blueprint import ComputeServerBlueprint
from ..models.compute_server_cluster_role import ComputeServerClusterRole
from ..models.compute_server_kind import ComputeServerKind
from ..models.compute_server_licence import ComputeServerLicence
from ..models.compute_server_management import ComputeServerManagement
from ..models.compute_server_management_mode import ComputeServerManagementMode
from ..models.compute_server_message_code_type_1 import ComputeServerMessageCodeType1
from ..models.compute_server_message_code_type_2_type_1 import ComputeServerMessageCodeType2Type1
from ..models.compute_server_message_code_type_3_type_1 import ComputeServerMessageCodeType3Type1
from ..models.compute_server_panel_state import ComputeServerPanelState
from ..models.compute_server_power_state import ComputeServerPowerState
from ..models.compute_server_status import ComputeServerStatus
from ..models.compute_server_traffic_badge_type_1 import ComputeServerTrafficBadgeType1
from ..models.compute_server_traffic_badge_type_2_type_1 import ComputeServerTrafficBadgeType2Type1
from ..models.compute_server_traffic_badge_type_3_type_1 import ComputeServerTrafficBadgeType3Type1
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.compute_panel_lsws_price import ComputePanelLswsPrice
    from ..models.compute_panel_message_refusal import ComputePanelMessageRefusal
    from ..models.compute_server_billing import ComputeServerBilling
    from ..models.compute_server_message_params import ComputeServerMessageParams


T = TypeVar("T", bound="ComputeServer")


@_attrs_define
class ComputeServer:
    """A machine we bought for an organisation. ⛔ Resolved from **our** rows, never from the provider's listing, which is
    the whole reseller account.

        Attributes:
            id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
            name (str): What the customer called it. ⛔ At the provider a machine's name is its row id; confusing the two is
                a cross-tenant defect, so this is the customer's string and nothing else.
            deploy_target (str): Which compute range the machine belongs to.
            plan_code (str): The tier it was bought on, or `""` when it was ordered by size alone.
            provider (str): Our provider id (our own fleet's is `zinn-<location id>`, never a supplier zone code).
            spec (str): The machine size it currently runs. ⛔⛔ An opaque `sz-…` id on a customer response (SUPPLYCHK: a
                supplier's machine code names the supplier, and server suppliers are never shown to customers).
            zone (str): The data centre it runs in, as the Zinn® location id (e.g. `falkenstein`, `london-2`); staff tools
                keep the supplier zone.
            status (ComputeServerStatus): How far the order got — **ours**, and a different fact from `power_state`.
                `pending` is a row with nothing bought and nothing charged; `failed` is the state whose `message` is the only
                thing on the screen worth reading. ⛔ Deliberately separate from `vendor_status`: rounding the provider's word
                into this enum would mean an unrecognised state silently became `active`, and `active` is what unlocks every
                control.
            message (str): Why the order failed, as an English sentence for staff, support and SDK readers. Blank unless
                `failed`, or an `active` machine whose first-start set-up failed (`first_boot_error`). A client renders
                `message_code` instead when it is set.
            vendor_status (str): The provider's own word, verbatim and unrounded. Staff-facing detail; a customer client
                renders `status` and never this.
            power_state (ComputeServerPowerState): What the machine is doing right now. ⛔ **Six values, not two, and the
                four extra ones are the point: a machine mid-transition is not "on".** `unknown` is the honest answer when the
                provider stated none and is never collapsed into `off`. A client polls on the three transitional values.
            addresses (list[str]): Public addresses **if the provider states them**. Empty means *not stated*, never "none"
                — a machine rendered as having no address reads as broken.
            optimisation (str): The stack optimisation profile it was built with, or `""` for none.
            term_months (int | None): The term it was bought on, or null when the provider states none.
            renews_at (None | str): ⛔ **Always null today, and honestly so**: the provider publishes no renewal date, and
                one computed from the order plus the term would be our arithmetic rendered as the provider's fact.
            created_at (str): When the row was created, or `""` when not stated.
            operable (bool): Whether the customer may act on this machine — power, resize, renew, rebuild. ⛔ Read rather
                than re-derived from `status`: the engine refuses every one of those on anything but `active`, **and on anything
                suspended**, so a screen computing its own answer would eventually offer a control the engine refuses.
            image (str): The provider image the machine was built from. Blank on the resold range, which installs one
                managed image and offers no choice.
            suspended (bool): ⛔⛔ **Whether WE stopped it, which is not the same fact as `power_state`.** A stopped machine
                is the customer's own choice and they may start it again; a suspended one is ours and every control refuses
                until an operator lifts it. A screen rendering only the power state would show a Start button that always fails,
                with no explanation available to the person pressing it.
            suspension_reason (str): Why, verbatim, so the customer reads the same sentence support wrote. Blank when the
                machine is in good standing.
            capabilities (list[str]): ⭐⭐ **What this machine's provider can actually do** — capability tokens such as
                `compute:snapshots`, `compute:console`, `compute:firewall`, `compute:backups_manage` and `compute:limits`.

                The two ranges are not alike and a client must not assume they are. The resold range exposes no backup verb, no
                snapshot verb, no firewall and no console; our own cloud exposes all four. A screen renders each optional
                control only when its token is present, which is what lets one server page serve both without offering a button
                that cannot work.

                ⛔ An **empty array is a real answer**, not an error: we could not establish what this range supports, and every
                optional control should hide. It is never a failure of the request — one machine whose credential will not
                resolve must not take a customer's whole fleet listing down with it.
            billing (ComputeServerBilling): How a machine is paid for. `term` machines are charged ahead by a per-machine
                subscription. `metered` machines are charged per started hour from the account balance, at the rate pinned when
                they were ordered, and a calendar month never costs more than `monthly_cap_minor`.
            login_user (str): The account to sign in as. `admin` — key-only, passwordless `sudo`, root login refused — on a
                Zinn® Cloud machine built under the access model; `root` on one built before it.
            blueprint (ComputeServerBlueprint): The software stack installed at first boot. Blank for none.
            cluster_id (str): The cluster this machine is a node of, or blank.
            cluster_role (ComputeServerClusterRole):
            management (ComputeServerManagement): As ordered — `panel` (With the Zinn® panel) or `bare` (I manage it). ⛔ Not
                `management_mode`, which is the paid Managed Care add-on.
            panel_state (ComputeServerPanelState): What is REALLY on the machine — blank (nothing of ours), `enrolling`,
                `managed` or `failed`. The server page shows the panel from this, never from `management`.
            panel_message (str): Customer-facing reason a panel enrolment failed, in English; blank otherwise. ⛔ Only ever a
                registered `refusal.enrol.*` sentence — a failure no refusal names (an SSH or vendor error) is withheld as
                blank, never shown raw. Render `panel_message_refusal` in the reader's language when present.
            management_mode (ComputeServerManagementMode | Unset): SERVERCARE-r1: who looks after this machine
                (`engine.compute.care`). `zinn_managed_paused` = care add-on held while the account is not in good standing.
                SERVERWATCH: `zinn_watch` / `zinn_watch_paused` = Server Watch held, paid / not in good standing.
            traffic_badge (ComputeServerTrafficBadgeType1 | ComputeServerTrafficBadgeType2Type1 |
                ComputeServerTrafficBadgeType3Type1 | None | Unset): The servers-list traffic badge. `stopped` = the traffic cap
                has the machine powered off (add a pack, or it starts at the reset); `run_out` = this month's use has reached
                the allowance plus active packs. `null` = on track, no reading yet, unmetered, or a family account (never
                metered). An allowance of 0 or unknown is never a cap.
            kind (ComputeServerKind | Unset): What kind of machine it is, read server-side from the real size.
            licence (ComputeServerLicence | Unset): `windows` when the size carries a Windows Server licence, else `""`;
                read server-side from the real size.
            message_code (ComputeServerMessageCodeType1 | ComputeServerMessageCodeType2Type1 |
                ComputeServerMessageCodeType3Type1 | None | Unset): NIGHTFIX1114 FAILEDSRV: the half of `message` a client
                renders, as a stable code it translates (the platform ships in 58 languages; `message` is English).
                `build_failed_ticket` (we opened support ticket `message_params.ticket_id`), `build_failed_no_ticket` (the
                ticket could not be opened), `build_retry_held` (a retried rebuild failed again and we are on it),
                `build_never_built_not_charged` (: the supplier never built the machine and the customer is not charged for it),
                `first_boot_error` (: on an `active` machine, its first-start set-up (cloud-init) reported an error; the machine
                runs and dev was alerted), `boot_unreachable` / `boot_unreachable_ticket` (GPUINVEST: a `failed` machine that
                was created but never came online; we are aware and working on it, nothing is charged, ticket
                `message_params.ticket_id` when one opened). Null when `message` is blank or not one of these; the client then
                shows `message`.
            message_params (ComputeServerMessageParams | Unset): The values `message_code` interpolates; `ticket_id` for
                `build_failed_ticket`, otherwise empty.
            terminated_at (datetime.datetime | None | Unset): When the machine was terminated; null while it exists. A
                terminated server leaves the servers list and the last five from the past 7 days appear in a collapsed "recently
                deleted" panel.
            architecture (ComputeServerArchitecture | Unset): r15. The CPU family the machine was built on. An `arm` machine
                takes only the add-ons proven on Arm (`AddOnOffer.arm_supported_images`).
            panel_message_refusal (ComputePanelMessageRefusal | None | Unset):
            panel_setup_started_at (datetime.datetime | None | Unset): When the Zinn® panel set-up began, while
                `panel_state` is `enrolling`; null otherwise. The server page shows how long it has run.
            panel_setup_typical_minutes (int | Unset): How long a panel set-up usually takes, in minutes (measured: median
                42 from the order; the box builds the web server and every PHP). The server page says it up front.
            panel_setup_overdue_minutes (int | Unset): Past this many minutes of set-up (above the measured p95 of 72) the
                server page says the set-up is taking longer than usual and that we have been alerted and are checking it; the
                staff alert on a slow set-up fires by the same age.
            panel_lsws_offered (bool | Unset): TESTSERVER r3: LiteSpeed Enterprise IS offered on this machine although its
                Zinn® panel serves sites with OpenLiteSpeed — the panel is built (`panel_state: managed`) and the OpenLiteSpeed
                -> LiteSpeed Enterprise switch is on for this organisation. False otherwise; the dashboard hides the LiteSpeed
                add-ons on a panel machine unless this is true. CP-LSWS r5: an Arm machine is offered it too (the pinned aarch64
                LiteSpeed Enterprise pack); only a bare Arm machine is refused the flat add-on
                (`refusal.compute.addOnNotOnArm`).
            panel_lsws_price (ComputePanelLswsPrice | None | Unset): CP-LSWS r3: what LiteSpeed Enterprise costs on THIS
                machine, by its vCPU tier, in the machine's billed currency. Sent wherever buy charges the tier: an offered
                built panel AND a panel order whose panel is pending or failed (BUILD-CLOUD r411). Null when buying LiteSpeed
                here is not tier-priced or when no tier row can price it (buying it is then refused). Always null on a
                terminated machine (BUILD-CLOUD r440).
            panel_sites_unseparated (bool | Unset): The Zinn® panel runs on this machine or is being put there (ours, or the
                customer's own connected server), so the sites on it are NOT separated from each other: no per-site share of
                processor, memory or disk and no per-site cage. The panel does not run on CloudLinux, so the CloudLinux add-on
                is refused here (`refusal.compute.panelCloudLinuxNotYet`). False on a machine without the panel and on a
                cancelled one. The server page shows a plain note when true.
            panel_cloudlinux_offered (bool | Unset): CloudLinux for the Zinn® panel is offered on this machine: its panel is
                built and the `panel_cloudlinux` launch switch reaches the org (pilot orgs only while it is off). Two add-on
                codes: `cloudlinux_panel_5` (up to 5 hosting accounts, USD 24.99 a month) and `cloudlinux_panel_unlimited` (USD
                36.99 a month). Each binds one CloudLinux IP licence, converts the machine to CloudLinux and puts every account
                in its own cage (CageFS). Elsewhere `buyComputeServerAddOn` refuses them with
                `refusal.compute.panelCloudLinuxNotOffered`; a machine with more than 5 sites is refused the 5-account code with
                `refusal.compute.panelCloudLinuxTooManyAccounts`.
    """

    id: UUID
    name: str
    deploy_target: str
    plan_code: str
    provider: str
    spec: str
    zone: str
    status: ComputeServerStatus
    message: str
    vendor_status: str
    power_state: ComputeServerPowerState
    addresses: list[str]
    optimisation: str
    term_months: int | None
    renews_at: None | str
    created_at: str
    operable: bool
    image: str
    suspended: bool
    suspension_reason: str
    capabilities: list[str]
    billing: ComputeServerBilling
    login_user: str
    blueprint: ComputeServerBlueprint
    cluster_id: str
    cluster_role: ComputeServerClusterRole
    management: ComputeServerManagement
    panel_state: ComputeServerPanelState
    panel_message: str
    management_mode: ComputeServerManagementMode | Unset = UNSET
    traffic_badge: (
        ComputeServerTrafficBadgeType1
        | ComputeServerTrafficBadgeType2Type1
        | ComputeServerTrafficBadgeType3Type1
        | None
        | Unset
    ) = UNSET
    kind: ComputeServerKind | Unset = UNSET
    licence: ComputeServerLicence | Unset = UNSET
    message_code: (
        ComputeServerMessageCodeType1
        | ComputeServerMessageCodeType2Type1
        | ComputeServerMessageCodeType3Type1
        | None
        | Unset
    ) = UNSET
    message_params: ComputeServerMessageParams | Unset = UNSET
    terminated_at: datetime.datetime | None | Unset = UNSET
    architecture: ComputeServerArchitecture | Unset = UNSET
    panel_message_refusal: ComputePanelMessageRefusal | None | Unset = UNSET
    panel_setup_started_at: datetime.datetime | None | Unset = UNSET
    panel_setup_typical_minutes: int | Unset = UNSET
    panel_setup_overdue_minutes: int | Unset = UNSET
    panel_lsws_offered: bool | Unset = UNSET
    panel_lsws_price: ComputePanelLswsPrice | None | Unset = UNSET
    panel_sites_unseparated: bool | Unset = UNSET
    panel_cloudlinux_offered: bool | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        from ..models.compute_panel_lsws_price import ComputePanelLswsPrice  # noqa: PLC0415
        from ..models.compute_panel_message_refusal import ComputePanelMessageRefusal  # noqa: PLC0415

        id = str(self.id)

        name = self.name

        deploy_target = self.deploy_target

        plan_code = self.plan_code

        provider = self.provider

        spec = self.spec

        zone = self.zone

        status = self.status.value

        message = self.message

        vendor_status = self.vendor_status

        power_state = self.power_state.value

        addresses = self.addresses

        optimisation = self.optimisation

        term_months: int | None
        term_months = self.term_months

        renews_at: None | str
        renews_at = self.renews_at

        created_at = self.created_at

        operable = self.operable

        image = self.image

        suspended = self.suspended

        suspension_reason = self.suspension_reason

        capabilities = self.capabilities

        billing = self.billing.to_dict()

        login_user = self.login_user

        blueprint = self.blueprint.value

        cluster_id = self.cluster_id

        cluster_role = self.cluster_role.value

        management = self.management.value

        panel_state = self.panel_state.value

        panel_message = self.panel_message

        management_mode: str | Unset = UNSET
        if not isinstance(self.management_mode, Unset):
            management_mode = self.management_mode.value

        traffic_badge: None | str | Unset
        if isinstance(self.traffic_badge, Unset):
            traffic_badge = UNSET
        elif isinstance(self.traffic_badge, ComputeServerTrafficBadgeType1):
            traffic_badge = self.traffic_badge.value
        elif isinstance(self.traffic_badge, ComputeServerTrafficBadgeType2Type1):
            traffic_badge = self.traffic_badge.value
        elif isinstance(self.traffic_badge, ComputeServerTrafficBadgeType3Type1):
            traffic_badge = self.traffic_badge.value
        else:
            traffic_badge = self.traffic_badge

        kind: str | Unset = UNSET
        if not isinstance(self.kind, Unset):
            kind = self.kind.value

        licence: str | Unset = UNSET
        if not isinstance(self.licence, Unset):
            licence = self.licence.value

        message_code: None | str | Unset
        if isinstance(self.message_code, Unset):
            message_code = UNSET
        elif isinstance(self.message_code, ComputeServerMessageCodeType1):
            message_code = self.message_code.value
        elif isinstance(self.message_code, ComputeServerMessageCodeType2Type1):
            message_code = self.message_code.value
        elif isinstance(self.message_code, ComputeServerMessageCodeType3Type1):
            message_code = self.message_code.value
        else:
            message_code = self.message_code

        message_params: dict[str, Any] | Unset = UNSET
        if not isinstance(self.message_params, Unset):
            message_params = self.message_params.to_dict()

        terminated_at: None | str | Unset
        if isinstance(self.terminated_at, Unset):
            terminated_at = UNSET
        elif isinstance(self.terminated_at, datetime.datetime):
            terminated_at = self.terminated_at.isoformat()
        else:
            terminated_at = self.terminated_at

        architecture: str | Unset = UNSET
        if not isinstance(self.architecture, Unset):
            architecture = self.architecture.value

        panel_message_refusal: dict[str, Any] | None | Unset
        if isinstance(self.panel_message_refusal, Unset):
            panel_message_refusal = UNSET
        elif isinstance(self.panel_message_refusal, ComputePanelMessageRefusal):
            panel_message_refusal = self.panel_message_refusal.to_dict()
        else:
            panel_message_refusal = self.panel_message_refusal

        panel_setup_started_at: None | str | Unset
        if isinstance(self.panel_setup_started_at, Unset):
            panel_setup_started_at = UNSET
        elif isinstance(self.panel_setup_started_at, datetime.datetime):
            panel_setup_started_at = self.panel_setup_started_at.isoformat()
        else:
            panel_setup_started_at = self.panel_setup_started_at

        panel_setup_typical_minutes = self.panel_setup_typical_minutes

        panel_setup_overdue_minutes = self.panel_setup_overdue_minutes

        panel_lsws_offered = self.panel_lsws_offered

        panel_lsws_price: dict[str, Any] | None | Unset
        if isinstance(self.panel_lsws_price, Unset):
            panel_lsws_price = UNSET
        elif isinstance(self.panel_lsws_price, ComputePanelLswsPrice):
            panel_lsws_price = self.panel_lsws_price.to_dict()
        else:
            panel_lsws_price = self.panel_lsws_price

        panel_sites_unseparated = self.panel_sites_unseparated

        panel_cloudlinux_offered = self.panel_cloudlinux_offered

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "name": name,
                "deploy_target": deploy_target,
                "plan_code": plan_code,
                "provider": provider,
                "spec": spec,
                "zone": zone,
                "status": status,
                "message": message,
                "vendor_status": vendor_status,
                "power_state": power_state,
                "addresses": addresses,
                "optimisation": optimisation,
                "term_months": term_months,
                "renews_at": renews_at,
                "created_at": created_at,
                "operable": operable,
                "image": image,
                "suspended": suspended,
                "suspension_reason": suspension_reason,
                "capabilities": capabilities,
                "billing": billing,
                "login_user": login_user,
                "blueprint": blueprint,
                "cluster_id": cluster_id,
                "cluster_role": cluster_role,
                "management": management,
                "panel_state": panel_state,
                "panel_message": panel_message,
            }
        )
        if management_mode is not UNSET:
            field_dict["management_mode"] = management_mode
        if traffic_badge is not UNSET:
            field_dict["traffic_badge"] = traffic_badge
        if kind is not UNSET:
            field_dict["kind"] = kind
        if licence is not UNSET:
            field_dict["licence"] = licence
        if message_code is not UNSET:
            field_dict["message_code"] = message_code
        if message_params is not UNSET:
            field_dict["message_params"] = message_params
        if terminated_at is not UNSET:
            field_dict["terminated_at"] = terminated_at
        if architecture is not UNSET:
            field_dict["architecture"] = architecture
        if panel_message_refusal is not UNSET:
            field_dict["panel_message_refusal"] = panel_message_refusal
        if panel_setup_started_at is not UNSET:
            field_dict["panel_setup_started_at"] = panel_setup_started_at
        if panel_setup_typical_minutes is not UNSET:
            field_dict["panel_setup_typical_minutes"] = panel_setup_typical_minutes
        if panel_setup_overdue_minutes is not UNSET:
            field_dict["panel_setup_overdue_minutes"] = panel_setup_overdue_minutes
        if panel_lsws_offered is not UNSET:
            field_dict["panel_lsws_offered"] = panel_lsws_offered
        if panel_lsws_price is not UNSET:
            field_dict["panel_lsws_price"] = panel_lsws_price
        if panel_sites_unseparated is not UNSET:
            field_dict["panel_sites_unseparated"] = panel_sites_unseparated
        if panel_cloudlinux_offered is not UNSET:
            field_dict["panel_cloudlinux_offered"] = panel_cloudlinux_offered

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.compute_panel_lsws_price import ComputePanelLswsPrice  # noqa: PLC0415
        from ..models.compute_panel_message_refusal import ComputePanelMessageRefusal  # noqa: PLC0415
        from ..models.compute_server_billing import ComputeServerBilling  # noqa: PLC0415
        from ..models.compute_server_message_params import ComputeServerMessageParams  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        name = d.pop("name")

        deploy_target = d.pop("deploy_target")

        plan_code = d.pop("plan_code")

        provider = d.pop("provider")

        spec = d.pop("spec")

        zone = d.pop("zone")

        status = ComputeServerStatus(d.pop("status"))

        message = d.pop("message")

        vendor_status = d.pop("vendor_status")

        power_state = ComputeServerPowerState(d.pop("power_state"))

        addresses = cast(list[str], d.pop("addresses"))

        optimisation = d.pop("optimisation")

        def _parse_term_months(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        term_months = _parse_term_months(d.pop("term_months"))

        def _parse_renews_at(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        renews_at = _parse_renews_at(d.pop("renews_at"))

        created_at = d.pop("created_at")

        operable = d.pop("operable")

        image = d.pop("image")

        suspended = d.pop("suspended")

        suspension_reason = d.pop("suspension_reason")

        capabilities = cast(list[str], d.pop("capabilities"))

        billing = ComputeServerBilling.from_dict(d.pop("billing"))

        login_user = d.pop("login_user")

        blueprint = ComputeServerBlueprint(d.pop("blueprint"))

        cluster_id = d.pop("cluster_id")

        cluster_role = ComputeServerClusterRole(d.pop("cluster_role"))

        management = ComputeServerManagement(d.pop("management"))

        panel_state = ComputeServerPanelState(d.pop("panel_state"))

        panel_message = d.pop("panel_message")

        _management_mode = d.pop("management_mode", UNSET)
        management_mode: ComputeServerManagementMode | Unset
        if isinstance(_management_mode, Unset):
            management_mode = UNSET
        else:
            management_mode = ComputeServerManagementMode(_management_mode)

        def _parse_traffic_badge(
            data: object,
        ) -> (
            ComputeServerTrafficBadgeType1
            | ComputeServerTrafficBadgeType2Type1
            | ComputeServerTrafficBadgeType3Type1
            | None
            | Unset
        ):
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                traffic_badge_type_1 = ComputeServerTrafficBadgeType1(data)

                return traffic_badge_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                traffic_badge_type_2_type_1 = ComputeServerTrafficBadgeType2Type1(data)

                return traffic_badge_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                traffic_badge_type_3_type_1 = ComputeServerTrafficBadgeType3Type1(data)

                return traffic_badge_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                ComputeServerTrafficBadgeType1
                | ComputeServerTrafficBadgeType2Type1
                | ComputeServerTrafficBadgeType3Type1
                | None
                | Unset,
                data,
            )

        traffic_badge = _parse_traffic_badge(d.pop("traffic_badge", UNSET))

        _kind = d.pop("kind", UNSET)
        kind: ComputeServerKind | Unset
        if isinstance(_kind, Unset):
            kind = UNSET
        else:
            kind = ComputeServerKind(_kind)

        _licence = d.pop("licence", UNSET)
        licence: ComputeServerLicence | Unset
        if isinstance(_licence, Unset):
            licence = UNSET
        else:
            licence = ComputeServerLicence(_licence)

        def _parse_message_code(
            data: object,
        ) -> (
            ComputeServerMessageCodeType1
            | ComputeServerMessageCodeType2Type1
            | ComputeServerMessageCodeType3Type1
            | None
            | Unset
        ):
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                message_code_type_1 = ComputeServerMessageCodeType1(data)

                return message_code_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                message_code_type_2_type_1 = ComputeServerMessageCodeType2Type1(data)

                return message_code_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                message_code_type_3_type_1 = ComputeServerMessageCodeType3Type1(data)

                return message_code_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                ComputeServerMessageCodeType1
                | ComputeServerMessageCodeType2Type1
                | ComputeServerMessageCodeType3Type1
                | None
                | Unset,
                data,
            )

        message_code = _parse_message_code(d.pop("message_code", UNSET))

        _message_params = d.pop("message_params", UNSET)
        message_params: ComputeServerMessageParams | Unset
        if isinstance(_message_params, Unset):
            message_params = UNSET
        else:
            message_params = ComputeServerMessageParams.from_dict(_message_params)

        def _parse_terminated_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                terminated_at_type_0 = datetime.datetime.fromisoformat(data)

                return terminated_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        terminated_at = _parse_terminated_at(d.pop("terminated_at", UNSET))

        _architecture = d.pop("architecture", UNSET)
        architecture: ComputeServerArchitecture | Unset
        if isinstance(_architecture, Unset):
            architecture = UNSET
        else:
            architecture = ComputeServerArchitecture(_architecture)

        def _parse_panel_message_refusal(data: object) -> ComputePanelMessageRefusal | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                panel_message_refusal_type_0 = ComputePanelMessageRefusal.from_dict(data)

                return panel_message_refusal_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ComputePanelMessageRefusal | None | Unset, data)

        panel_message_refusal = _parse_panel_message_refusal(d.pop("panel_message_refusal", UNSET))

        def _parse_panel_setup_started_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                panel_setup_started_at_type_0 = datetime.datetime.fromisoformat(data)

                return panel_setup_started_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        panel_setup_started_at = _parse_panel_setup_started_at(d.pop("panel_setup_started_at", UNSET))

        panel_setup_typical_minutes = d.pop("panel_setup_typical_minutes", UNSET)

        panel_setup_overdue_minutes = d.pop("panel_setup_overdue_minutes", UNSET)

        panel_lsws_offered = d.pop("panel_lsws_offered", UNSET)

        def _parse_panel_lsws_price(data: object) -> ComputePanelLswsPrice | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                panel_lsws_price_type_0 = ComputePanelLswsPrice.from_dict(data)

                return panel_lsws_price_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ComputePanelLswsPrice | None | Unset, data)

        panel_lsws_price = _parse_panel_lsws_price(d.pop("panel_lsws_price", UNSET))

        panel_sites_unseparated = d.pop("panel_sites_unseparated", UNSET)

        panel_cloudlinux_offered = d.pop("panel_cloudlinux_offered", UNSET)

        compute_server = cls(
            id=id,
            name=name,
            deploy_target=deploy_target,
            plan_code=plan_code,
            provider=provider,
            spec=spec,
            zone=zone,
            status=status,
            message=message,
            vendor_status=vendor_status,
            power_state=power_state,
            addresses=addresses,
            optimisation=optimisation,
            term_months=term_months,
            renews_at=renews_at,
            created_at=created_at,
            operable=operable,
            image=image,
            suspended=suspended,
            suspension_reason=suspension_reason,
            capabilities=capabilities,
            billing=billing,
            login_user=login_user,
            blueprint=blueprint,
            cluster_id=cluster_id,
            cluster_role=cluster_role,
            management=management,
            panel_state=panel_state,
            panel_message=panel_message,
            management_mode=management_mode,
            traffic_badge=traffic_badge,
            kind=kind,
            licence=licence,
            message_code=message_code,
            message_params=message_params,
            terminated_at=terminated_at,
            architecture=architecture,
            panel_message_refusal=panel_message_refusal,
            panel_setup_started_at=panel_setup_started_at,
            panel_setup_typical_minutes=panel_setup_typical_minutes,
            panel_setup_overdue_minutes=panel_setup_overdue_minutes,
            panel_lsws_offered=panel_lsws_offered,
            panel_lsws_price=panel_lsws_price,
            panel_sites_unseparated=panel_sites_unseparated,
            panel_cloudlinux_offered=panel_cloudlinux_offered,
        )

        return compute_server
