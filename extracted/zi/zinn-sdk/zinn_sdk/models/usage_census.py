from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.usage_census_errors import UsageCensusErrors
    from ..models.usage_census_per_model import UsageCensusPerModel
    from ..models.usage_census_totals import UsageCensusTotals


T = TypeVar("T", bound="UsageCensus")


@_attrs_define
class UsageCensus:
    """Fleet-wide row counts, taken on the connection that bypasses row-level security. Cross-tenant by design and by
    necessity: the question is "has ANYONE ever used this?".

        Attributes:
            taken_at (datetime.datetime): When the counts were read. A census is a reading and a reading has a timestamp;
                the consumer refuses one older than its own bound.
            alias (str): The database alias the counts were read on.
            control (str): The positive control, in words - that this connection's role bypasses RLS, so the counts really
                are fleet-wide. Its absence is a refusal downstream, not a missing nicety.
            totals (UsageCensusTotals): `{capability_id: total rows across its tables}`. A capability whose every table
                errored is ABSENT rather than zero, so it scores unknown rather than unused.
            per_model (UsageCensusPerModel): The same counts split per table, so a reader can see which one is empty.
            errors (UsageCensusErrors): Per capability, per table, why a count could not be taken - a renamed model, a
                missing table mid-migration. Reported as text so it cannot be mistaken for a zero.
    """

    taken_at: datetime.datetime
    alias: str
    control: str
    totals: UsageCensusTotals
    per_model: UsageCensusPerModel
    errors: UsageCensusErrors
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        taken_at = self.taken_at.isoformat()

        alias = self.alias

        control = self.control

        totals = self.totals.to_dict()

        per_model = self.per_model.to_dict()

        errors = self.errors.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "taken_at": taken_at,
                "alias": alias,
                "control": control,
                "totals": totals,
                "per_model": per_model,
                "errors": errors,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.usage_census_errors import UsageCensusErrors  # noqa: PLC0415
        from ..models.usage_census_per_model import UsageCensusPerModel  # noqa: PLC0415
        from ..models.usage_census_totals import UsageCensusTotals  # noqa: PLC0415

        d = dict(src_dict)
        taken_at = datetime.datetime.fromisoformat(d.pop("taken_at"))

        alias = d.pop("alias")

        control = d.pop("control")

        totals = UsageCensusTotals.from_dict(d.pop("totals"))

        per_model = UsageCensusPerModel.from_dict(d.pop("per_model"))

        errors = UsageCensusErrors.from_dict(d.pop("errors"))

        usage_census = cls(
            taken_at=taken_at,
            alias=alias,
            control=control,
            totals=totals,
            per_model=per_model,
            errors=errors,
        )

        usage_census.additional_properties = d
        return usage_census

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
