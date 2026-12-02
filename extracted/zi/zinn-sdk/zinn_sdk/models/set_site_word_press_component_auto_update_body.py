from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.set_site_word_press_component_auto_update_body_auto_update import (
    SetSiteWordPressComponentAutoUpdateBodyAutoUpdate,
)
from ..models.set_site_word_press_component_auto_update_body_kind import SetSiteWordPressComponentAutoUpdateBodyKind

T = TypeVar("T", bound="SetSiteWordPressComponentAutoUpdateBody")


@_attrs_define
class SetSiteWordPressComponentAutoUpdateBody:
    """
    Attributes:
        kind (SetSiteWordPressComponentAutoUpdateBodyKind):  Example: plugin.
        name (str): The plugin or theme folder name, as WordPress lists it. Example: woocommerce.
        auto_update (SetSiteWordPressComponentAutoUpdateBodyAutoUpdate): `on`/`off` set an exception; `default` removes
            it. Example: off.
    """

    kind: SetSiteWordPressComponentAutoUpdateBodyKind
    name: str
    auto_update: SetSiteWordPressComponentAutoUpdateBodyAutoUpdate

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        name = self.name

        auto_update = self.auto_update.value

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "kind": kind,
                "name": name,
                "auto_update": auto_update,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = SetSiteWordPressComponentAutoUpdateBodyKind(d.pop("kind"))

        name = d.pop("name")

        auto_update = SetSiteWordPressComponentAutoUpdateBodyAutoUpdate(d.pop("auto_update"))

        set_site_word_press_component_auto_update_body = cls(
            kind=kind,
            name=name,
            auto_update=auto_update,
        )

        return set_site_word_press_component_auto_update_body
