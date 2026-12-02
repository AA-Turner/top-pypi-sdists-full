from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.code_care_allowance import CodeCareAllowance


T = TypeVar("T", bound="AdminCodeCareListDataItem")


@_attrs_define
class AdminCodeCareListDataItem:
    """
    Attributes:
        org_id (UUID | Unset):
        tier (str | Unset):
        since (datetime.date | Unset):
        min_term_ends_on (datetime.date | Unset):
        allowance (CodeCareAllowance | None | Unset):
        unpaid_dev_invoices (int | Unset):
    """

    org_id: UUID | Unset = UNSET
    tier: str | Unset = UNSET
    since: datetime.date | Unset = UNSET
    min_term_ends_on: datetime.date | Unset = UNSET
    allowance: CodeCareAllowance | None | Unset = UNSET
    unpaid_dev_invoices: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.code_care_allowance import CodeCareAllowance  # noqa: PLC0415

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        tier = self.tier

        since: str | Unset = UNSET
        if not isinstance(self.since, Unset):
            since = self.since.isoformat()

        min_term_ends_on: str | Unset = UNSET
        if not isinstance(self.min_term_ends_on, Unset):
            min_term_ends_on = self.min_term_ends_on.isoformat()

        allowance: dict[str, Any] | None | Unset
        if isinstance(self.allowance, Unset):
            allowance = UNSET
        elif isinstance(self.allowance, CodeCareAllowance):
            allowance = self.allowance.to_dict()
        else:
            allowance = self.allowance

        unpaid_dev_invoices = self.unpaid_dev_invoices

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if tier is not UNSET:
            field_dict["tier"] = tier
        if since is not UNSET:
            field_dict["since"] = since
        if min_term_ends_on is not UNSET:
            field_dict["min_term_ends_on"] = min_term_ends_on
        if allowance is not UNSET:
            field_dict["allowance"] = allowance
        if unpaid_dev_invoices is not UNSET:
            field_dict["unpaid_dev_invoices"] = unpaid_dev_invoices

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.code_care_allowance import CodeCareAllowance  # noqa: PLC0415

        d = dict(src_dict)
        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        tier = d.pop("tier", UNSET)

        _since = d.pop("since", UNSET)
        since: datetime.date | Unset
        if isinstance(_since, Unset):
            since = UNSET
        else:
            since = datetime.date.fromisoformat(_since)

        _min_term_ends_on = d.pop("min_term_ends_on", UNSET)
        min_term_ends_on: datetime.date | Unset
        if isinstance(_min_term_ends_on, Unset):
            min_term_ends_on = UNSET
        else:
            min_term_ends_on = datetime.date.fromisoformat(_min_term_ends_on)

        def _parse_allowance(data: object) -> CodeCareAllowance | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                allowance_type_1 = CodeCareAllowance.from_dict(data)

                return allowance_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(CodeCareAllowance | None | Unset, data)

        allowance = _parse_allowance(d.pop("allowance", UNSET))

        unpaid_dev_invoices = d.pop("unpaid_dev_invoices", UNSET)

        admin_code_care_list_data_item = cls(
            org_id=org_id,
            tier=tier,
            since=since,
            min_term_ends_on=min_term_ends_on,
            allowance=allowance,
            unpaid_dev_invoices=unpaid_dev_invoices,
        )

        admin_code_care_list_data_item.additional_properties = d
        return admin_code_care_list_data_item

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
