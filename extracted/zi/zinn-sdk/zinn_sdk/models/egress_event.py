from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.egress_event_kind import EgressEventKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="EgressEvent")


@_attrs_define
class EgressEvent:
    """One outbound outcome (the admin 429/health feed).

    Attributes:
        id (UUID):
        service (str):
        kind (EgressEventKind):
        created_at (datetime.datetime):
        proxy (None | Unset | UUID):
        proxy_label (None | str | Unset):
        detail (str | Unset):
    """

    id: UUID
    service: str
    kind: EgressEventKind
    created_at: datetime.datetime
    proxy: None | Unset | UUID = UNSET
    proxy_label: None | str | Unset = UNSET
    detail: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        service = self.service

        kind = self.kind.value

        created_at = self.created_at.isoformat()

        proxy: None | str | Unset
        if isinstance(self.proxy, Unset):
            proxy = UNSET
        elif isinstance(self.proxy, UUID):
            proxy = str(self.proxy)
        else:
            proxy = self.proxy

        proxy_label: None | str | Unset
        if isinstance(self.proxy_label, Unset):
            proxy_label = UNSET
        else:
            proxy_label = self.proxy_label

        detail = self.detail

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "service": service,
                "kind": kind,
                "created_at": created_at,
            }
        )
        if proxy is not UNSET:
            field_dict["proxy"] = proxy
        if proxy_label is not UNSET:
            field_dict["proxy_label"] = proxy_label
        if detail is not UNSET:
            field_dict["detail"] = detail

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        service = d.pop("service")

        kind = EgressEventKind(d.pop("kind"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_proxy(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                proxy_type_0 = UUID(data)

                return proxy_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        proxy = _parse_proxy(d.pop("proxy", UNSET))

        def _parse_proxy_label(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        proxy_label = _parse_proxy_label(d.pop("proxy_label", UNSET))

        detail = d.pop("detail", UNSET)

        egress_event = cls(
            id=id,
            service=service,
            kind=kind,
            created_at=created_at,
            proxy=proxy,
            proxy_label=proxy_label,
            detail=detail,
        )

        egress_event.additional_properties = d
        return egress_event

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
