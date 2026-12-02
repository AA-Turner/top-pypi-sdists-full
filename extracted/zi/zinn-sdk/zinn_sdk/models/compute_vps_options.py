from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.compute_addon_offer import ComputeAddonOffer


T = TypeVar("T", bound="ComputeVpsOptions")


@_attrs_define
class ComputeVpsOptions:
    """The paid options a VPS of one size can carry, grouped by kind.

    Attributes:
        size (str):
        cpanel (list[ComputeAddonOffer]):
        backup (list[ComputeAddonOffer]):
        disk (list[ComputeAddonOffer]):
        image (list[ComputeAddonOffer]): Only the operating systems that carry a price. A free image needs no row.
        resizable (bool):
        resize_reason (str):
    """

    size: str
    cpanel: list[ComputeAddonOffer]
    backup: list[ComputeAddonOffer]
    disk: list[ComputeAddonOffer]
    image: list[ComputeAddonOffer]
    resizable: bool
    resize_reason: str

    def to_dict(self) -> dict[str, Any]:
        size = self.size

        cpanel = []
        for cpanel_item_data in self.cpanel:
            cpanel_item = cpanel_item_data.to_dict()
            cpanel.append(cpanel_item)

        backup = []
        for backup_item_data in self.backup:
            backup_item = backup_item_data.to_dict()
            backup.append(backup_item)

        disk = []
        for disk_item_data in self.disk:
            disk_item = disk_item_data.to_dict()
            disk.append(disk_item)

        image = []
        for image_item_data in self.image:
            image_item = image_item_data.to_dict()
            image.append(image_item)

        resizable = self.resizable

        resize_reason = self.resize_reason

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "size": size,
                "cpanel": cpanel,
                "backup": backup,
                "disk": disk,
                "image": image,
                "resizable": resizable,
                "resize_reason": resize_reason,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.compute_addon_offer import ComputeAddonOffer  # noqa: PLC0415

        d = dict(src_dict)
        size = d.pop("size")

        cpanel = []
        _cpanel = d.pop("cpanel")
        for cpanel_item_data in _cpanel:
            cpanel_item = ComputeAddonOffer.from_dict(cpanel_item_data)

            cpanel.append(cpanel_item)

        backup = []
        _backup = d.pop("backup")
        for backup_item_data in _backup:
            backup_item = ComputeAddonOffer.from_dict(backup_item_data)

            backup.append(backup_item)

        disk = []
        _disk = d.pop("disk")
        for disk_item_data in _disk:
            disk_item = ComputeAddonOffer.from_dict(disk_item_data)

            disk.append(disk_item)

        image = []
        _image = d.pop("image")
        for image_item_data in _image:
            image_item = ComputeAddonOffer.from_dict(image_item_data)

            image.append(image_item)

        resizable = d.pop("resizable")

        resize_reason = d.pop("resize_reason")

        compute_vps_options = cls(
            size=size,
            cpanel=cpanel,
            backup=backup,
            disk=disk,
            image=image,
            resizable=resizable,
            resize_reason=resize_reason,
        )

        return compute_vps_options
