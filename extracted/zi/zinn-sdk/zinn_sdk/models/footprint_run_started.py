from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.footprint_run_summary import FootprintRunSummary


T = TypeVar("T", bound="FootprintRunStarted")


@_attrs_define
class FootprintRunStarted:
    """
    Attributes:
        run (FootprintRunSummary):
        already_running (bool):
    """

    run: FootprintRunSummary
    already_running: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        run = self.run.to_dict()

        already_running = self.already_running

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "run": run,
                "already_running": already_running,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.footprint_run_summary import FootprintRunSummary  # noqa: PLC0415

        d = dict(src_dict)
        run = FootprintRunSummary.from_dict(d.pop("run"))

        already_running = d.pop("already_running")

        footprint_run_started = cls(
            run=run,
            already_running=already_running,
        )

        footprint_run_started.additional_properties = d
        return footprint_run_started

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
