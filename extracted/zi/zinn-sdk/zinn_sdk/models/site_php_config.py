from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_php_option import SitePhpOption


T = TypeVar("T", bound="SitePhpConfig")


@_attrs_define
class SitePhpConfig:
    """A site's changeable `php.ini` settings, as the machine that runs the site describes them. `supported: false` with an
    empty list is a real answer — the hosting may publish none — and `reason` says which silence it is, because "this
    hosting has no such feature" and "we have not built it" look identical as an empty list and need different responses
    from the reader.

        Attributes:
            supported (bool): Whether this site's hosting publishes changeable PHP settings.
            reason (str): Why there are none, in words a customer can act on. Empty when `supported` is true.
            options (list[SitePhpOption]):
            moved_to_plan_settings (list[str] | Unset): Directives the vendor publishes but whose legal range is OUR policy,
                so they are returned by `getSitePhpSettings` (with the plan's cap) instead of here. Named rather than silently
                dropped, so a reader can tell "the vendor stopped publishing it" from "we moved it". The selector caps
                `memory_limit` at 512M while the `starter` tier allows 1024M, so rendering the vendor's range made the
                customer's own entitlement unreachable (D14362).
    """

    supported: bool
    reason: str
    options: list[SitePhpOption]
    moved_to_plan_settings: list[str] | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        supported = self.supported

        reason = self.reason

        options = []
        for options_item_data in self.options:
            options_item = options_item_data.to_dict()
            options.append(options_item)

        moved_to_plan_settings: list[str] | Unset = UNSET
        if not isinstance(self.moved_to_plan_settings, Unset):
            moved_to_plan_settings = self.moved_to_plan_settings

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "supported": supported,
                "reason": reason,
                "options": options,
            }
        )
        if moved_to_plan_settings is not UNSET:
            field_dict["moved_to_plan_settings"] = moved_to_plan_settings

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_php_option import SitePhpOption  # noqa: PLC0415

        d = dict(src_dict)
        supported = d.pop("supported")

        reason = d.pop("reason")

        options = []
        _options = d.pop("options")
        for options_item_data in _options:
            options_item = SitePhpOption.from_dict(options_item_data)

            options.append(options_item)

        moved_to_plan_settings = cast(list[str], d.pop("moved_to_plan_settings", UNSET))

        site_php_config = cls(
            supported=supported,
            reason=reason,
            options=options,
            moved_to_plan_settings=moved_to_plan_settings,
        )

        return site_php_config
