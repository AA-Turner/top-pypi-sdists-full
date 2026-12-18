from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.social_ai_model_job import SocialAiModelJob


T = TypeVar("T", bound="SocialAiModelPicker")


@_attrs_define
class SocialAiModelPicker:
    """
    Attributes:
        org_id (UUID):
        markup (str): Decimal string, the approved 3x.
        credit_usd (str): One credit at the largest pack, decimal string.
        jobs (list[SocialAiModelJob]):
    """

    org_id: UUID
    markup: str
    credit_usd: str
    jobs: list[SocialAiModelJob]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        org_id = str(self.org_id)

        markup = self.markup

        credit_usd = self.credit_usd

        jobs = []
        for jobs_item_data in self.jobs:
            jobs_item = jobs_item_data.to_dict()
            jobs.append(jobs_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "org_id": org_id,
                "markup": markup,
                "credit_usd": credit_usd,
                "jobs": jobs,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.social_ai_model_job import SocialAiModelJob  # noqa: PLC0415

        d = dict(src_dict)
        org_id = UUID(d.pop("org_id"))

        markup = d.pop("markup")

        credit_usd = d.pop("credit_usd")

        jobs = []
        _jobs = d.pop("jobs")
        for jobs_item_data in _jobs:
            jobs_item = SocialAiModelJob.from_dict(jobs_item_data)

            jobs.append(jobs_item)

        social_ai_model_picker = cls(
            org_id=org_id,
            markup=markup,
            credit_usd=credit_usd,
            jobs=jobs,
        )

        social_ai_model_picker.additional_properties = d
        return social_ai_model_picker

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
