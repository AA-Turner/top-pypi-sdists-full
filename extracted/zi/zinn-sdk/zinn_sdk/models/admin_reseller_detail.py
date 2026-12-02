from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.reseller_program_pending_reason_type_1 import ResellerProgramPendingReasonType1
from ..models.reseller_program_pending_reason_type_2_type_1 import ResellerProgramPendingReasonType2Type1
from ..models.reseller_program_pending_reason_type_3_type_1 import ResellerProgramPendingReasonType3Type1
from ..models.reseller_program_status import ResellerProgramStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.admin_reseller_client import AdminResellerClient
    from ..models.admin_reseller_detail_sites_by_line import AdminResellerDetailSitesByLine
    from ..models.admin_reseller_gateway import AdminResellerGateway
    from ..models.admin_reseller_line_offering import AdminResellerLineOffering
    from ..models.admin_reseller_offering import AdminResellerOffering
    from ..models.admin_reseller_price_row import AdminResellerPriceRow
    from ..models.admin_reseller_statement_summary import AdminResellerStatementSummary
    from ..models.admin_reseller_vendor_cost import AdminResellerVendorCost
    from ..models.reseller_nameservers import ResellerNameservers


T = TypeVar("T", bound="AdminResellerDetail")


@_attrs_define
class AdminResellerDetail:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        status (ResellerProgramStatus): Set by Zinn®, never by the reseller. `pending` can price but not sell.
        billing_day (int): Day of month the wholesale statement closes. Capped at 28 so every month has one — an anchor
            that moves double-bills at the seam.
        default_markup_bps (int): Basis points added to Zinn®'s list price for plans you have not priced explicitly. 0
            means "sell at list", which is not zero margin — you still keep the wholesale discount.
        has_invoicing_entity (bool): Whether we hold the company details your client invoices are issued under. False
            means you cannot invoice a client yet.
        can_sell (bool):
        created_at (datetime.datetime):
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_name (str):
        gateways (list[AdminResellerGateway]):
        can_pay_us (bool):
        lines (list[AdminResellerLineOffering]):
        prices (list[AdminResellerPriceRow]):
        clients (list[AdminResellerClient]):
        sites_by_line (AdminResellerDetailSitesByLine):
        site_count (int):
        blockers (list[str]):
        offering (AdminResellerOffering):
        enrolled (bool | Unset): `true` on the read of an enrolled org (`GET /v1/reseller/program`), which also answers
            `enrolled: false` for an org that is not enrolled.
        legal_entity_id (None | Unset | UUID): Your own issuing entity for invoices to your clients.
        bills_clients_directly (bool | Unset): Whether you invoice your own clients outside our system. When `true` we
            raise no document to them at all, and `has_invoicing_entity` being false is then a finished state rather than
            something still to do.
        collect_on_platform_gateway (bool | Unset): Whether your clients may check out on Zinn®'s payment account when
            you have usable gateway connected of your own. `true` (the default) means a client is never blocked by your
            onboarding: we take the payment, and credit what we collected back to you on your next wholesale statement, so
            you are billed the net. `false` restores the refusal — your clients cannot buy until you connect a gateway,
            which is the right setting only if you must be the sole merchant of record for them.
        trial_ends_at (datetime.datetime | None | Unset): When this reseller's card-free 14-day trial ends (open sign-
            up, owner 2026-11-18). `null` when the org never had a reseller trial.
        pending_reason (None | ResellerProgramPendingReasonType1 | ResellerProgramPendingReasonType2Type1 |
            ResellerProgramPendingReasonType3Type1 | Unset): Why a `pending` applicant was not made a reseller at once, so
            the screen can name the step to take (for example, confirm your e-mail address). `null` unless the status is
            `pending`.
        plugin_affiliates_enabled (bool | Unset): RESELLMKT1113 (owner 2026-11-13): whether this reseller sees our Pro-
            plugin affiliate programmes. Default true. Turning it off never claws back commission already earned. Present on
            the programme and its drill-down, not on table rows.
        latest_statement (AdminResellerStatementSummary | None | Unset):
        vendor_cost (AdminResellerVendorCost | None | Unset):
        nameservers (None | ResellerNameservers | Unset):
    """

    id: UUID
    status: ResellerProgramStatus
    billing_day: int
    default_markup_bps: int
    has_invoicing_entity: bool
    can_sell: bool
    created_at: datetime.datetime
    org_id: UUID
    org_name: str
    gateways: list[AdminResellerGateway]
    can_pay_us: bool
    lines: list[AdminResellerLineOffering]
    prices: list[AdminResellerPriceRow]
    clients: list[AdminResellerClient]
    sites_by_line: AdminResellerDetailSitesByLine
    site_count: int
    blockers: list[str]
    offering: AdminResellerOffering
    enrolled: bool | Unset = UNSET
    legal_entity_id: None | Unset | UUID = UNSET
    bills_clients_directly: bool | Unset = UNSET
    collect_on_platform_gateway: bool | Unset = UNSET
    trial_ends_at: datetime.datetime | None | Unset = UNSET
    pending_reason: (
        None
        | ResellerProgramPendingReasonType1
        | ResellerProgramPendingReasonType2Type1
        | ResellerProgramPendingReasonType3Type1
        | Unset
    ) = UNSET
    plugin_affiliates_enabled: bool | Unset = UNSET
    latest_statement: AdminResellerStatementSummary | None | Unset = UNSET
    vendor_cost: AdminResellerVendorCost | None | Unset = UNSET
    nameservers: None | ResellerNameservers | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.admin_reseller_statement_summary import AdminResellerStatementSummary  # noqa: PLC0415
        from ..models.admin_reseller_vendor_cost import AdminResellerVendorCost  # noqa: PLC0415
        from ..models.reseller_nameservers import ResellerNameservers  # noqa: PLC0415

        id = str(self.id)

        status = self.status.value

        billing_day = self.billing_day

        default_markup_bps = self.default_markup_bps

        has_invoicing_entity = self.has_invoicing_entity

        can_sell = self.can_sell

        created_at = self.created_at.isoformat()

        org_id = str(self.org_id)

        org_name = self.org_name

        gateways = []
        for gateways_item_data in self.gateways:
            gateways_item = gateways_item_data.to_dict()
            gateways.append(gateways_item)

        can_pay_us = self.can_pay_us

        lines = []
        for lines_item_data in self.lines:
            lines_item = lines_item_data.to_dict()
            lines.append(lines_item)

        prices = []
        for prices_item_data in self.prices:
            prices_item = prices_item_data.to_dict()
            prices.append(prices_item)

        clients = []
        for clients_item_data in self.clients:
            clients_item = clients_item_data.to_dict()
            clients.append(clients_item)

        sites_by_line = self.sites_by_line.to_dict()

        site_count = self.site_count

        blockers = self.blockers

        offering = self.offering.to_dict()

        enrolled = self.enrolled

        legal_entity_id: None | str | Unset
        if isinstance(self.legal_entity_id, Unset):
            legal_entity_id = UNSET
        elif isinstance(self.legal_entity_id, UUID):
            legal_entity_id = str(self.legal_entity_id)
        else:
            legal_entity_id = self.legal_entity_id

        bills_clients_directly = self.bills_clients_directly

        collect_on_platform_gateway = self.collect_on_platform_gateway

        trial_ends_at: None | str | Unset
        if isinstance(self.trial_ends_at, Unset):
            trial_ends_at = UNSET
        elif isinstance(self.trial_ends_at, datetime.datetime):
            trial_ends_at = self.trial_ends_at.isoformat()
        else:
            trial_ends_at = self.trial_ends_at

        pending_reason: None | str | Unset
        if isinstance(self.pending_reason, Unset):
            pending_reason = UNSET
        elif isinstance(self.pending_reason, ResellerProgramPendingReasonType1):
            pending_reason = self.pending_reason.value
        elif isinstance(self.pending_reason, ResellerProgramPendingReasonType2Type1):
            pending_reason = self.pending_reason.value
        elif isinstance(self.pending_reason, ResellerProgramPendingReasonType3Type1):
            pending_reason = self.pending_reason.value
        else:
            pending_reason = self.pending_reason

        plugin_affiliates_enabled = self.plugin_affiliates_enabled

        latest_statement: dict[str, Any] | None | Unset
        if isinstance(self.latest_statement, Unset):
            latest_statement = UNSET
        elif isinstance(self.latest_statement, AdminResellerStatementSummary):
            latest_statement = self.latest_statement.to_dict()
        else:
            latest_statement = self.latest_statement

        vendor_cost: dict[str, Any] | None | Unset
        if isinstance(self.vendor_cost, Unset):
            vendor_cost = UNSET
        elif isinstance(self.vendor_cost, AdminResellerVendorCost):
            vendor_cost = self.vendor_cost.to_dict()
        else:
            vendor_cost = self.vendor_cost

        nameservers: dict[str, Any] | None | Unset
        if isinstance(self.nameservers, Unset):
            nameservers = UNSET
        elif isinstance(self.nameservers, ResellerNameservers):
            nameservers = self.nameservers.to_dict()
        else:
            nameservers = self.nameservers

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "status": status,
                "billing_day": billing_day,
                "default_markup_bps": default_markup_bps,
                "has_invoicing_entity": has_invoicing_entity,
                "can_sell": can_sell,
                "created_at": created_at,
                "org_id": org_id,
                "org_name": org_name,
                "gateways": gateways,
                "can_pay_us": can_pay_us,
                "lines": lines,
                "prices": prices,
                "clients": clients,
                "sites_by_line": sites_by_line,
                "site_count": site_count,
                "blockers": blockers,
                "offering": offering,
            }
        )
        if enrolled is not UNSET:
            field_dict["enrolled"] = enrolled
        if legal_entity_id is not UNSET:
            field_dict["legal_entity_id"] = legal_entity_id
        if bills_clients_directly is not UNSET:
            field_dict["bills_clients_directly"] = bills_clients_directly
        if collect_on_platform_gateway is not UNSET:
            field_dict["collect_on_platform_gateway"] = collect_on_platform_gateway
        if trial_ends_at is not UNSET:
            field_dict["trial_ends_at"] = trial_ends_at
        if pending_reason is not UNSET:
            field_dict["pending_reason"] = pending_reason
        if plugin_affiliates_enabled is not UNSET:
            field_dict["plugin_affiliates_enabled"] = plugin_affiliates_enabled
        if latest_statement is not UNSET:
            field_dict["latest_statement"] = latest_statement
        if vendor_cost is not UNSET:
            field_dict["vendor_cost"] = vendor_cost
        if nameservers is not UNSET:
            field_dict["nameservers"] = nameservers

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_reseller_client import AdminResellerClient  # noqa: PLC0415
        from ..models.admin_reseller_detail_sites_by_line import AdminResellerDetailSitesByLine  # noqa: PLC0415
        from ..models.admin_reseller_gateway import AdminResellerGateway  # noqa: PLC0415
        from ..models.admin_reseller_line_offering import AdminResellerLineOffering  # noqa: PLC0415
        from ..models.admin_reseller_offering import AdminResellerOffering  # noqa: PLC0415
        from ..models.admin_reseller_price_row import AdminResellerPriceRow  # noqa: PLC0415
        from ..models.admin_reseller_statement_summary import AdminResellerStatementSummary  # noqa: PLC0415
        from ..models.admin_reseller_vendor_cost import AdminResellerVendorCost  # noqa: PLC0415
        from ..models.reseller_nameservers import ResellerNameservers  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        status = ResellerProgramStatus(d.pop("status"))

        billing_day = d.pop("billing_day")

        default_markup_bps = d.pop("default_markup_bps")

        has_invoicing_entity = d.pop("has_invoicing_entity")

        can_sell = d.pop("can_sell")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        org_id = UUID(d.pop("org_id"))

        org_name = d.pop("org_name")

        gateways = []
        _gateways = d.pop("gateways")
        for gateways_item_data in _gateways:
            gateways_item = AdminResellerGateway.from_dict(gateways_item_data)

            gateways.append(gateways_item)

        can_pay_us = d.pop("can_pay_us")

        lines = []
        _lines = d.pop("lines")
        for lines_item_data in _lines:
            lines_item = AdminResellerLineOffering.from_dict(lines_item_data)

            lines.append(lines_item)

        prices = []
        _prices = d.pop("prices")
        for prices_item_data in _prices:
            prices_item = AdminResellerPriceRow.from_dict(prices_item_data)

            prices.append(prices_item)

        clients = []
        _clients = d.pop("clients")
        for clients_item_data in _clients:
            clients_item = AdminResellerClient.from_dict(clients_item_data)

            clients.append(clients_item)

        sites_by_line = AdminResellerDetailSitesByLine.from_dict(d.pop("sites_by_line"))

        site_count = d.pop("site_count")

        blockers = cast(list[str], d.pop("blockers"))

        offering = AdminResellerOffering.from_dict(d.pop("offering"))

        enrolled = d.pop("enrolled", UNSET)

        def _parse_legal_entity_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                legal_entity_id_type_0 = UUID(data)

                return legal_entity_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        legal_entity_id = _parse_legal_entity_id(d.pop("legal_entity_id", UNSET))

        bills_clients_directly = d.pop("bills_clients_directly", UNSET)

        collect_on_platform_gateway = d.pop("collect_on_platform_gateway", UNSET)

        def _parse_trial_ends_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                trial_ends_at_type_0 = datetime.datetime.fromisoformat(data)

                return trial_ends_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        trial_ends_at = _parse_trial_ends_at(d.pop("trial_ends_at", UNSET))

        def _parse_pending_reason(
            data: object,
        ) -> (
            None
            | ResellerProgramPendingReasonType1
            | ResellerProgramPendingReasonType2Type1
            | ResellerProgramPendingReasonType3Type1
            | Unset
        ):
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                pending_reason_type_1 = ResellerProgramPendingReasonType1(data)

                return pending_reason_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                pending_reason_type_2_type_1 = ResellerProgramPendingReasonType2Type1(data)

                return pending_reason_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                pending_reason_type_3_type_1 = ResellerProgramPendingReasonType3Type1(data)

                return pending_reason_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                None
                | ResellerProgramPendingReasonType1
                | ResellerProgramPendingReasonType2Type1
                | ResellerProgramPendingReasonType3Type1
                | Unset,
                data,
            )

        pending_reason = _parse_pending_reason(d.pop("pending_reason", UNSET))

        plugin_affiliates_enabled = d.pop("plugin_affiliates_enabled", UNSET)

        def _parse_latest_statement(data: object) -> AdminResellerStatementSummary | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                latest_statement_type_0 = AdminResellerStatementSummary.from_dict(data)

                return latest_statement_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdminResellerStatementSummary | None | Unset, data)

        latest_statement = _parse_latest_statement(d.pop("latest_statement", UNSET))

        def _parse_vendor_cost(data: object) -> AdminResellerVendorCost | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                vendor_cost_type_0 = AdminResellerVendorCost.from_dict(data)

                return vendor_cost_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdminResellerVendorCost | None | Unset, data)

        vendor_cost = _parse_vendor_cost(d.pop("vendor_cost", UNSET))

        def _parse_nameservers(data: object) -> None | ResellerNameservers | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                nameservers_type_0 = ResellerNameservers.from_dict(data)

                return nameservers_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | ResellerNameservers | Unset, data)

        nameservers = _parse_nameservers(d.pop("nameservers", UNSET))

        admin_reseller_detail = cls(
            id=id,
            status=status,
            billing_day=billing_day,
            default_markup_bps=default_markup_bps,
            has_invoicing_entity=has_invoicing_entity,
            can_sell=can_sell,
            created_at=created_at,
            org_id=org_id,
            org_name=org_name,
            gateways=gateways,
            can_pay_us=can_pay_us,
            lines=lines,
            prices=prices,
            clients=clients,
            sites_by_line=sites_by_line,
            site_count=site_count,
            blockers=blockers,
            offering=offering,
            enrolled=enrolled,
            legal_entity_id=legal_entity_id,
            bills_clients_directly=bills_clients_directly,
            collect_on_platform_gateway=collect_on_platform_gateway,
            trial_ends_at=trial_ends_at,
            pending_reason=pending_reason,
            plugin_affiliates_enabled=plugin_affiliates_enabled,
            latest_statement=latest_statement,
            vendor_cost=vendor_cost,
            nameservers=nameservers,
        )

        admin_reseller_detail.additional_properties = d
        return admin_reseller_detail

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
