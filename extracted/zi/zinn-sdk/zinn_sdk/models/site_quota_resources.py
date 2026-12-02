from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_object_storage import SiteObjectStorage
    from ..models.site_quota_resource import SiteQuotaResource


T = TypeVar("T", bound="SiteQuotaResources")


@_attrs_define
class SiteQuotaResources:
    """
    Attributes:
        frozen_over_slots (bool): Whether the platform has restricted this site because it was moved in while its plan
            had no free site slot (row 1107#13). It lifts by itself within about ten minutes of an upgrade, an added slot or
            a deleted site. Like `frozen`, it is never "is this site restricted": a site held by the malware ladder answers
            false.
        frozen (bool): Whether the platform has restricted this site **for being over a quota**. It is deliberately not
            "is this site restricted": that rung is shared with the malware and abuse ladders, and a client must not offer
            "buy more space to fix this" to a customer whose site is held for phishing.
        resources (list[SiteQuotaResource]): Only resources this site's driver can actually enforce. Empty on a managed
            hosting package, where the disk ceiling belongs to the package type and inodes do not exist.
        object_storage (None | SiteObjectStorage | Unset): This site's object storage (an LMS Moodle site's course files
            over 1 MB, a files site's store) against its allowance, or null when the site keeps nothing on object storage.
            Comes with the plan (`object_storage_gb` / `files_object_gb`) or a staff override. At 100% new files stay on the
            site's own disk; nothing is deleted.
    """

    frozen_over_slots: bool
    frozen: bool
    resources: list[SiteQuotaResource]
    object_storage: None | SiteObjectStorage | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.site_object_storage import SiteObjectStorage  # noqa: PLC0415

        frozen_over_slots = self.frozen_over_slots

        frozen = self.frozen

        resources = []
        for resources_item_data in self.resources:
            resources_item = resources_item_data.to_dict()
            resources.append(resources_item)

        object_storage: dict[str, Any] | None | Unset
        if isinstance(self.object_storage, Unset):
            object_storage = UNSET
        elif isinstance(self.object_storage, SiteObjectStorage):
            object_storage = self.object_storage.to_dict()
        else:
            object_storage = self.object_storage

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "frozen_over_slots": frozen_over_slots,
                "frozen": frozen,
                "resources": resources,
            }
        )
        if object_storage is not UNSET:
            field_dict["object_storage"] = object_storage

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_object_storage import SiteObjectStorage  # noqa: PLC0415
        from ..models.site_quota_resource import SiteQuotaResource  # noqa: PLC0415

        d = dict(src_dict)
        frozen_over_slots = d.pop("frozen_over_slots")

        frozen = d.pop("frozen")

        resources = []
        _resources = d.pop("resources")
        for resources_item_data in _resources:
            resources_item = SiteQuotaResource.from_dict(resources_item_data)

            resources.append(resources_item)

        def _parse_object_storage(data: object) -> None | SiteObjectStorage | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                object_storage_type_0 = SiteObjectStorage.from_dict(data)

                return object_storage_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteObjectStorage | Unset, data)

        object_storage = _parse_object_storage(d.pop("object_storage", UNSET))

        site_quota_resources = cls(
            frozen_over_slots=frozen_over_slots,
            frozen=frozen,
            resources=resources,
            object_storage=object_storage,
        )

        site_quota_resources.additional_properties = d
        return site_quota_resources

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
