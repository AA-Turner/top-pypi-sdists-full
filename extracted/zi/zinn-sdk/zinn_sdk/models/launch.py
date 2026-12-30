from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.launch_facts_state import LaunchFactsState
from ..models.launch_owned_by import LaunchOwnedBy
from ..models.launch_reason_code import LaunchReasonCode
from ..models.launch_state import LaunchState
from ..models.launch_withdraw_effect import LaunchWithdrawEffect

if TYPE_CHECKING:
    from ..models.launch_facts import LaunchFacts
    from ..models.launch_placement import LaunchPlacement
    from ..models.launch_reason_params import LaunchReasonParams


T = TypeVar("T", bound="Launch")


@_attrs_define
class Launch:
    """
    Attributes:
        id (UUID):
        site_id (None | UUID):
        app_id (None | UUID):
        domain (str):
        language (str):
        state (LaunchState):
        facts_state (LaunchFactsState):
        facts (LaunchFacts):
        missing_facts (list[str]):
        reason_code (LaunchReasonCode): Why not, or empty.
        reason_params (LaunchReasonParams):
        can_retry (bool):
        retry_after (datetime.datetime | None):
        withdraw_effect (LaunchWithdrawEffect): What a withdrawal costs right now. `free` = nothing; `counts` = one
            refusal, a new try is open at once; `counts_and_waits` = one refusal and 7 days; `not_possible` = no button.
        created_at (datetime.datetime):
        agreed_at (datetime.datetime | None):
        owned_by (LaunchOwnedBy):
        client_agreed_at (datetime.datetime | None):
        decided_at (datetime.datetime | None):
        placements (list[LaunchPlacement]):
    """

    id: UUID
    site_id: None | UUID
    app_id: None | UUID
    domain: str
    language: str
    state: LaunchState
    facts_state: LaunchFactsState
    facts: LaunchFacts
    missing_facts: list[str]
    reason_code: LaunchReasonCode
    reason_params: LaunchReasonParams
    can_retry: bool
    retry_after: datetime.datetime | None
    withdraw_effect: LaunchWithdrawEffect
    created_at: datetime.datetime
    agreed_at: datetime.datetime | None
    owned_by: LaunchOwnedBy
    client_agreed_at: datetime.datetime | None
    decided_at: datetime.datetime | None
    placements: list[LaunchPlacement]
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

        domain = self.domain

        language = self.language

        state = self.state.value

        facts_state = self.facts_state.value

        facts = self.facts.to_dict()

        missing_facts = self.missing_facts

        reason_code = self.reason_code.value

        reason_params = self.reason_params.to_dict()

        can_retry = self.can_retry

        retry_after: None | str
        if isinstance(self.retry_after, datetime.datetime):
            retry_after = self.retry_after.isoformat()
        else:
            retry_after = self.retry_after

        withdraw_effect = self.withdraw_effect.value

        created_at = self.created_at.isoformat()

        agreed_at: None | str
        if isinstance(self.agreed_at, datetime.datetime):
            agreed_at = self.agreed_at.isoformat()
        else:
            agreed_at = self.agreed_at

        owned_by = self.owned_by.value

        client_agreed_at: None | str
        if isinstance(self.client_agreed_at, datetime.datetime):
            client_agreed_at = self.client_agreed_at.isoformat()
        else:
            client_agreed_at = self.client_agreed_at

        decided_at: None | str
        if isinstance(self.decided_at, datetime.datetime):
            decided_at = self.decided_at.isoformat()
        else:
            decided_at = self.decided_at

        placements = []
        for placements_item_data in self.placements:
            placements_item = placements_item_data.to_dict()
            placements.append(placements_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "site_id": site_id,
                "app_id": app_id,
                "domain": domain,
                "language": language,
                "state": state,
                "facts_state": facts_state,
                "facts": facts,
                "missing_facts": missing_facts,
                "reason_code": reason_code,
                "reason_params": reason_params,
                "can_retry": can_retry,
                "retry_after": retry_after,
                "withdraw_effect": withdraw_effect,
                "created_at": created_at,
                "agreed_at": agreed_at,
                "owned_by": owned_by,
                "client_agreed_at": client_agreed_at,
                "decided_at": decided_at,
                "placements": placements,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.launch_facts import LaunchFacts  # noqa: PLC0415
        from ..models.launch_placement import LaunchPlacement  # noqa: PLC0415
        from ..models.launch_reason_params import LaunchReasonParams  # noqa: PLC0415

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

        domain = d.pop("domain")

        language = d.pop("language")

        state = LaunchState(d.pop("state"))

        facts_state = LaunchFactsState(d.pop("facts_state"))

        facts = LaunchFacts.from_dict(d.pop("facts"))

        missing_facts = cast(list[str], d.pop("missing_facts"))

        reason_code = LaunchReasonCode(d.pop("reason_code"))

        reason_params = LaunchReasonParams.from_dict(d.pop("reason_params"))

        can_retry = d.pop("can_retry")

        def _parse_retry_after(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                retry_after_type_0 = datetime.datetime.fromisoformat(data)

                return retry_after_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        retry_after = _parse_retry_after(d.pop("retry_after"))

        withdraw_effect = LaunchWithdrawEffect(d.pop("withdraw_effect"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_agreed_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                agreed_at_type_0 = datetime.datetime.fromisoformat(data)

                return agreed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        agreed_at = _parse_agreed_at(d.pop("agreed_at"))

        owned_by = LaunchOwnedBy(d.pop("owned_by"))

        def _parse_client_agreed_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                client_agreed_at_type_0 = datetime.datetime.fromisoformat(data)

                return client_agreed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        client_agreed_at = _parse_client_agreed_at(d.pop("client_agreed_at"))

        def _parse_decided_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                decided_at_type_0 = datetime.datetime.fromisoformat(data)

                return decided_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        decided_at = _parse_decided_at(d.pop("decided_at"))

        placements = []
        _placements = d.pop("placements")
        for placements_item_data in _placements:
            placements_item = LaunchPlacement.from_dict(placements_item_data)

            placements.append(placements_item)

        launch = cls(
            id=id,
            site_id=site_id,
            app_id=app_id,
            domain=domain,
            language=language,
            state=state,
            facts_state=facts_state,
            facts=facts,
            missing_facts=missing_facts,
            reason_code=reason_code,
            reason_params=reason_params,
            can_retry=can_retry,
            retry_after=retry_after,
            withdraw_effect=withdraw_effect,
            created_at=created_at,
            agreed_at=agreed_at,
            owned_by=owned_by,
            client_agreed_at=client_agreed_at,
            decided_at=decided_at,
            placements=placements,
        )

        launch.additional_properties = d
        return launch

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
