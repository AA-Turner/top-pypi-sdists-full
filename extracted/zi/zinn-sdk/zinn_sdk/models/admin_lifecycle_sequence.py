from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_lifecycle_sequence_key import AdminLifecycleSequenceKey

if TYPE_CHECKING:
    from ..models.admin_lifecycle_sequence_enrollments import AdminLifecycleSequenceEnrollments
    from ..models.admin_lifecycle_sequence_products_item import AdminLifecycleSequenceProductsItem
    from ..models.admin_lifecycle_step import AdminLifecycleStep


T = TypeVar("T", bound="AdminLifecycleSequence")


@_attrs_define
class AdminLifecycleSequence:
    """
    Attributes:
        key (AdminLifecycleSequenceKey):
        enabled (bool): The admin switch. Default OFF.
        kill_switch_on (bool): The deploy-level switch (ZINN_LIFECYCLE_EMAIL_ENABLED).
        audience (str):
        min_gap_hours (int):
        updated_by (str):
        steps (list[AdminLifecycleStep]):
        enrollments (AdminLifecycleSequenceEnrollments):
        products (list[AdminLifecycleSequenceProductsItem]): Per product the sequence can be about (a hosting trial, a
            free product, a cross-sell rule): accounts enrolled and still receiving, real e-mails sent, and sends credited
            with an outcome. Every catalogue product is present at zero. The codes are also the staff test send's choices.
    """

    key: AdminLifecycleSequenceKey
    enabled: bool
    kill_switch_on: bool
    audience: str
    min_gap_hours: int
    updated_by: str
    steps: list[AdminLifecycleStep]
    enrollments: AdminLifecycleSequenceEnrollments
    products: list[AdminLifecycleSequenceProductsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key.value

        enabled = self.enabled

        kill_switch_on = self.kill_switch_on

        audience = self.audience

        min_gap_hours = self.min_gap_hours

        updated_by = self.updated_by

        steps = []
        for steps_item_data in self.steps:
            steps_item = steps_item_data.to_dict()
            steps.append(steps_item)

        enrollments = self.enrollments.to_dict()

        products = []
        for products_item_data in self.products:
            products_item = products_item_data.to_dict()
            products.append(products_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "enabled": enabled,
                "kill_switch_on": kill_switch_on,
                "audience": audience,
                "min_gap_hours": min_gap_hours,
                "updated_by": updated_by,
                "steps": steps,
                "enrollments": enrollments,
                "products": products,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_lifecycle_sequence_enrollments import AdminLifecycleSequenceEnrollments  # noqa: PLC0415
        from ..models.admin_lifecycle_sequence_products_item import AdminLifecycleSequenceProductsItem  # noqa: PLC0415
        from ..models.admin_lifecycle_step import AdminLifecycleStep  # noqa: PLC0415

        d = dict(src_dict)
        key = AdminLifecycleSequenceKey(d.pop("key"))

        enabled = d.pop("enabled")

        kill_switch_on = d.pop("kill_switch_on")

        audience = d.pop("audience")

        min_gap_hours = d.pop("min_gap_hours")

        updated_by = d.pop("updated_by")

        steps = []
        _steps = d.pop("steps")
        for steps_item_data in _steps:
            steps_item = AdminLifecycleStep.from_dict(steps_item_data)

            steps.append(steps_item)

        enrollments = AdminLifecycleSequenceEnrollments.from_dict(d.pop("enrollments"))

        products = []
        _products = d.pop("products")
        for products_item_data in _products:
            products_item = AdminLifecycleSequenceProductsItem.from_dict(products_item_data)

            products.append(products_item)

        admin_lifecycle_sequence = cls(
            key=key,
            enabled=enabled,
            kill_switch_on=kill_switch_on,
            audience=audience,
            min_gap_hours=min_gap_hours,
            updated_by=updated_by,
            steps=steps,
            enrollments=enrollments,
            products=products,
        )

        admin_lifecycle_sequence.additional_properties = d
        return admin_lifecycle_sequence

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
