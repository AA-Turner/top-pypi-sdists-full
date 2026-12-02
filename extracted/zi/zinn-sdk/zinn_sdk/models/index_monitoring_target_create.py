from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.index_monitoring_target_create_kind import IndexMonitoringTargetCreateKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="IndexMonitoringTargetCreate")


@_attrs_define
class IndexMonitoringTargetCreate:
    """
    Attributes:
        fqdn (str): The hostname to monitor, e.g. `example.com`.
        kind (IndexMonitoringTargetCreateKind | Unset):  Default: IndexMonitoringTargetCreateKind.SECTION.
        path (str | Unset): Required for `section`, and rejected for `external_site`. ⛔ An empty path on a section would
            be the whole site, which every plan already checks free — so it is refused rather than silently charged for.
        label (str | Unset):
    """

    fqdn: str
    kind: IndexMonitoringTargetCreateKind | Unset = IndexMonitoringTargetCreateKind.SECTION
    path: str | Unset = UNSET
    label: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        fqdn = self.fqdn

        kind: str | Unset = UNSET
        if not isinstance(self.kind, Unset):
            kind = self.kind.value

        path = self.path

        label = self.label

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "fqdn": fqdn,
            }
        )
        if kind is not UNSET:
            field_dict["kind"] = kind
        if path is not UNSET:
            field_dict["path"] = path
        if label is not UNSET:
            field_dict["label"] = label

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        fqdn = d.pop("fqdn")

        _kind = d.pop("kind", UNSET)
        kind: IndexMonitoringTargetCreateKind | Unset
        if isinstance(_kind, Unset):
            kind = UNSET
        else:
            kind = IndexMonitoringTargetCreateKind(_kind)

        path = d.pop("path", UNSET)

        label = d.pop("label", UNSET)

        index_monitoring_target_create = cls(
            fqdn=fqdn,
            kind=kind,
            path=path,
            label=label,
        )

        return index_monitoring_target_create
