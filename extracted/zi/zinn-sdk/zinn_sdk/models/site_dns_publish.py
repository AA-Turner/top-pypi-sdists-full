from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_dns_publish_publish_on import SiteDnsPublishPublishOn
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.own_dns_preflight import OwnDnsPreflight


T = TypeVar("T", bound="SiteDnsPublish")


@_attrs_define
class SiteDnsPublish:
    """
    Attributes:
        site_id (UUID):
        publish_on (SiteDnsPublishPublishOn):
        preflight (None | OwnDnsPreflight | Unset): Present on a PUT to `own`; null otherwise.
    """

    site_id: UUID
    publish_on: SiteDnsPublishPublishOn
    preflight: None | OwnDnsPreflight | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.own_dns_preflight import OwnDnsPreflight  # noqa: PLC0415

        site_id = str(self.site_id)

        publish_on = self.publish_on.value

        preflight: dict[str, Any] | None | Unset
        if isinstance(self.preflight, Unset):
            preflight = UNSET
        elif isinstance(self.preflight, OwnDnsPreflight):
            preflight = self.preflight.to_dict()
        else:
            preflight = self.preflight

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "publish_on": publish_on,
            }
        )
        if preflight is not UNSET:
            field_dict["preflight"] = preflight

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.own_dns_preflight import OwnDnsPreflight  # noqa: PLC0415

        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        publish_on = SiteDnsPublishPublishOn(d.pop("publish_on"))

        def _parse_preflight(data: object) -> None | OwnDnsPreflight | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                preflight_type_1 = OwnDnsPreflight.from_dict(data)

                return preflight_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | OwnDnsPreflight | Unset, data)

        preflight = _parse_preflight(d.pop("preflight", UNSET))

        site_dns_publish = cls(
            site_id=site_id,
            publish_on=publish_on,
            preflight=preflight,
        )

        site_dns_publish.additional_properties = d
        return site_dns_publish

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
