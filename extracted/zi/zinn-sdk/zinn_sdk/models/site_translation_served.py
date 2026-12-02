from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.site_translation_served_state import SiteTranslationServedState

T = TypeVar("T", bound="SiteTranslationServed")


@_attrs_define
class SiteTranslationServed:
    """
    Attributes:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        state (SiteTranslationServedState): The Site Translation state; `disabled` when the site has none.
        served_locales (list[str]): The languages this site publishes, sorted. Empty means none — never "all".
    """

    site_id: UUID
    state: SiteTranslationServedState
    served_locales: list[str]

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        state = self.state.value

        served_locales = self.served_locales

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "site_id": site_id,
                "state": state,
                "served_locales": served_locales,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        state = SiteTranslationServedState(d.pop("state"))

        served_locales = cast(list[str], d.pop("served_locales"))

        site_translation_served = cls(
            site_id=site_id,
            state=state,
            served_locales=served_locales,
        )

        return site_translation_served
