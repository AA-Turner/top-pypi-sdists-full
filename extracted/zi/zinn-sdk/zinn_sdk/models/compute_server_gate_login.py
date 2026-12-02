from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.compute_server_gate_login_state import ComputeServerGateLoginState

T = TypeVar("T", bound="ComputeServerGateLogin")


@_attrs_define
class ComputeServerGateLogin:
    """A managed server's monitoring login (P3-004). Never carries a password.

    Attributes:
        state (ComputeServerGateLoginState):
        rotating_since (datetime.datetime | None): When the rotate in progress started; null when none is.
        reenrol_required_since (datetime.datetime | None): When the rotate expired and the server was marked for a re-
            enrol.
    """

    state: ComputeServerGateLoginState
    rotating_since: datetime.datetime | None
    reenrol_required_since: datetime.datetime | None

    def to_dict(self) -> dict[str, Any]:
        state = self.state.value

        rotating_since: None | str
        if isinstance(self.rotating_since, datetime.datetime):
            rotating_since = self.rotating_since.isoformat()
        else:
            rotating_since = self.rotating_since

        reenrol_required_since: None | str
        if isinstance(self.reenrol_required_since, datetime.datetime):
            reenrol_required_since = self.reenrol_required_since.isoformat()
        else:
            reenrol_required_since = self.reenrol_required_since

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "state": state,
                "rotating_since": rotating_since,
                "reenrol_required_since": reenrol_required_since,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        state = ComputeServerGateLoginState(d.pop("state"))

        def _parse_rotating_since(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                rotating_since_type_0 = datetime.datetime.fromisoformat(data)

                return rotating_since_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        rotating_since = _parse_rotating_since(d.pop("rotating_since"))

        def _parse_reenrol_required_since(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reenrol_required_since_type_0 = datetime.datetime.fromisoformat(data)

                return reenrol_required_since_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        reenrol_required_since = _parse_reenrol_required_since(d.pop("reenrol_required_since"))

        compute_server_gate_login = cls(
            state=state,
            rotating_since=rotating_since,
            reenrol_required_since=reenrol_required_since,
        )

        return compute_server_gate_login
