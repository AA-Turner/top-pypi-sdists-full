from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.test_container_alerts_response_200_results_item_kind import TestContainerAlertsResponse200ResultsItemKind

T = TypeVar("T", bound="TestContainerAlertsResponse200ResultsItem")


@_attrs_define
class TestContainerAlertsResponse200ResultsItem:
    """
    Attributes:
        connection_id (UUID):
        kind (TestContainerAlertsResponse200ResultsItemKind):
        label (str):
        ok (bool):
        error (str):
    """

    connection_id: UUID
    kind: TestContainerAlertsResponse200ResultsItemKind
    label: str
    ok: bool
    error: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        connection_id = str(self.connection_id)

        kind = self.kind.value

        label = self.label

        ok = self.ok

        error = self.error

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "connection_id": connection_id,
                "kind": kind,
                "label": label,
                "ok": ok,
                "error": error,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        connection_id = UUID(d.pop("connection_id"))

        kind = TestContainerAlertsResponse200ResultsItemKind(d.pop("kind"))

        label = d.pop("label")

        ok = d.pop("ok")

        error = d.pop("error")

        test_container_alerts_response_200_results_item = cls(
            connection_id=connection_id,
            kind=kind,
            label=label,
            ok=ok,
            error=error,
        )

        test_container_alerts_response_200_results_item.additional_properties = d
        return test_container_alerts_response_200_results_item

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
