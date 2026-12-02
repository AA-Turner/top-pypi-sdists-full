from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.public_cart_server_create_interval import PublicCartServerCreateInterval

T = TypeVar("T", bound="PublicCartServerCreate")


@_attrs_define
class PublicCartServerCreate:
    """
    Attributes:
        plan_code (str): The catalogue code of the size, as `listCatalogCompute` publishes it (e.g.
            `zinn_cloud_business`). A **plan code** rather than a `plan_version_id`, because that is what the engine
            resolves an order from — pinning the immutable version so a catalogue edit cannot reprice a basket somebody is
            part-way through is the server's job, not the client's.
        interval (PublicCartServerCreateInterval): The term the machine is bought for. A cadence the chosen size is not
            priced at is a `422`; `listCatalogCompute` publishes every cadence each size is sold at, so a term picker built
            from it never offers one that cannot be honoured.
        name (str): What the customer will call the machine. Unique within a basket — two lines naming the same machine
            each pass individually and collide only once both are fulfilled, which is after the card.
    """

    plan_code: str
    interval: PublicCartServerCreateInterval
    name: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        plan_code = self.plan_code

        interval = self.interval.value

        name = self.name

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "plan_code": plan_code,
                "interval": interval,
                "name": name,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        plan_code = d.pop("plan_code")

        interval = PublicCartServerCreateInterval(d.pop("interval"))

        name = d.pop("name")

        public_cart_server_create = cls(
            plan_code=plan_code,
            interval=interval,
            name=name,
        )

        public_cart_server_create.additional_properties = d
        return public_cart_server_create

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
