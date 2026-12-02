from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.argo_app import ArgoApp


T = TypeVar("T", bound="ArgoState")


@_attrs_define
class ArgoState:
    """Argo CD's state right now, read from Prometheus (`argocd_app_info`). The engine cannot reach the Argo CD API - it is
    behind Cloudflare Access - and deliberately holds no Kubernetes credential, so this is the one path that needs
    nothing granted.

    `available: false` means the state is UNKNOWN. It never means healthy. An empty app list is treated as unavailable
    for the same reason: Argo CD always has at least the root Application, so zero series means its metrics are not
    being scraped.

        Attributes:
            available (bool):
            attention_count (int):
            apps (list[ArgoApp]):
            unavailable_reason (str | Unset): Operator-facing copy explaining why the state could not be read.
    """

    available: bool
    attention_count: int
    apps: list[ArgoApp]
    unavailable_reason: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        available = self.available

        attention_count = self.attention_count

        apps = []
        for apps_item_data in self.apps:
            apps_item = apps_item_data.to_dict()
            apps.append(apps_item)

        unavailable_reason = self.unavailable_reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "available": available,
                "attention_count": attention_count,
                "apps": apps,
            }
        )
        if unavailable_reason is not UNSET:
            field_dict["unavailable_reason"] = unavailable_reason

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.argo_app import ArgoApp  # noqa: PLC0415

        d = dict(src_dict)
        available = d.pop("available")

        attention_count = d.pop("attention_count")

        apps = []
        _apps = d.pop("apps")
        for apps_item_data in _apps:
            apps_item = ArgoApp.from_dict(apps_item_data)

            apps.append(apps_item)

        unavailable_reason = d.pop("unavailable_reason", UNSET)

        argo_state = cls(
            available=available,
            attention_count=attention_count,
            apps=apps,
            unavailable_reason=unavailable_reason,
        )

        argo_state.additional_properties = d
        return argo_state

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
