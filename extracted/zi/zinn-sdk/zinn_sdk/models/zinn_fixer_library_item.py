from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.zinn_fixer_library_item_max_stage import ZinnFixerLibraryItemMaxStage
from ..models.zinn_fixer_library_item_risk import ZinnFixerLibraryItemRisk
from ..models.zinn_fixer_library_item_stage import ZinnFixerLibraryItemStage

T = TypeVar("T", bound="ZinnFixerLibraryItem")


@_attrs_define
class ZinnFixerLibraryItem:
    """
    Attributes:
        key (str):
        title (str):
        stage (ZinnFixerLibraryItemStage):
        default_stage (str): The stage when nobody has set one: `fleet` for a safe kind (owner ruling ruling 130),
            `propose` for a risky one.
        risk (ZinnFixerLibraryItemRisk): ruling 130: a safe kind (retries, stuck jobs, known noise, known configuration
            faults) may run fleet-wide; a risky kind (a shared box, money, data, security) only ever proposes. A `PUT`
            raising a risky kind above `propose` is a `422`.
        max_stage (ZinnFixerLibraryItemMaxStage):
        undo (str): How what this kind does is reversed.
    """

    key: str
    title: str
    stage: ZinnFixerLibraryItemStage
    default_stage: str
    risk: ZinnFixerLibraryItemRisk
    max_stage: ZinnFixerLibraryItemMaxStage
    undo: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        title = self.title

        stage = self.stage.value

        default_stage = self.default_stage

        risk = self.risk.value

        max_stage = self.max_stage.value

        undo = self.undo

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "title": title,
                "stage": stage,
                "default_stage": default_stage,
                "risk": risk,
                "max_stage": max_stage,
                "undo": undo,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = d.pop("key")

        title = d.pop("title")

        stage = ZinnFixerLibraryItemStage(d.pop("stage"))

        default_stage = d.pop("default_stage")

        risk = ZinnFixerLibraryItemRisk(d.pop("risk"))

        max_stage = ZinnFixerLibraryItemMaxStage(d.pop("max_stage"))

        undo = d.pop("undo")

        zinn_fixer_library_item = cls(
            key=key,
            title=title,
            stage=stage,
            default_stage=default_stage,
            risk=risk,
            max_stage=max_stage,
            undo=undo,
        )

        zinn_fixer_library_item.additional_properties = d
        return zinn_fixer_library_item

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
