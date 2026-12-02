from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.bulk_installed_plugin import BulkInstalledPlugin
    from ..models.bulk_installed_plugins_unreadable_item import BulkInstalledPluginsUnreadableItem


T = TypeVar("T", bound="BulkInstalledPlugins")


@_attrs_define
class BulkInstalledPlugins:
    """One plugin listing aggregated over the sites that could be read.

    Attributes:
        operation (str):  Example: plugin_activate.
        matched (int): Sites the selection resolves to, counted over the whole selection.
        eligible (int): Of those, how many could take the operation at all.
        read (int): How many were actually listed. ⛔ The number that makes an empty `data` interpretable: `0` means *we
            looked at nothing*, never *nothing is installed*.
        sampled (bool): True when the selection is larger than what was read.
        uniform (bool): False when the read sites do not all carry the same plugins. Computed here rather than by the
            client, because it decides what the customer is told.
        data (list[BulkInstalledPlugin]):
        unreadable (list[BulkInstalledPluginsUnreadableItem]): Sites in the selection whose plugins could not be listed.
            ⛔ Reported, never dropped — a shorter list that looks complete is worse than a short list that says so.
    """

    operation: str
    matched: int
    eligible: int
    read: int
    sampled: bool
    uniform: bool
    data: list[BulkInstalledPlugin]
    unreadable: list[BulkInstalledPluginsUnreadableItem]

    def to_dict(self) -> dict[str, Any]:
        operation = self.operation

        matched = self.matched

        eligible = self.eligible

        read = self.read

        sampled = self.sampled

        uniform = self.uniform

        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        unreadable = []
        for unreadable_item_data in self.unreadable:
            unreadable_item = unreadable_item_data.to_dict()
            unreadable.append(unreadable_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "operation": operation,
                "matched": matched,
                "eligible": eligible,
                "read": read,
                "sampled": sampled,
                "uniform": uniform,
                "data": data,
                "unreadable": unreadable,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.bulk_installed_plugin import BulkInstalledPlugin  # noqa: PLC0415
        from ..models.bulk_installed_plugins_unreadable_item import BulkInstalledPluginsUnreadableItem  # noqa: PLC0415

        d = dict(src_dict)
        operation = d.pop("operation")

        matched = d.pop("matched")

        eligible = d.pop("eligible")

        read = d.pop("read")

        sampled = d.pop("sampled")

        uniform = d.pop("uniform")

        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = BulkInstalledPlugin.from_dict(data_item_data)

            data.append(data_item)

        unreadable = []
        _unreadable = d.pop("unreadable")
        for unreadable_item_data in _unreadable:
            unreadable_item = BulkInstalledPluginsUnreadableItem.from_dict(unreadable_item_data)

            unreadable.append(unreadable_item)

        bulk_installed_plugins = cls(
            operation=operation,
            matched=matched,
            eligible=eligible,
            read=read,
            sampled=sampled,
            uniform=uniform,
            data=data,
            unreadable=unreadable,
        )

        return bulk_installed_plugins
