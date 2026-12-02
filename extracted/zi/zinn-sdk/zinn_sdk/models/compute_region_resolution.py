from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.compute_region_resolution_status import ComputeRegionResolutionStatus

if TYPE_CHECKING:
    from ..models.compute_region_option import ComputeRegionOption
    from ..models.compute_region_place import ComputeRegionPlace


T = TypeVar("T", bound="ComputeRegionResolution")


@_attrs_define
class ComputeRegionResolution:
    """
    Attributes:
        status (ComputeRegionResolutionStatus):
        requested (str): The text as it was sent.
        understood (ComputeRegionPlace | None): The place the text was understood as, when it was.
        match (ComputeRegionOption | None): The region to build in — set only when `status` is `exact`.
        alternatives (list[ComputeRegionOption]):
        requires_confirmation (bool): `true` for everything but `exact`: the customer must choose.
    """

    status: ComputeRegionResolutionStatus
    requested: str
    understood: ComputeRegionPlace | None
    match: ComputeRegionOption | None
    alternatives: list[ComputeRegionOption]
    requires_confirmation: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.compute_region_option import ComputeRegionOption  # noqa: PLC0415
        from ..models.compute_region_place import ComputeRegionPlace  # noqa: PLC0415

        status = self.status.value

        requested = self.requested

        understood: dict[str, Any] | None
        if isinstance(self.understood, ComputeRegionPlace):
            understood = self.understood.to_dict()
        else:
            understood = self.understood

        match: dict[str, Any] | None
        if isinstance(self.match, ComputeRegionOption):
            match = self.match.to_dict()
        else:
            match = self.match

        alternatives = []
        for alternatives_item_data in self.alternatives:
            alternatives_item = alternatives_item_data.to_dict()
            alternatives.append(alternatives_item)

        requires_confirmation = self.requires_confirmation

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "status": status,
                "requested": requested,
                "understood": understood,
                "match": match,
                "alternatives": alternatives,
                "requires_confirmation": requires_confirmation,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.compute_region_option import ComputeRegionOption  # noqa: PLC0415
        from ..models.compute_region_place import ComputeRegionPlace  # noqa: PLC0415

        d = dict(src_dict)
        status = ComputeRegionResolutionStatus(d.pop("status"))

        requested = d.pop("requested")

        def _parse_understood(data: object) -> ComputeRegionPlace | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                understood_type_0 = ComputeRegionPlace.from_dict(data)

                return understood_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ComputeRegionPlace | None, data)

        understood = _parse_understood(d.pop("understood"))

        def _parse_match(data: object) -> ComputeRegionOption | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                match_type_0 = ComputeRegionOption.from_dict(data)

                return match_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ComputeRegionOption | None, data)

        match = _parse_match(d.pop("match"))

        alternatives = []
        _alternatives = d.pop("alternatives")
        for alternatives_item_data in _alternatives:
            alternatives_item = ComputeRegionOption.from_dict(alternatives_item_data)

            alternatives.append(alternatives_item)

        requires_confirmation = d.pop("requires_confirmation")

        compute_region_resolution = cls(
            status=status,
            requested=requested,
            understood=understood,
            match=match,
            alternatives=alternatives,
            requires_confirmation=requires_confirmation,
        )

        compute_region_resolution.additional_properties = d
        return compute_region_resolution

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
