from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.external_shop_check_state import ExternalShopCheckState

T = TypeVar("T", bound="ExternalShopCheck")


@_attrs_define
class ExternalShopCheck:
    """
    Attributes:
        id (UUID):
        host (str):
        shop_kind (str):
        covered (bool): False when the shop is beyond the purchased slots; it is kept but not checked.
        state (ExternalShopCheckState):
        reason (str): not_answering, error_page, no_evidence or empty
        http_status (int | None):
        last_checked_at (datetime.datetime | None):
        last_ok_at (datetime.datetime | None):
        failing_since (datetime.datetime | None):
    """

    id: UUID
    host: str
    shop_kind: str
    covered: bool
    state: ExternalShopCheckState
    reason: str
    http_status: int | None
    last_checked_at: datetime.datetime | None
    last_ok_at: datetime.datetime | None
    failing_since: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        host = self.host

        shop_kind = self.shop_kind

        covered = self.covered

        state = self.state.value

        reason = self.reason

        http_status: int | None
        http_status = self.http_status

        last_checked_at: None | str
        if isinstance(self.last_checked_at, datetime.datetime):
            last_checked_at = self.last_checked_at.isoformat()
        else:
            last_checked_at = self.last_checked_at

        last_ok_at: None | str
        if isinstance(self.last_ok_at, datetime.datetime):
            last_ok_at = self.last_ok_at.isoformat()
        else:
            last_ok_at = self.last_ok_at

        failing_since: None | str
        if isinstance(self.failing_since, datetime.datetime):
            failing_since = self.failing_since.isoformat()
        else:
            failing_since = self.failing_since

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "host": host,
                "shop_kind": shop_kind,
                "covered": covered,
                "state": state,
                "reason": reason,
                "http_status": http_status,
                "last_checked_at": last_checked_at,
                "last_ok_at": last_ok_at,
                "failing_since": failing_since,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        host = d.pop("host")

        shop_kind = d.pop("shop_kind")

        covered = d.pop("covered")

        state = ExternalShopCheckState(d.pop("state"))

        reason = d.pop("reason")

        def _parse_http_status(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        http_status = _parse_http_status(d.pop("http_status"))

        def _parse_last_checked_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_checked_at = _parse_last_checked_at(d.pop("last_checked_at"))

        def _parse_last_ok_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_ok_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_ok_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_ok_at = _parse_last_ok_at(d.pop("last_ok_at"))

        def _parse_failing_since(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                failing_since_type_0 = datetime.datetime.fromisoformat(data)

                return failing_since_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        failing_since = _parse_failing_since(d.pop("failing_since"))

        external_shop_check = cls(
            id=id,
            host=host,
            shop_kind=shop_kind,
            covered=covered,
            state=state,
            reason=reason,
            http_status=http_status,
            last_checked_at=last_checked_at,
            last_ok_at=last_ok_at,
            failing_since=failing_since,
        )

        external_shop_check.additional_properties = d
        return external_shop_check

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
