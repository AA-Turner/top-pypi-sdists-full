from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.local_business import LocalBusiness
    from ..models.local_keyword import LocalKeyword
    from ..models.local_place import LocalPlace
    from ..models.local_row import LocalRow


T = TypeVar("T", bound="LocalRankings")


@_attrs_define
class LocalRankings:
    """
    Attributes:
        target_id (UUID):
        domain (str):
        label (str):
        business (LocalBusiness | None):
        places (list[LocalPlace]):
        keywords (list[LocalKeyword]):
        rows (list[LocalRow]):
        last_checked_at (datetime.datetime | None):
    """

    target_id: UUID
    domain: str
    label: str
    business: LocalBusiness | None
    places: list[LocalPlace]
    keywords: list[LocalKeyword]
    rows: list[LocalRow]
    last_checked_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.local_business import LocalBusiness  # noqa: PLC0415

        target_id = str(self.target_id)

        domain = self.domain

        label = self.label

        business: dict[str, Any] | None
        if isinstance(self.business, LocalBusiness):
            business = self.business.to_dict()
        else:
            business = self.business

        places = []
        for places_item_data in self.places:
            places_item = places_item_data.to_dict()
            places.append(places_item)

        keywords = []
        for keywords_item_data in self.keywords:
            keywords_item = keywords_item_data.to_dict()
            keywords.append(keywords_item)

        rows = []
        for rows_item_data in self.rows:
            rows_item = rows_item_data.to_dict()
            rows.append(rows_item)

        last_checked_at: None | str
        if isinstance(self.last_checked_at, datetime.datetime):
            last_checked_at = self.last_checked_at.isoformat()
        else:
            last_checked_at = self.last_checked_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "target_id": target_id,
                "domain": domain,
                "label": label,
                "business": business,
                "places": places,
                "keywords": keywords,
                "rows": rows,
                "last_checked_at": last_checked_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.local_business import LocalBusiness  # noqa: PLC0415
        from ..models.local_keyword import LocalKeyword  # noqa: PLC0415
        from ..models.local_place import LocalPlace  # noqa: PLC0415
        from ..models.local_row import LocalRow  # noqa: PLC0415

        d = dict(src_dict)
        target_id = UUID(d.pop("target_id"))

        domain = d.pop("domain")

        label = d.pop("label")

        def _parse_business(data: object) -> LocalBusiness | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                business_type_0 = LocalBusiness.from_dict(data)

                return business_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(LocalBusiness | None, data)

        business = _parse_business(d.pop("business"))

        places = []
        _places = d.pop("places")
        for places_item_data in _places:
            places_item = LocalPlace.from_dict(places_item_data)

            places.append(places_item)

        keywords = []
        _keywords = d.pop("keywords")
        for keywords_item_data in _keywords:
            keywords_item = LocalKeyword.from_dict(keywords_item_data)

            keywords.append(keywords_item)

        rows = []
        _rows = d.pop("rows")
        for rows_item_data in _rows:
            rows_item = LocalRow.from_dict(rows_item_data)

            rows.append(rows_item)

        def _parse_last_checked_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_checked_at = _parse_last_checked_at(d.pop("last_checked_at"))

        local_rankings = cls(
            target_id=target_id,
            domain=domain,
            label=label,
            business=business,
            places=places,
            keywords=keywords,
            rows=rows,
            last_checked_at=last_checked_at,
        )

        local_rankings.additional_properties = d
        return local_rankings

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
