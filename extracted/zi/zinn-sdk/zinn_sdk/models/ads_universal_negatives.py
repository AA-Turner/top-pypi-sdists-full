from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_universal_negatives_sync import AdsUniversalNegativesSync


T = TypeVar("T", bound="AdsUniversalNegatives")


@_attrs_define
class AdsUniversalNegatives:
    """za-333 — the account's one list of universal negatives.

    Attributes:
        connection_id (UUID):
        platform (str):
        supported (bool): Google and Microsoft keep the list.
        list_name (str): The name the list is made with.
        terms (list[str]): The za-217 junk set, each added as a PHRASE negative.
        cap (int): The most entries the network allows on the list.
        sync (AdsUniversalNegativesSync | None):
        checked_at (datetime.datetime | None):
    """

    connection_id: UUID
    platform: str
    supported: bool
    list_name: str
    terms: list[str]
    cap: int
    sync: AdsUniversalNegativesSync | None
    checked_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.ads_universal_negatives_sync import AdsUniversalNegativesSync  # noqa: PLC0415

        connection_id = str(self.connection_id)

        platform = self.platform

        supported = self.supported

        list_name = self.list_name

        terms = self.terms

        cap = self.cap

        sync: dict[str, Any] | None
        if isinstance(self.sync, AdsUniversalNegativesSync):
            sync = self.sync.to_dict()
        else:
            sync = self.sync

        checked_at: None | str
        if isinstance(self.checked_at, datetime.datetime):
            checked_at = self.checked_at.isoformat()
        else:
            checked_at = self.checked_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "connection_id": connection_id,
                "platform": platform,
                "supported": supported,
                "list_name": list_name,
                "terms": terms,
                "cap": cap,
                "sync": sync,
                "checked_at": checked_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_universal_negatives_sync import AdsUniversalNegativesSync  # noqa: PLC0415

        d = dict(src_dict)
        connection_id = UUID(d.pop("connection_id"))

        platform = d.pop("platform")

        supported = d.pop("supported")

        list_name = d.pop("list_name")

        terms = cast(list[str], d.pop("terms"))

        cap = d.pop("cap")

        def _parse_sync(data: object) -> AdsUniversalNegativesSync | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                sync_type_1 = AdsUniversalNegativesSync.from_dict(data)

                return sync_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsUniversalNegativesSync | None, data)

        sync = _parse_sync(d.pop("sync"))

        def _parse_checked_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        checked_at = _parse_checked_at(d.pop("checked_at"))

        ads_universal_negatives = cls(
            connection_id=connection_id,
            platform=platform,
            supported=supported,
            list_name=list_name,
            terms=terms,
            cap=cap,
            sync=sync,
            checked_at=checked_at,
        )

        ads_universal_negatives.additional_properties = d
        return ads_universal_negatives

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
