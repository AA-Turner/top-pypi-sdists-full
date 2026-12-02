from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.migration_source_cron_job_carry import MigrationSourceCronJobCarry

T = TypeVar("T", bound="MigrationSourceCronJob")


@_attrs_define
class MigrationSourceCronJob:
    """
    Attributes:
        schedule (str): The five-field cron expression.
        command (str): The line as the source panel lists it.
        carry (MigrationSourceCronJobCarry): `recreate`: made on the new site at the end of the move, switched off.
            `old_paths`: the line runs something in the old account's folders, so the customer recreates it by hand.
            `invalid`: the line could not be read.
    """

    schedule: str
    command: str
    carry: MigrationSourceCronJobCarry
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        schedule = self.schedule

        command = self.command

        carry = self.carry.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "schedule": schedule,
                "command": command,
                "carry": carry,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        schedule = d.pop("schedule")

        command = d.pop("command")

        carry = MigrationSourceCronJobCarry(d.pop("carry"))

        migration_source_cron_job = cls(
            schedule=schedule,
            command=command,
            carry=carry,
        )

        migration_source_cron_job.additional_properties = d
        return migration_source_cron_job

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
