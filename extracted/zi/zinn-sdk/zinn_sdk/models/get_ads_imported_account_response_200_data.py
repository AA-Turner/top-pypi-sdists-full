from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.get_ads_imported_account_response_200_data_state import GetAdsImportedAccountResponse200DataState

if TYPE_CHECKING:
    from ..models.ads_imported_account import AdsImportedAccount
    from ..models.ads_imported_history import AdsImportedHistory
    from ..models.ads_imported_plan import AdsImportedPlan


T = TypeVar("T", bound="GetAdsImportedAccountResponse200Data")


@_attrs_define
class GetAdsImportedAccountResponse200Data:
    """
    Attributes:
        connection_id (UUID):
        state (GetAdsImportedAccountResponse200DataState):
        read_at (datetime.datetime | None):
        import_ (AdsImportedAccount | None):
        error (None | str):
        history (AdsImportedHistory | None):
        plan (AdsImportedPlan | None):
    """

    connection_id: UUID
    state: GetAdsImportedAccountResponse200DataState
    read_at: datetime.datetime | None
    import_: AdsImportedAccount | None
    error: None | str
    history: AdsImportedHistory | None
    plan: AdsImportedPlan | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.ads_imported_account import AdsImportedAccount  # noqa: PLC0415
        from ..models.ads_imported_history import AdsImportedHistory  # noqa: PLC0415
        from ..models.ads_imported_plan import AdsImportedPlan  # noqa: PLC0415

        connection_id = str(self.connection_id)

        state = self.state.value

        read_at: None | str
        if isinstance(self.read_at, datetime.datetime):
            read_at = self.read_at.isoformat()
        else:
            read_at = self.read_at

        import_: dict[str, Any] | None
        if isinstance(self.import_, AdsImportedAccount):
            import_ = self.import_.to_dict()
        else:
            import_ = self.import_

        error: None | str
        error = self.error

        history: dict[str, Any] | None
        if isinstance(self.history, AdsImportedHistory):
            history = self.history.to_dict()
        else:
            history = self.history

        plan: dict[str, Any] | None
        if isinstance(self.plan, AdsImportedPlan):
            plan = self.plan.to_dict()
        else:
            plan = self.plan

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "connection_id": connection_id,
                "state": state,
                "read_at": read_at,
                "import": import_,
                "error": error,
                "history": history,
                "plan": plan,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_imported_account import AdsImportedAccount  # noqa: PLC0415
        from ..models.ads_imported_history import AdsImportedHistory  # noqa: PLC0415
        from ..models.ads_imported_plan import AdsImportedPlan  # noqa: PLC0415

        d = dict(src_dict)
        connection_id = UUID(d.pop("connection_id"))

        state = GetAdsImportedAccountResponse200DataState(d.pop("state"))

        def _parse_read_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                read_at_type_0 = datetime.datetime.fromisoformat(data)

                return read_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        read_at = _parse_read_at(d.pop("read_at"))

        def _parse_import_(data: object) -> AdsImportedAccount | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                import_type_0 = AdsImportedAccount.from_dict(data)

                return import_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsImportedAccount | None, data)

        import_ = _parse_import_(d.pop("import"))

        def _parse_error(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        error = _parse_error(d.pop("error"))

        def _parse_history(data: object) -> AdsImportedHistory | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                history_type_0 = AdsImportedHistory.from_dict(data)

                return history_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsImportedHistory | None, data)

        history = _parse_history(d.pop("history"))

        def _parse_plan(data: object) -> AdsImportedPlan | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                plan_type_0 = AdsImportedPlan.from_dict(data)

                return plan_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsImportedPlan | None, data)

        plan = _parse_plan(d.pop("plan"))

        get_ads_imported_account_response_200_data = cls(
            connection_id=connection_id,
            state=state,
            read_at=read_at,
            import_=import_,
            error=error,
            history=history,
            plan=plan,
        )

        get_ads_imported_account_response_200_data.additional_properties = d
        return get_ads_imported_account_response_200_data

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
