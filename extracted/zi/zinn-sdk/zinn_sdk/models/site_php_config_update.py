from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.site_php_config_update_values import SitePhpConfigUpdateValues


T = TypeVar("T", bound="SitePhpConfigUpdate")


@_attrs_define
class SitePhpConfigUpdate:
    """The **complete** set of overrides to apply. An omitted name is cleared; `{}` resets every setting to the machine's
    defaults.

        Attributes:
            values (SitePhpConfigUpdateValues):  Example: {'memory_limit': '256M', 'max_execution_time': '60'}.
    """

    values: SitePhpConfigUpdateValues

    def to_dict(self) -> dict[str, Any]:
        values = self.values.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "values": values,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_php_config_update_values import SitePhpConfigUpdateValues  # noqa: PLC0415

        d = dict(src_dict)
        values = SitePhpConfigUpdateValues.from_dict(d.pop("values"))

        site_php_config_update = cls(
            values=values,
        )

        return site_php_config_update
