from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.testing_account_mode import TestingAccountMode
from ..models.testing_kind import TestingKind
from ..models.testing_state import TestingState

T = TypeVar("T", bound="TestingRequest")


@_attrs_define
class TestingRequest:
    """
    Attributes:
        id (UUID):
        site_id (None | UUID):
        app_id (None | UUID):
        address (str): The public address at the time of the click.
        kind (TestingKind):
        account_mode (TestingAccountMode): Whether testers need an account: `none`, they sign up and make their own
            (`own_signup`), or the customer gives test logins on the order page of Zinn Hub® (`given`). Never send a login
            here.
        state (TestingState): `opened` says only that the order page was opened; every other state comes from Zinn Hub®.
        reason_code (str): Empty when there is nothing to say.
        testers (int | None): Null while Zinn Hub® has not told us.
        testers_paid (int):
        reports_ready (int):
        open_url (str): The page on Zinn Hub®.
        created_at (datetime.datetime):
        last_event_at (datetime.datetime | None):
    """

    id: UUID
    site_id: None | UUID
    app_id: None | UUID
    address: str
    kind: TestingKind
    account_mode: TestingAccountMode
    state: TestingState
    reason_code: str
    testers: int | None
    testers_paid: int
    reports_ready: int
    open_url: str
    created_at: datetime.datetime
    last_event_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        site_id: None | str
        if isinstance(self.site_id, UUID):
            site_id = str(self.site_id)
        else:
            site_id = self.site_id

        app_id: None | str
        if isinstance(self.app_id, UUID):
            app_id = str(self.app_id)
        else:
            app_id = self.app_id

        address = self.address

        kind = self.kind.value

        account_mode = self.account_mode.value

        state = self.state.value

        reason_code = self.reason_code

        testers: int | None
        testers = self.testers

        testers_paid = self.testers_paid

        reports_ready = self.reports_ready

        open_url = self.open_url

        created_at = self.created_at.isoformat()

        last_event_at: None | str
        if isinstance(self.last_event_at, datetime.datetime):
            last_event_at = self.last_event_at.isoformat()
        else:
            last_event_at = self.last_event_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "site_id": site_id,
                "app_id": app_id,
                "address": address,
                "kind": kind,
                "account_mode": account_mode,
                "state": state,
                "reason_code": reason_code,
                "testers": testers,
                "testers_paid": testers_paid,
                "reports_ready": reports_ready,
                "open_url": open_url,
                "created_at": created_at,
                "last_event_at": last_event_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        def _parse_site_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                site_id_type_0 = UUID(data)

                return site_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        site_id = _parse_site_id(d.pop("site_id"))

        def _parse_app_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                app_id_type_0 = UUID(data)

                return app_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        app_id = _parse_app_id(d.pop("app_id"))

        address = d.pop("address")

        kind = TestingKind(d.pop("kind"))

        account_mode = TestingAccountMode(d.pop("account_mode"))

        state = TestingState(d.pop("state"))

        reason_code = d.pop("reason_code")

        def _parse_testers(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        testers = _parse_testers(d.pop("testers"))

        testers_paid = d.pop("testers_paid")

        reports_ready = d.pop("reports_ready")

        open_url = d.pop("open_url")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_last_event_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_event_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_event_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_event_at = _parse_last_event_at(d.pop("last_event_at"))

        testing_request = cls(
            id=id,
            site_id=site_id,
            app_id=app_id,
            address=address,
            kind=kind,
            account_mode=account_mode,
            state=state,
            reason_code=reason_code,
            testers=testers,
            testers_paid=testers_paid,
            reports_ready=reports_ready,
            open_url=open_url,
            created_at=created_at,
            last_event_at=last_event_at,
        )

        testing_request.additional_properties = d
        return testing_request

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
