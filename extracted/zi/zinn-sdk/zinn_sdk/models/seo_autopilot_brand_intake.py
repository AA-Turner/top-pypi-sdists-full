from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.seo_autopilot_brand_intake_field import SeoAutopilotBrandIntakeField
    from ..models.seo_autopilot_brand_intake_input import SeoAutopilotBrandIntakeInput


T = TypeVar("T", bound="SeoAutopilotBrandIntake")


@_attrs_define
class SeoAutopilotBrandIntake:
    """
    Attributes:
        brand_id (UUID):
        values (SeoAutopilotBrandIntakeInput): DAY-1160. Any subset; an empty value clears the field.
        fields (list[SeoAutopilotBrandIntakeField]):
        missing (list[str]): Required keys (business form and intake) not answered yet, in form order.
        complete (bool):
        completed_at (datetime.datetime | None):
    """

    brand_id: UUID
    values: SeoAutopilotBrandIntakeInput
    fields: list[SeoAutopilotBrandIntakeField]
    missing: list[str]
    complete: bool
    completed_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        brand_id = str(self.brand_id)

        values = self.values.to_dict()

        fields = []
        for fields_item_data in self.fields:
            fields_item = fields_item_data.to_dict()
            fields.append(fields_item)

        missing = self.missing

        complete = self.complete

        completed_at: None | str
        if isinstance(self.completed_at, datetime.datetime):
            completed_at = self.completed_at.isoformat()
        else:
            completed_at = self.completed_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "brand_id": brand_id,
                "values": values,
                "fields": fields,
                "missing": missing,
                "complete": complete,
                "completed_at": completed_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_autopilot_brand_intake_field import SeoAutopilotBrandIntakeField  # noqa: PLC0415
        from ..models.seo_autopilot_brand_intake_input import SeoAutopilotBrandIntakeInput  # noqa: PLC0415

        d = dict(src_dict)
        brand_id = UUID(d.pop("brand_id"))

        values = SeoAutopilotBrandIntakeInput.from_dict(d.pop("values"))

        fields = []
        _fields = d.pop("fields")
        for fields_item_data in _fields:
            fields_item = SeoAutopilotBrandIntakeField.from_dict(fields_item_data)

            fields.append(fields_item)

        missing = cast(list[str], d.pop("missing"))

        complete = d.pop("complete")

        def _parse_completed_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                completed_at_type_0 = datetime.datetime.fromisoformat(data)

                return completed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        completed_at = _parse_completed_at(d.pop("completed_at"))

        seo_autopilot_brand_intake = cls(
            brand_id=brand_id,
            values=values,
            fields=fields,
            missing=missing,
            complete=complete,
            completed_at=completed_at,
        )

        seo_autopilot_brand_intake.additional_properties = d
        return seo_autopilot_brand_intake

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
