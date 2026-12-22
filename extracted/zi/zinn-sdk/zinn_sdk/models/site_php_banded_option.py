from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.site_php_banded_option_band import SitePhpBandedOptionBand
from ..models.site_php_banded_option_cap_source import SitePhpBandedOptionCapSource
from ..models.site_php_banded_option_kind import SitePhpBandedOptionKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="SitePhpBandedOption")


@_attrs_define
class SitePhpBandedOption:
    """One `php.ini` directive a customer may change. The staff-only band never appears here — those directives are the
    isolation boundary between tenants on shared hardware.

        Attributes:
            name (str):
            band (SitePhpBandedOptionBand): `capped` is bounded by the site's plan; `free` has no plan gate.
            kind (SitePhpBandedOptionKind):
            default (str):
            value (None | str): `null` when the site is **inheriting** the default rather than having set it — a different
                fact from setting it to the same text, and the only one of the two that survives a change of the platform
                default.
            choices (list[str]):
            cap (str): The highest value this site's plan allows, in the directive's own notation (`1G`, `600`). Empty for a
                `free` directive.
            cap_raised_by_support (bool): Whether a staff override is what makes `cap` bigger than the plan's own ceiling.
                our policy requires an override to be visible to the customer; this is that.
            description (str): The machine's own sentence about this directive, empty when it publishes none. ⛔ Deliberately
                not a translated label of ours: a per-directive string would be a computed i18n key family AND twenty-five
                sentences to keep true as PHP changes, and it would silently mislabel a control that still wrote the right key
                the first time CloudLinux altered one.
            cap_source (SitePhpBandedOptionCapSource | Unset): Where `cap` comes from. `server` for the memory-derived
                directives (`memory_limit`, `post_max_size`, `upload_max_filesize`) of a site on the customer's OWN cloud
                server: the cap is that server's RAM, and a value above it is refused with `refusal.php.iniOverServerMemory` (a
                server resize, never a hosting-plan upgrade). On such a site every other cap is our fixed limit: a value above
                it is refused with `refusal.php.iniOverServerLimit`, also never a hosting-plan upgrade. `plan` everywhere else.
            override_expires_at (datetime.datetime | None | Unset): When the support override lapses. Every override
                expires.
    """

    name: str
    band: SitePhpBandedOptionBand
    kind: SitePhpBandedOptionKind
    default: str
    value: None | str
    choices: list[str]
    cap: str
    cap_raised_by_support: bool
    description: str
    cap_source: SitePhpBandedOptionCapSource | Unset = UNSET
    override_expires_at: datetime.datetime | None | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        band = self.band.value

        kind = self.kind.value

        default = self.default

        value: None | str
        value = self.value

        choices = self.choices

        cap = self.cap

        cap_raised_by_support = self.cap_raised_by_support

        description = self.description

        cap_source: str | Unset = UNSET
        if not isinstance(self.cap_source, Unset):
            cap_source = self.cap_source.value

        override_expires_at: None | str | Unset
        if isinstance(self.override_expires_at, Unset):
            override_expires_at = UNSET
        elif isinstance(self.override_expires_at, datetime.datetime):
            override_expires_at = self.override_expires_at.isoformat()
        else:
            override_expires_at = self.override_expires_at

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "name": name,
                "band": band,
                "kind": kind,
                "default": default,
                "value": value,
                "choices": choices,
                "cap": cap,
                "cap_raised_by_support": cap_raised_by_support,
                "description": description,
            }
        )
        if cap_source is not UNSET:
            field_dict["cap_source"] = cap_source
        if override_expires_at is not UNSET:
            field_dict["override_expires_at"] = override_expires_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        band = SitePhpBandedOptionBand(d.pop("band"))

        kind = SitePhpBandedOptionKind(d.pop("kind"))

        default = d.pop("default")

        def _parse_value(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        value = _parse_value(d.pop("value"))

        choices = cast(list[str], d.pop("choices"))

        cap = d.pop("cap")

        cap_raised_by_support = d.pop("cap_raised_by_support")

        description = d.pop("description")

        _cap_source = d.pop("cap_source", UNSET)
        cap_source: SitePhpBandedOptionCapSource | Unset
        if isinstance(_cap_source, Unset):
            cap_source = UNSET
        else:
            cap_source = SitePhpBandedOptionCapSource(_cap_source)

        def _parse_override_expires_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                override_expires_at_type_0 = datetime.datetime.fromisoformat(data)

                return override_expires_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        override_expires_at = _parse_override_expires_at(d.pop("override_expires_at", UNSET))

        site_php_banded_option = cls(
            name=name,
            band=band,
            kind=kind,
            default=default,
            value=value,
            choices=choices,
            cap=cap,
            cap_raised_by_support=cap_raised_by_support,
            description=description,
            cap_source=cap_source,
            override_expires_at=override_expires_at,
        )

        return site_php_banded_option
