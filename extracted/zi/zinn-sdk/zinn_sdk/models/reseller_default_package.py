from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.reseller_default_package_choice import ResellerDefaultPackageChoice
    from ..models.reseller_pending_client import ResellerPendingClient


T = TypeVar("T", bound="ResellerDefaultPackage")


@_attrs_define
class ResellerDefaultPackage:
    """
    Attributes:
        plan_version_id (None | UUID): Your default client package, or null when none is set.
        currency (str): The currency you are settled in; choices are priced in it.
        choices (list[ResellerDefaultPackageChoice]):
        pending_clients (list[ResellerPendingClient]): Your clients that have no package while you have no default set,
            oldest first. You are e-mailed once per client; a client leaves this list as soon as it holds a package.
    """

    plan_version_id: None | UUID
    currency: str
    choices: list[ResellerDefaultPackageChoice]
    pending_clients: list[ResellerPendingClient]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        plan_version_id: None | str
        if isinstance(self.plan_version_id, UUID):
            plan_version_id = str(self.plan_version_id)
        else:
            plan_version_id = self.plan_version_id

        currency = self.currency

        choices = []
        for choices_item_data in self.choices:
            choices_item = choices_item_data.to_dict()
            choices.append(choices_item)

        pending_clients = []
        for pending_clients_item_data in self.pending_clients:
            pending_clients_item = pending_clients_item_data.to_dict()
            pending_clients.append(pending_clients_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "plan_version_id": plan_version_id,
                "currency": currency,
                "choices": choices,
                "pending_clients": pending_clients,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.reseller_default_package_choice import ResellerDefaultPackageChoice  # noqa: PLC0415
        from ..models.reseller_pending_client import ResellerPendingClient  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_plan_version_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                plan_version_id_type_0 = UUID(data)

                return plan_version_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        plan_version_id = _parse_plan_version_id(d.pop("plan_version_id"))

        currency = d.pop("currency")

        choices = []
        _choices = d.pop("choices")
        for choices_item_data in _choices:
            choices_item = ResellerDefaultPackageChoice.from_dict(choices_item_data)

            choices.append(choices_item)

        pending_clients = []
        _pending_clients = d.pop("pending_clients")
        for pending_clients_item_data in _pending_clients:
            pending_clients_item = ResellerPendingClient.from_dict(pending_clients_item_data)

            pending_clients.append(pending_clients_item)

        reseller_default_package = cls(
            plan_version_id=plan_version_id,
            currency=currency,
            choices=choices,
            pending_clients=pending_clients,
        )

        reseller_default_package.additional_properties = d
        return reseller_default_package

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
