from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.provisioning_task import ProvisioningTask


T = TypeVar("T", bound="AdminSiteProvisioning")


@_attrs_define
class AdminSiteProvisioning:
    """One site's provisioning run, or null when Temporal has none for it.

    Attributes:
        task (None | ProvisioningTask):
    """

    task: None | ProvisioningTask
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.provisioning_task import ProvisioningTask  # noqa: PLC0415

        task: dict[str, Any] | None
        if isinstance(self.task, ProvisioningTask):
            task = self.task.to_dict()
        else:
            task = self.task

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "task": task,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.provisioning_task import ProvisioningTask  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_task(data: object) -> None | ProvisioningTask:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                task_type_0 = ProvisioningTask.from_dict(data)

                return task_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | ProvisioningTask, data)

        task = _parse_task(d.pop("task"))

        admin_site_provisioning = cls(
            task=task,
        )

        admin_site_provisioning.additional_properties = d
        return admin_site_provisioning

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
