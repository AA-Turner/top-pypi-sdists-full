from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_quota_default_resource import AdminQuotaDefaultResource
from ..models.admin_quota_default_state import AdminQuotaDefaultState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.admin_quota_default_plan_span_type_0 import AdminQuotaDefaultPlanSpanType0


T = TypeVar("T", bound="AdminQuotaDefault")


@_attrs_define
class AdminQuotaDefault:
    """
    Attributes:
        product_line (str): The product line this default applies to. Empty string is the platform-wide fallback.
        resource (AdminQuotaDefaultResource):
        amount (float | None): What a NEW site on this line gets, in the resource's sold unit. ⛔ Editing this moves
            **new sites only** — the value is copied onto each site at provisioning. Use `applyQuotaDefaultToExisting` to
            move sites that already exist. ⛔⛔ `null` on READ means NO DEFAULT IS SET for this line+resource — it is a gap,
            and it is never the same as `0`. Zero is a real quantity, and on this estate a `setquota` block limit of `0`
            means *no limit* rather than *no space*, so rendering a gap as a zero would state the opposite of the truth.
            Required on WRITE.
        unit (str | Unset):
        reason (str | Unset): Why this default is what it is. Recorded on the audit row.
        product_line_name (str | Unset): The line's display name, so a console never has to keep its own copy.
        updated_by (str | Unset): Who last set this. `seed` means it is the platform default applied at install and no
            administrator has changed it.
        state (AdminQuotaDefaultState | Unset): ⛔⛔ Three states, never two. `set` is a real ceiling; `unlimited` is a
            deliberate, sold "no cap"; `unset` is a GAP — nobody has decided, so a site provisioned on this line gets no
            ceiling at all, can never be warned at 80% and is enforced by nothing. A console must render `unset` as a named
            gap and never as a blank or a zero.
        enforced (bool | Unset): Whether any driver can hold a site to this resource. `false` for bandwidth and
            database, which are measured, warned on and freeze a site, but are never written to the server.
        sites_on_line (int | Unset): Live (non-deleted) sites on this line, so an operator can tell a gap that matters
            from a gap on a line nobody sells yet.
        plan_span (AdminQuotaDefaultPlanSpanType0 | None | Unset): What this line's ACTIVE plans actually SELL for this
            resource, in sold units. ⛔ A default outside this span is the money defect this field exists to expose:
            production carried a `mainstream` default of 20 GB while its plans sold 10, 30 and 60 GB, so customers on the
            two larger plans were provisioned less than they bought. `null` when no active plan states this resource — the
            `footprint_free` case, which is correct rather than a gap, because PBN plans sell site *slots*, not site *size*.
    """

    product_line: str
    resource: AdminQuotaDefaultResource
    amount: float | None
    unit: str | Unset = UNSET
    reason: str | Unset = UNSET
    product_line_name: str | Unset = UNSET
    updated_by: str | Unset = UNSET
    state: AdminQuotaDefaultState | Unset = UNSET
    enforced: bool | Unset = UNSET
    sites_on_line: int | Unset = UNSET
    plan_span: AdminQuotaDefaultPlanSpanType0 | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.admin_quota_default_plan_span_type_0 import AdminQuotaDefaultPlanSpanType0  # noqa: PLC0415

        product_line = self.product_line

        resource = self.resource.value

        amount: float | None
        amount = self.amount

        unit = self.unit

        reason = self.reason

        product_line_name = self.product_line_name

        updated_by = self.updated_by

        state: str | Unset = UNSET
        if not isinstance(self.state, Unset):
            state = self.state.value

        enforced = self.enforced

        sites_on_line = self.sites_on_line

        plan_span: dict[str, Any] | None | Unset
        if isinstance(self.plan_span, Unset):
            plan_span = UNSET
        elif isinstance(self.plan_span, AdminQuotaDefaultPlanSpanType0):
            plan_span = self.plan_span.to_dict()
        else:
            plan_span = self.plan_span

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "product_line": product_line,
                "resource": resource,
                "amount": amount,
            }
        )
        if unit is not UNSET:
            field_dict["unit"] = unit
        if reason is not UNSET:
            field_dict["reason"] = reason
        if product_line_name is not UNSET:
            field_dict["product_line_name"] = product_line_name
        if updated_by is not UNSET:
            field_dict["updated_by"] = updated_by
        if state is not UNSET:
            field_dict["state"] = state
        if enforced is not UNSET:
            field_dict["enforced"] = enforced
        if sites_on_line is not UNSET:
            field_dict["sites_on_line"] = sites_on_line
        if plan_span is not UNSET:
            field_dict["plan_span"] = plan_span

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_quota_default_plan_span_type_0 import AdminQuotaDefaultPlanSpanType0  # noqa: PLC0415

        d = dict(src_dict)
        product_line = d.pop("product_line")

        resource = AdminQuotaDefaultResource(d.pop("resource"))

        def _parse_amount(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        amount = _parse_amount(d.pop("amount"))

        unit = d.pop("unit", UNSET)

        reason = d.pop("reason", UNSET)

        product_line_name = d.pop("product_line_name", UNSET)

        updated_by = d.pop("updated_by", UNSET)

        _state = d.pop("state", UNSET)
        state: AdminQuotaDefaultState | Unset
        if isinstance(_state, Unset):
            state = UNSET
        else:
            state = AdminQuotaDefaultState(_state)

        enforced = d.pop("enforced", UNSET)

        sites_on_line = d.pop("sites_on_line", UNSET)

        def _parse_plan_span(data: object) -> AdminQuotaDefaultPlanSpanType0 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                plan_span_type_0 = AdminQuotaDefaultPlanSpanType0.from_dict(data)

                return plan_span_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdminQuotaDefaultPlanSpanType0 | None | Unset, data)

        plan_span = _parse_plan_span(d.pop("plan_span", UNSET))

        admin_quota_default = cls(
            product_line=product_line,
            resource=resource,
            amount=amount,
            unit=unit,
            reason=reason,
            product_line_name=product_line_name,
            updated_by=updated_by,
            state=state,
            enforced=enforced,
            sites_on_line=sites_on_line,
            plan_span=plan_span,
        )

        admin_quota_default.additional_properties = d
        return admin_quota_default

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
