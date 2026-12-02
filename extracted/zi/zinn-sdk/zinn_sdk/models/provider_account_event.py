from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.provider_account_event_kind import ProviderAccountEventKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="ProviderAccountEvent")


@_attrs_define
class ProviderAccountEvent:
    """One provider-account health transition (the admin feed).

    Attributes:
        id (UUID):
        category (str):
        kind (ProviderAccountEventKind):
        created_at (datetime.datetime):
        account (None | Unset | UUID):
        label (str | Unset):
        detail (str | Unset):
    """

    id: UUID
    category: str
    kind: ProviderAccountEventKind
    created_at: datetime.datetime
    account: None | Unset | UUID = UNSET
    label: str | Unset = UNSET
    detail: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        category = self.category

        kind = self.kind.value

        created_at = self.created_at.isoformat()

        account: None | str | Unset
        if isinstance(self.account, Unset):
            account = UNSET
        elif isinstance(self.account, UUID):
            account = str(self.account)
        else:
            account = self.account

        label = self.label

        detail = self.detail

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "category": category,
                "kind": kind,
                "created_at": created_at,
            }
        )
        if account is not UNSET:
            field_dict["account"] = account
        if label is not UNSET:
            field_dict["label"] = label
        if detail is not UNSET:
            field_dict["detail"] = detail

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        category = d.pop("category")

        kind = ProviderAccountEventKind(d.pop("kind"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_account(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                account_type_0 = UUID(data)

                return account_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        account = _parse_account(d.pop("account", UNSET))

        label = d.pop("label", UNSET)

        detail = d.pop("detail", UNSET)

        provider_account_event = cls(
            id=id,
            category=category,
            kind=kind,
            created_at=created_at,
            account=account,
            label=label,
            detail=detail,
        )

        provider_account_event.additional_properties = d
        return provider_account_event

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
