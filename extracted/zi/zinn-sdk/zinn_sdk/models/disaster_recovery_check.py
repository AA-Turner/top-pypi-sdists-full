from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.disaster_recovery_check_detail_code_type_1 import DisasterRecoveryCheckDetailCodeType1
from ..models.disaster_recovery_check_detail_code_type_2_type_1 import DisasterRecoveryCheckDetailCodeType2Type1
from ..models.disaster_recovery_check_detail_code_type_3_type_1 import DisasterRecoveryCheckDetailCodeType3Type1
from ..models.disaster_recovery_check_group import DisasterRecoveryCheckGroup
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.disaster_recovery_check_detail_params_type_0 import DisasterRecoveryCheckDetailParamsType0


T = TypeVar("T", bound="DisasterRecoveryCheck")


@_attrs_define
class DisasterRecoveryCheck:
    """One thing that must be fresh for the platform to be recoverable (`docs/957` §6).

    Attributes:
        key (str): Stable id, e.g. `postgres.base`, `offsite.replica`, `drill.vault-r2`.
        group (DisasterRecoveryCheckGroup):
        max_age_seconds (int): The age bound this check is held to.
        newest_at (datetime.datetime | None): The newest artefact or run behind the check; null when there is none.
        age_seconds (int | None):
        readable (bool): False when the source could not be read. An unreadable check is unhealthy.
        healthy (bool): Readable, within its age bound and, where there is a verdict, passed.
        detail (str): A short
        passed (bool | None | Unset): The run's own verdict (drills, the off-site replica); null when not applicable.
        detail_code (DisasterRecoveryCheckDetailCodeType1 | DisasterRecoveryCheckDetailCodeType2Type1 |
            DisasterRecoveryCheckDetailCodeType3Type1 | None | Unset): The sentence in `detail` as a code, so the console
            says it in the reader's language with `detail_params`. Null when `detail` is a name rather than a sentence (an
            object key, a file name, a drill's own verdict), which is shown as read.
        detail_params (DisasterRecoveryCheckDetailParamsType0 | None | Unset): The values `detail_code` needs, e.g.
            `{covered, total, missing, deleting, not_enrolled}` for `sites_backed_up` or `{error}` for `unreadable`.
        size_bytes (int | None | Unset):
        rto_seconds (int | None | Unset): Drills only - measured recovery time.
        rpo_seconds (int | None | Unset): Drills only - measured data loss.
    """

    key: str
    group: DisasterRecoveryCheckGroup
    max_age_seconds: int
    newest_at: datetime.datetime | None
    age_seconds: int | None
    readable: bool
    healthy: bool
    detail: str
    passed: bool | None | Unset = UNSET
    detail_code: (
        DisasterRecoveryCheckDetailCodeType1
        | DisasterRecoveryCheckDetailCodeType2Type1
        | DisasterRecoveryCheckDetailCodeType3Type1
        | None
        | Unset
    ) = UNSET
    detail_params: DisasterRecoveryCheckDetailParamsType0 | None | Unset = UNSET
    size_bytes: int | None | Unset = UNSET
    rto_seconds: int | None | Unset = UNSET
    rpo_seconds: int | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.disaster_recovery_check_detail_params_type_0 import DisasterRecoveryCheckDetailParamsType0  # noqa: PLC0415

        key = self.key

        group = self.group.value

        max_age_seconds = self.max_age_seconds

        newest_at: None | str
        if isinstance(self.newest_at, datetime.datetime):
            newest_at = self.newest_at.isoformat()
        else:
            newest_at = self.newest_at

        age_seconds: int | None
        age_seconds = self.age_seconds

        readable = self.readable

        healthy = self.healthy

        detail = self.detail

        passed: bool | None | Unset
        if isinstance(self.passed, Unset):
            passed = UNSET
        else:
            passed = self.passed

        detail_code: None | str | Unset
        if isinstance(self.detail_code, Unset):
            detail_code = UNSET
        elif isinstance(self.detail_code, DisasterRecoveryCheckDetailCodeType1):
            detail_code = self.detail_code.value
        elif isinstance(self.detail_code, DisasterRecoveryCheckDetailCodeType2Type1):
            detail_code = self.detail_code.value
        elif isinstance(self.detail_code, DisasterRecoveryCheckDetailCodeType3Type1):
            detail_code = self.detail_code.value
        else:
            detail_code = self.detail_code

        detail_params: dict[str, Any] | None | Unset
        if isinstance(self.detail_params, Unset):
            detail_params = UNSET
        elif isinstance(self.detail_params, DisasterRecoveryCheckDetailParamsType0):
            detail_params = self.detail_params.to_dict()
        else:
            detail_params = self.detail_params

        size_bytes: int | None | Unset
        if isinstance(self.size_bytes, Unset):
            size_bytes = UNSET
        else:
            size_bytes = self.size_bytes

        rto_seconds: int | None | Unset
        if isinstance(self.rto_seconds, Unset):
            rto_seconds = UNSET
        else:
            rto_seconds = self.rto_seconds

        rpo_seconds: int | None | Unset
        if isinstance(self.rpo_seconds, Unset):
            rpo_seconds = UNSET
        else:
            rpo_seconds = self.rpo_seconds

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "group": group,
                "max_age_seconds": max_age_seconds,
                "newest_at": newest_at,
                "age_seconds": age_seconds,
                "readable": readable,
                "healthy": healthy,
                "detail": detail,
            }
        )
        if passed is not UNSET:
            field_dict["passed"] = passed
        if detail_code is not UNSET:
            field_dict["detail_code"] = detail_code
        if detail_params is not UNSET:
            field_dict["detail_params"] = detail_params
        if size_bytes is not UNSET:
            field_dict["size_bytes"] = size_bytes
        if rto_seconds is not UNSET:
            field_dict["rto_seconds"] = rto_seconds
        if rpo_seconds is not UNSET:
            field_dict["rpo_seconds"] = rpo_seconds

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.disaster_recovery_check_detail_params_type_0 import DisasterRecoveryCheckDetailParamsType0  # noqa: PLC0415

        d = dict(src_dict)
        key = d.pop("key")

        group = DisasterRecoveryCheckGroup(d.pop("group"))

        max_age_seconds = d.pop("max_age_seconds")

        def _parse_newest_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                newest_at_type_0 = datetime.datetime.fromisoformat(data)

                return newest_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        newest_at = _parse_newest_at(d.pop("newest_at"))

        def _parse_age_seconds(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        age_seconds = _parse_age_seconds(d.pop("age_seconds"))

        readable = d.pop("readable")

        healthy = d.pop("healthy")

        detail = d.pop("detail")

        def _parse_passed(data: object) -> bool | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(bool | None | Unset, data)

        passed = _parse_passed(d.pop("passed", UNSET))

        def _parse_detail_code(
            data: object,
        ) -> (
            DisasterRecoveryCheckDetailCodeType1
            | DisasterRecoveryCheckDetailCodeType2Type1
            | DisasterRecoveryCheckDetailCodeType3Type1
            | None
            | Unset
        ):
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                detail_code_type_1 = DisasterRecoveryCheckDetailCodeType1(data)

                return detail_code_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                detail_code_type_2_type_1 = DisasterRecoveryCheckDetailCodeType2Type1(data)

                return detail_code_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                detail_code_type_3_type_1 = DisasterRecoveryCheckDetailCodeType3Type1(data)

                return detail_code_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                DisasterRecoveryCheckDetailCodeType1
                | DisasterRecoveryCheckDetailCodeType2Type1
                | DisasterRecoveryCheckDetailCodeType3Type1
                | None
                | Unset,
                data,
            )

        detail_code = _parse_detail_code(d.pop("detail_code", UNSET))

        def _parse_detail_params(data: object) -> DisasterRecoveryCheckDetailParamsType0 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                detail_params_type_0 = DisasterRecoveryCheckDetailParamsType0.from_dict(data)

                return detail_params_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(DisasterRecoveryCheckDetailParamsType0 | None | Unset, data)

        detail_params = _parse_detail_params(d.pop("detail_params", UNSET))

        def _parse_size_bytes(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        size_bytes = _parse_size_bytes(d.pop("size_bytes", UNSET))

        def _parse_rto_seconds(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        rto_seconds = _parse_rto_seconds(d.pop("rto_seconds", UNSET))

        def _parse_rpo_seconds(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        rpo_seconds = _parse_rpo_seconds(d.pop("rpo_seconds", UNSET))

        disaster_recovery_check = cls(
            key=key,
            group=group,
            max_age_seconds=max_age_seconds,
            newest_at=newest_at,
            age_seconds=age_seconds,
            readable=readable,
            healthy=healthy,
            detail=detail,
            passed=passed,
            detail_code=detail_code,
            detail_params=detail_params,
            size_bytes=size_bytes,
            rto_seconds=rto_seconds,
            rpo_seconds=rpo_seconds,
        )

        disaster_recovery_check.additional_properties = d
        return disaster_recovery_check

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
