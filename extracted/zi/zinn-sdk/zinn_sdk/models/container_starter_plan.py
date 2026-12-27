from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.container_starter_plan_filled_by import ContainerStarterPlanFilledBy

if TYPE_CHECKING:
    from ..models.container_starter_content import ContainerStarterContent
    from ..models.vendor_failure import VendorFailure


T = TypeVar("T", bound="ContainerStarterPlan")


@_attrs_define
class ContainerStarterPlan:
    """
    Attributes:
        content (ContainerStarterContent):
        filled_by (ContainerStarterPlanFilledBy):
        failure (None | VendorFailure):
    """

    content: ContainerStarterContent
    filled_by: ContainerStarterPlanFilledBy
    failure: None | VendorFailure
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.vendor_failure import VendorFailure  # noqa: PLC0415

        content = self.content.to_dict()

        filled_by = self.filled_by.value

        failure: dict[str, Any] | None
        if isinstance(self.failure, VendorFailure):
            failure = self.failure.to_dict()
        else:
            failure = self.failure

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "content": content,
                "filled_by": filled_by,
                "failure": failure,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.container_starter_content import ContainerStarterContent  # noqa: PLC0415
        from ..models.vendor_failure import VendorFailure  # noqa: PLC0415

        d = dict(src_dict)
        content = ContainerStarterContent.from_dict(d.pop("content"))

        filled_by = ContainerStarterPlanFilledBy(d.pop("filled_by"))

        def _parse_failure(data: object) -> None | VendorFailure:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                failure_type_0 = VendorFailure.from_dict(data)

                return failure_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | VendorFailure, data)

        failure = _parse_failure(d.pop("failure"))

        container_starter_plan = cls(
            content=content,
            filled_by=filled_by,
            failure=failure,
        )

        container_starter_plan.additional_properties = d
        return container_starter_plan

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
