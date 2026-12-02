from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.disconnect_ads_connection_response_200_status import DisconnectAdsConnectionResponse200Status

if TYPE_CHECKING:
    from ..models.ads_grant_revoke_outcome import AdsGrantRevokeOutcome
    from ..models.disconnect_ads_connection_response_200_deleted import DisconnectAdsConnectionResponse200Deleted


T = TypeVar("T", bound="DisconnectAdsConnectionResponse200")


@_attrs_define
class DisconnectAdsConnectionResponse200:
    """
    Attributes:
        id (UUID):
        status (DisconnectAdsConnectionResponse200Status):
        forgotten (bool):
        deleted (DisconnectAdsConnectionResponse200Deleted):
        revoke (AdsGrantRevokeOutcome): za-97: what Disconnect did with the person's grant at the network (docs/1006
            §Connect).
    """

    id: UUID
    status: DisconnectAdsConnectionResponse200Status
    forgotten: bool
    deleted: DisconnectAdsConnectionResponse200Deleted
    revoke: AdsGrantRevokeOutcome
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        status = self.status.value

        forgotten = self.forgotten

        deleted = self.deleted.to_dict()

        revoke = self.revoke.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "status": status,
                "forgotten": forgotten,
                "deleted": deleted,
                "revoke": revoke,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_grant_revoke_outcome import AdsGrantRevokeOutcome  # noqa: PLC0415
        from ..models.disconnect_ads_connection_response_200_deleted import DisconnectAdsConnectionResponse200Deleted  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        status = DisconnectAdsConnectionResponse200Status(d.pop("status"))

        forgotten = d.pop("forgotten")

        deleted = DisconnectAdsConnectionResponse200Deleted.from_dict(d.pop("deleted"))

        revoke = AdsGrantRevokeOutcome.from_dict(d.pop("revoke"))

        disconnect_ads_connection_response_200 = cls(
            id=id,
            status=status,
            forgotten=forgotten,
            deleted=deleted,
            revoke=revoke,
        )

        disconnect_ads_connection_response_200.additional_properties = d
        return disconnect_ads_connection_response_200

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
