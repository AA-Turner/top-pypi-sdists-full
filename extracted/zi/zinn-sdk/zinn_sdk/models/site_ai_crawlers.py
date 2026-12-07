from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.site_ai_crawlers_catalogue_item import SiteAiCrawlersCatalogueItem
    from ..models.site_ai_crawlers_ledger import SiteAiCrawlersLedger
    from ..models.site_ai_crawlers_rules import SiteAiCrawlersRules


T = TypeVar("T", bound="SiteAiCrawlers")


@_attrs_define
class SiteAiCrawlers:
    """
    Attributes:
        catalogue (list[SiteAiCrawlersCatalogueItem]):
        ledger (SiteAiCrawlersLedger):
        rules (SiteAiCrawlersRules):
        applied (bool):
        applied_at (datetime.datetime | None):
        apply_error (str):
        updated_at (datetime.datetime | None):
    """

    catalogue: list[SiteAiCrawlersCatalogueItem]
    ledger: SiteAiCrawlersLedger
    rules: SiteAiCrawlersRules
    applied: bool
    applied_at: datetime.datetime | None
    apply_error: str
    updated_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        catalogue = []
        for catalogue_item_data in self.catalogue:
            catalogue_item = catalogue_item_data.to_dict()
            catalogue.append(catalogue_item)

        ledger = self.ledger.to_dict()

        rules = self.rules.to_dict()

        applied = self.applied

        applied_at: None | str
        if isinstance(self.applied_at, datetime.datetime):
            applied_at = self.applied_at.isoformat()
        else:
            applied_at = self.applied_at

        apply_error = self.apply_error

        updated_at: None | str
        if isinstance(self.updated_at, datetime.datetime):
            updated_at = self.updated_at.isoformat()
        else:
            updated_at = self.updated_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "catalogue": catalogue,
                "ledger": ledger,
                "rules": rules,
                "applied": applied,
                "applied_at": applied_at,
                "apply_error": apply_error,
                "updated_at": updated_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_ai_crawlers_catalogue_item import SiteAiCrawlersCatalogueItem  # noqa: PLC0415
        from ..models.site_ai_crawlers_ledger import SiteAiCrawlersLedger  # noqa: PLC0415
        from ..models.site_ai_crawlers_rules import SiteAiCrawlersRules  # noqa: PLC0415

        d = dict(src_dict)
        catalogue = []
        _catalogue = d.pop("catalogue")
        for catalogue_item_data in _catalogue:
            catalogue_item = SiteAiCrawlersCatalogueItem.from_dict(catalogue_item_data)

            catalogue.append(catalogue_item)

        ledger = SiteAiCrawlersLedger.from_dict(d.pop("ledger"))

        rules = SiteAiCrawlersRules.from_dict(d.pop("rules"))

        applied = d.pop("applied")

        def _parse_applied_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                applied_at_type_0 = datetime.datetime.fromisoformat(data)

                return applied_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        applied_at = _parse_applied_at(d.pop("applied_at"))

        apply_error = d.pop("apply_error")

        def _parse_updated_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                updated_at_type_0 = datetime.datetime.fromisoformat(data)

                return updated_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        updated_at = _parse_updated_at(d.pop("updated_at"))

        site_ai_crawlers = cls(
            catalogue=catalogue,
            ledger=ledger,
            rules=rules,
            applied=applied,
            applied_at=applied_at,
            apply_error=apply_error,
            updated_at=updated_at,
        )

        site_ai_crawlers.additional_properties = d
        return site_ai_crawlers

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
