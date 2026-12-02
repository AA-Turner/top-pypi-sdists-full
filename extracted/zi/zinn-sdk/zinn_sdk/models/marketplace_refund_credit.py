from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.marketplace_refund_credit_dry_run_item import MarketplaceRefundCreditDryRunItem


T = TypeVar("T", bound="MarketplaceRefundCredit")


@_attrs_define
class MarketplaceRefundCredit:
    """s1014 L22 (docs/82 §6) — the marketplace refund switch and its dry run.

    Attributes:
        enabled (bool):
        changed_by (str):
        changed_at (datetime.datetime | None):
        dry_run (list[MarketplaceRefundCreditDryRunItem]):
    """

    enabled: bool
    changed_by: str
    changed_at: datetime.datetime | None
    dry_run: list[MarketplaceRefundCreditDryRunItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        changed_by = self.changed_by

        changed_at: None | str
        if isinstance(self.changed_at, datetime.datetime):
            changed_at = self.changed_at.isoformat()
        else:
            changed_at = self.changed_at

        dry_run = []
        for dry_run_item_data in self.dry_run:
            dry_run_item = dry_run_item_data.to_dict()
            dry_run.append(dry_run_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "enabled": enabled,
                "changed_by": changed_by,
                "changed_at": changed_at,
                "dry_run": dry_run,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_refund_credit_dry_run_item import MarketplaceRefundCreditDryRunItem  # noqa: PLC0415

        d = dict(src_dict)
        enabled = d.pop("enabled")

        changed_by = d.pop("changed_by")

        def _parse_changed_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                changed_at_type_0 = datetime.datetime.fromisoformat(data)

                return changed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        changed_at = _parse_changed_at(d.pop("changed_at"))

        dry_run = []
        _dry_run = d.pop("dry_run")
        for dry_run_item_data in _dry_run:
            dry_run_item = MarketplaceRefundCreditDryRunItem.from_dict(dry_run_item_data)

            dry_run.append(dry_run_item)

        marketplace_refund_credit = cls(
            enabled=enabled,
            changed_by=changed_by,
            changed_at=changed_at,
            dry_run=dry_run,
        )

        marketplace_refund_credit.additional_properties = d
        return marketplace_refund_credit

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
