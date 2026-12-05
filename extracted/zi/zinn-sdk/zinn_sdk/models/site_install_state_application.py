from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.site_install_state_application_choices_item import SiteInstallStateApplicationChoicesItem


T = TypeVar("T", bound="SiteInstallStateApplication")


@_attrs_define
class SiteInstallStateApplication:
    """PROVFIX r2. `required: true` on a failed (or stalled) PHP application site created with no application: it cannot
    build until one is chosen, so the screen shows the picker and a plain Retry is refused
    (`refusal.sites.retryNeedsApplication`). `choices` is what may be sent as `application` on `retrySiteProvisioning`
    (empty when not required).

        Attributes:
            required (bool):
            choices (list[SiteInstallStateApplicationChoicesItem]):
    """

    required: bool
    choices: list[SiteInstallStateApplicationChoicesItem]

    def to_dict(self) -> dict[str, Any]:
        required = self.required

        choices = []
        for choices_item_data in self.choices:
            choices_item = choices_item_data.to_dict()
            choices.append(choices_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "required": required,
                "choices": choices,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_install_state_application_choices_item import SiteInstallStateApplicationChoicesItem  # noqa: PLC0415

        d = dict(src_dict)
        required = d.pop("required")

        choices = []
        _choices = d.pop("choices")
        for choices_item_data in _choices:
            choices_item = SiteInstallStateApplicationChoicesItem.from_dict(choices_item_data)

            choices.append(choices_item)

        site_install_state_application = cls(
            required=required,
            choices=choices,
        )

        return site_install_state_application
