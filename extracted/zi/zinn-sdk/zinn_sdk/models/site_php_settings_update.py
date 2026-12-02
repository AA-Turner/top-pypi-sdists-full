from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_php_settings_update_ini import SitePhpSettingsUpdateIni


T = TypeVar("T", bound="SitePhpSettingsUpdate")


@_attrs_define
class SitePhpSettingsUpdate:
    """The **complete** desired state. An omitted key is left alone; an omitted *member* of a key that IS present is
    cleared.

        Attributes:
            extensions (list[str] | Unset): The Tier 2 extensions to have enabled. Naming a Tier 0/1 extension is a `422`
                rather than a silent no-op, and naming a Tier 3 one is a `422` too — filtering them would report success for
                something that did not happen.
            ini (SitePhpSettingsUpdateIni | Unset): The `php.ini` overrides to have set. Values are strings, as PHP reads
                them.
    """

    extensions: list[str] | Unset = UNSET
    ini: SitePhpSettingsUpdateIni | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        extensions: list[str] | Unset = UNSET
        if not isinstance(self.extensions, Unset):
            extensions = self.extensions

        ini: dict[str, Any] | Unset = UNSET
        if not isinstance(self.ini, Unset):
            ini = self.ini.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if extensions is not UNSET:
            field_dict["extensions"] = extensions
        if ini is not UNSET:
            field_dict["ini"] = ini

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_php_settings_update_ini import SitePhpSettingsUpdateIni  # noqa: PLC0415

        d = dict(src_dict)
        extensions = cast(list[str], d.pop("extensions", UNSET))

        _ini = d.pop("ini", UNSET)
        ini: SitePhpSettingsUpdateIni | Unset
        if isinstance(_ini, Unset):
            ini = UNSET
        else:
            ini = SitePhpSettingsUpdateIni.from_dict(_ini)

        site_php_settings_update = cls(
            extensions=extensions,
            ini=ini,
        )

        return site_php_settings_update
