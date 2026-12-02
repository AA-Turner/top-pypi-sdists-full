from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_project_state import MarketplaceProjectState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.marketplace_project_quote import MarketplaceProjectQuote


T = TypeVar("T", bound="GetMarketplaceProjectResponse200")


@_attrs_define
class GetMarketplaceProjectResponse200:
    """
    Attributes:
        id (UUID):
        title (str):
        brief (str):
        category (str):
        skills (list[str]):
        currency (str):
        state (MarketplaceProjectState):
        created_at (datetime.datetime):
        is_mine (bool):
        quotes (list[MarketplaceProjectQuote]):
        budget_min_minor (int | None | Unset):
        budget_max_minor (int | None | Unset):
        deadline (datetime.date | None | Unset):
        quote_count (int | Unset): On `scope=mine` only.
        quoted (bool | Unset): On `scope=board` only — you have quoted.
    """

    id: UUID
    title: str
    brief: str
    category: str
    skills: list[str]
    currency: str
    state: MarketplaceProjectState
    created_at: datetime.datetime
    is_mine: bool
    quotes: list[MarketplaceProjectQuote]
    budget_min_minor: int | None | Unset = UNSET
    budget_max_minor: int | None | Unset = UNSET
    deadline: datetime.date | None | Unset = UNSET
    quote_count: int | Unset = UNSET
    quoted: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        title = self.title

        brief = self.brief

        category = self.category

        skills = self.skills

        currency = self.currency

        state = self.state.value

        created_at = self.created_at.isoformat()

        is_mine = self.is_mine

        quotes = []
        for quotes_item_data in self.quotes:
            quotes_item = quotes_item_data.to_dict()
            quotes.append(quotes_item)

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

        deadline: None | str | Unset
        if isinstance(self.deadline, Unset):
            deadline = UNSET
        elif isinstance(self.deadline, datetime.date):
            deadline = self.deadline.isoformat()
        else:
            deadline = self.deadline

        quote_count = self.quote_count

        quoted = self.quoted

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "title": title,
                "brief": brief,
                "category": category,
                "skills": skills,
                "currency": currency,
                "state": state,
                "created_at": created_at,
                "is_mine": is_mine,
                "quotes": quotes,
            }
        )
        if budget_min_minor is not UNSET:
            field_dict["budget_min_minor"] = budget_min_minor
        if budget_max_minor is not UNSET:
            field_dict["budget_max_minor"] = budget_max_minor
        if deadline is not UNSET:
            field_dict["deadline"] = deadline
        if quote_count is not UNSET:
            field_dict["quote_count"] = quote_count
        if quoted is not UNSET:
            field_dict["quoted"] = quoted

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_project_quote import MarketplaceProjectQuote  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        title = d.pop("title")

        brief = d.pop("brief")

        category = d.pop("category")

        skills = cast(list[str], d.pop("skills"))

        currency = d.pop("currency")

        state = MarketplaceProjectState(d.pop("state"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        is_mine = d.pop("is_mine")

        quotes = []
        _quotes = d.pop("quotes")
        for quotes_item_data in _quotes:
            quotes_item = MarketplaceProjectQuote.from_dict(quotes_item_data)

            quotes.append(quotes_item)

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

        quote_count = d.pop("quote_count", UNSET)

        quoted = d.pop("quoted", UNSET)

        get_marketplace_project_response_200 = cls(
            id=id,
            title=title,
            brief=brief,
            category=category,
            skills=skills,
            currency=currency,
            state=state,
            created_at=created_at,
            is_mine=is_mine,
            quotes=quotes,
            budget_min_minor=budget_min_minor,
            budget_max_minor=budget_max_minor,
            deadline=deadline,
            quote_count=quote_count,
            quoted=quoted,
        )

        get_marketplace_project_response_200.additional_properties = d
        return get_marketplace_project_response_200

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
