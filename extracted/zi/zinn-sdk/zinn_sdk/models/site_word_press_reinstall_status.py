from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.site_word_press_reinstall_status_run_type_0 import SiteWordPressReinstallStatusRunType0


T = TypeVar("T", bound="SiteWordPressReinstallStatus")


@_attrs_define
class SiteWordPressReinstallStatus:
    """The latest live reinstall of a site's WordPress core files (P3-095).

    Attributes:
        run (None | SiteWordPressReinstallStatusRunType0):
    """

    run: None | SiteWordPressReinstallStatusRunType0
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.site_word_press_reinstall_status_run_type_0 import SiteWordPressReinstallStatusRunType0  # noqa: PLC0415

        run: dict[str, Any] | None
        if isinstance(self.run, SiteWordPressReinstallStatusRunType0):
            run = self.run.to_dict()
        else:
            run = self.run

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "run": run,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_word_press_reinstall_status_run_type_0 import SiteWordPressReinstallStatusRunType0  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_run(data: object) -> None | SiteWordPressReinstallStatusRunType0:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                run_type_0 = SiteWordPressReinstallStatusRunType0.from_dict(data)

                return run_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteWordPressReinstallStatusRunType0, data)

        run = _parse_run(d.pop("run"))

        site_word_press_reinstall_status = cls(
            run=run,
        )

        site_word_press_reinstall_status.additional_properties = d
        return site_word_press_reinstall_status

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
