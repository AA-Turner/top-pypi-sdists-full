from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.create_marketplace_project_body_category import CreateMarketplaceProjectBodyCategory
from ..types import UNSET, Unset

T = TypeVar("T", bound="CreateMarketplaceProjectBody")


@_attrs_define
class CreateMarketplaceProjectBody:
    """
    Attributes:
        title (str):
        brief (str):
        category (CreateMarketplaceProjectBodyCategory):
        skills (list[str] | Unset):
        budget_min_minor (int | None | Unset):
        budget_max_minor (int | None | Unset):
        currency (str | Unset):
        deadline (datetime.date | None | Unset):
    """

    title: str
    brief: str
    category: CreateMarketplaceProjectBodyCategory
    skills: list[str] | Unset = UNSET
    budget_min_minor: int | None | Unset = UNSET
    budget_max_minor: int | None | Unset = UNSET
    currency: str | Unset = UNSET
    deadline: datetime.date | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        title = self.title

        brief = self.brief

        category = self.category.value

        skills: list[str] | Unset = UNSET
        if not isinstance(self.skills, Unset):
            skills = self.skills

        budget_min_minor: int | None | Unset
        if isinstance(self.budget_min_minor, Unset):
            budget_min_minor = UNSET
        else:
            budget_min_minor = self.budget_min_minor

        budget_max_minor: int | None | Unset
        if isinstance(self.budget_max_minor, Unset):
            budget_max_minor = UNSET
        else:
            budget_max_minor = self.budget_max_minor

        currency = self.currency

        deadline: None | str | Unset
        if isinstance(self.deadline, Unset):
            deadline = UNSET
        elif isinstance(self.deadline, datetime.date):
            deadline = self.deadline.isoformat()
        else:
            deadline = self.deadline

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "title": title,
                "brief": brief,
                "category": category,
            }
        )
        if skills is not UNSET:
            field_dict["skills"] = skills
        if budget_min_minor is not UNSET:
            field_dict["budget_min_minor"] = budget_min_minor
        if budget_max_minor is not UNSET:
            field_dict["budget_max_minor"] = budget_max_minor
        if currency is not UNSET:
            field_dict["currency"] = currency
        if deadline is not UNSET:
            field_dict["deadline"] = deadline

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        title = d.pop("title")

        brief = d.pop("brief")

        category = CreateMarketplaceProjectBodyCategory(d.pop("category"))

        skills = cast(list[str], d.pop("skills", UNSET))

        def _parse_budget_min_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        budget_min_minor = _parse_budget_min_minor(d.pop("budget_min_minor", UNSET))

        def _parse_budget_max_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        budget_max_minor = _parse_budget_max_minor(d.pop("budget_max_minor", UNSET))

        currency = d.pop("currency", UNSET)

        def _parse_deadline(data: object) -> datetime.date | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                deadline_type_0 = datetime.date.fromisoformat(data)

                return deadline_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None | Unset, data)

        deadline = _parse_deadline(d.pop("deadline", UNSET))

        create_marketplace_project_body = cls(
            title=title,
            brief=brief,
            category=category,
            skills=skills,
            budget_min_minor=budget_min_minor,
            budget_max_minor=budget_max_minor,
            currency=currency,
            deadline=deadline,
        )

        create_marketplace_project_body.additional_properties = d
        return create_marketplace_project_body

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
