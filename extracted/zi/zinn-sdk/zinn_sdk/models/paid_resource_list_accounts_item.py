from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="PaidResourceListAccountsItem")


@_attrs_define
class PaidResourceListAccountsItem:
    """
    Attributes:
        source (str):
        account (str):
        ok (bool):
        detail (str):
        resources (int):
        attempted_at (datetime.datetime):
        succeeded_at (datetime.datetime | None):
    """

    source: str
    account: str
    ok: bool
    detail: str
    resources: int
    attempted_at: datetime.datetime
    succeeded_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        source = self.source

        account = self.account

        ok = self.ok

        detail = self.detail

        resources = self.resources

        attempted_at = self.attempted_at.isoformat()

        succeeded_at: None | str
        if isinstance(self.succeeded_at, datetime.datetime):
            succeeded_at = self.succeeded_at.isoformat()
        else:
            succeeded_at = self.succeeded_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "source": source,
                "account": account,
                "ok": ok,
                "detail": detail,
                "resources": resources,
                "attempted_at": attempted_at,
                "succeeded_at": succeeded_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        source = d.pop("source")

        account = d.pop("account")

        ok = d.pop("ok")

        detail = d.pop("detail")

        resources = d.pop("resources")

        attempted_at = datetime.datetime.fromisoformat(d.pop("attempted_at"))

        def _parse_succeeded_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                succeeded_at_type_0 = datetime.datetime.fromisoformat(data)

                return succeeded_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        succeeded_at = _parse_succeeded_at(d.pop("succeeded_at"))

        paid_resource_list_accounts_item = cls(
            source=source,
            account=account,
            ok=ok,
            detail=detail,
            resources=resources,
            attempted_at=attempted_at,
            succeeded_at=succeeded_at,
        )

        paid_resource_list_accounts_item.additional_properties = d
        return paid_resource_list_accounts_item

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
