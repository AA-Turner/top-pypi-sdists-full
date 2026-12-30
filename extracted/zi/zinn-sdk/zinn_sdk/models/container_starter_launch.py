from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.container_starter_launch_kind import ContainerStarterLaunchKind
from ..models.container_starter_launch_plan import ContainerStarterLaunchPlan
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.container_starter_item import ContainerStarterItem


T = TypeVar("T", bound="ContainerStarterLaunch")


@_attrs_define
class ContainerStarterLaunch:
    """
    Attributes:
        plan (ContainerStarterLaunchPlan):
        kind (ContainerStarterLaunchKind):
        name (str):
        device_id (str | Unset): The random id our dashboard keeps in this browser. Only a free app uses it, to keep the
            free plan at one app per person; stored as a keyed hash. Leave it out elsewhere.
        location (str | Unset): A `code` of `listContainers`' `locations`; Nuremberg (`nbg1`) without it.
        lang (str | Unset):
        tagline (str | Unset):
        about (str | Unset):
        colour (str | Unset):
        items (list[ContainerStarterItem] | Unset):
        contact (str | Unset):
        times (list[str] | Unset):
    """

    plan: ContainerStarterLaunchPlan
    kind: ContainerStarterLaunchKind
    name: str
    device_id: str | Unset = UNSET
    location: str | Unset = UNSET
    lang: str | Unset = UNSET
    tagline: str | Unset = UNSET
    about: str | Unset = UNSET
    colour: str | Unset = UNSET
    items: list[ContainerStarterItem] | Unset = UNSET
    contact: str | Unset = UNSET
    times: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        plan = self.plan.value

        kind = self.kind.value

        name = self.name

        device_id = self.device_id

        location = self.location

        lang = self.lang

        tagline = self.tagline

        about = self.about

        colour = self.colour

        items: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.items, Unset):
            items = []
            for items_item_data in self.items:
                items_item = items_item_data.to_dict()
                items.append(items_item)

        contact = self.contact

        times: list[str] | Unset = UNSET
        if not isinstance(self.times, Unset):
            times = self.times

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "plan": plan,
                "kind": kind,
                "name": name,
            }
        )
        if device_id is not UNSET:
            field_dict["device_id"] = device_id
        if location is not UNSET:
            field_dict["location"] = location
        if lang is not UNSET:
            field_dict["lang"] = lang
        if tagline is not UNSET:
            field_dict["tagline"] = tagline
        if about is not UNSET:
            field_dict["about"] = about
        if colour is not UNSET:
            field_dict["colour"] = colour
        if items is not UNSET:
            field_dict["items"] = items
        if contact is not UNSET:
            field_dict["contact"] = contact
        if times is not UNSET:
            field_dict["times"] = times

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.container_starter_item import ContainerStarterItem  # noqa: PLC0415

        d = dict(src_dict)
        plan = ContainerStarterLaunchPlan(d.pop("plan"))

        kind = ContainerStarterLaunchKind(d.pop("kind"))

        name = d.pop("name")

        device_id = d.pop("device_id", UNSET)

        location = d.pop("location", UNSET)

        lang = d.pop("lang", UNSET)

        tagline = d.pop("tagline", UNSET)

        about = d.pop("about", UNSET)

        colour = d.pop("colour", UNSET)

        _items = d.pop("items", UNSET)
        items: list[ContainerStarterItem] | Unset = UNSET
        if _items is not UNSET:
            items = []
            for items_item_data in _items:
                items_item = ContainerStarterItem.from_dict(items_item_data)

                items.append(items_item)

        contact = d.pop("contact", UNSET)

        times = cast(list[str], d.pop("times", UNSET))

        container_starter_launch = cls(
            plan=plan,
            kind=kind,
            name=name,
            device_id=device_id,
            location=location,
            lang=lang,
            tagline=tagline,
            about=about,
            colour=colour,
            items=items,
            contact=contact,
            times=times,
        )

        container_starter_launch.additional_properties = d
        return container_starter_launch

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
