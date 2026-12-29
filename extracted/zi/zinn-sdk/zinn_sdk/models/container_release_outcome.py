from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.container_release_outcome_cause import ContainerReleaseOutcomeCause
from ..models.container_release_outcome_outcome import ContainerReleaseOutcomeOutcome
from ..models.container_release_outcome_status import ContainerReleaseOutcomeStatus

if TYPE_CHECKING:
    from ..models.container_release_outcome_crash_type_0 import ContainerReleaseOutcomeCrashType0
    from ..models.container_release_outcome_fix_item import ContainerReleaseOutcomeFixItem
    from ..models.container_release_outcome_pods_item import ContainerReleaseOutcomePodsItem


T = TypeVar("T", bound="ContainerReleaseOutcome")


@_attrs_define
class ContainerReleaseOutcome:
    """
    Attributes:
        release (int):
        status (ContainerReleaseOutcomeStatus):
        outcome (ContainerReleaseOutcomeOutcome): `started` (it went live), `starting` (not up yet, nothing wrong seen),
            `died` (it did not come up, or it stopped after it was live), `replaced` (a newer release took over before this
            one ran), `unknown` (the pods could not be read just now).
        final (bool): False while the answer can still change; a `died` that is not final is being tried again.
        detail (str): What the release record says.
        crash (ContainerReleaseOutcomeCrashType0 | None): How the app's process ended, or why it is not up yet.
        cause (ContainerReleaseOutcomeCause): The cause code; empty when it cannot be named.
        subject (str): The file, variable or port the cause names.
        fix (list[ContainerReleaseOutcomeFixItem]): The steps that repair it, in order.
        pods (list[ContainerReleaseOutcomePodsItem]): This release's own pods. Empty once it started, or when none
            exists any more.
        pods_read (bool): False when the pods could not be read; `pods` is then empty for that reason.
        serving_release (int | None): The release visitors reach now.
        app_status (str):
        retry_after_seconds (int | None): When to ask again; null once the answer is final.
    """

    release: int
    status: ContainerReleaseOutcomeStatus
    outcome: ContainerReleaseOutcomeOutcome
    final: bool
    detail: str
    crash: ContainerReleaseOutcomeCrashType0 | None
    cause: ContainerReleaseOutcomeCause
    subject: str
    fix: list[ContainerReleaseOutcomeFixItem]
    pods: list[ContainerReleaseOutcomePodsItem]
    pods_read: bool
    serving_release: int | None
    app_status: str
    retry_after_seconds: int | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.container_release_outcome_crash_type_0 import ContainerReleaseOutcomeCrashType0  # noqa: PLC0415

        release = self.release

        status = self.status.value

        outcome = self.outcome.value

        final = self.final

        detail = self.detail

        crash: dict[str, Any] | None
        if isinstance(self.crash, ContainerReleaseOutcomeCrashType0):
            crash = self.crash.to_dict()
        else:
            crash = self.crash

        cause = self.cause.value

        subject = self.subject

        fix = []
        for fix_item_data in self.fix:
            fix_item = fix_item_data.to_dict()
            fix.append(fix_item)

        pods = []
        for pods_item_data in self.pods:
            pods_item = pods_item_data.to_dict()
            pods.append(pods_item)

        pods_read = self.pods_read

        serving_release: int | None
        serving_release = self.serving_release

        app_status = self.app_status

        retry_after_seconds: int | None
        retry_after_seconds = self.retry_after_seconds

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "release": release,
                "status": status,
                "outcome": outcome,
                "final": final,
                "detail": detail,
                "crash": crash,
                "cause": cause,
                "subject": subject,
                "fix": fix,
                "pods": pods,
                "pods_read": pods_read,
                "serving_release": serving_release,
                "app_status": app_status,
                "retry_after_seconds": retry_after_seconds,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.container_release_outcome_crash_type_0 import ContainerReleaseOutcomeCrashType0  # noqa: PLC0415
        from ..models.container_release_outcome_fix_item import ContainerReleaseOutcomeFixItem  # noqa: PLC0415
        from ..models.container_release_outcome_pods_item import ContainerReleaseOutcomePodsItem  # noqa: PLC0415

        d = dict(src_dict)
        release = d.pop("release")

        status = ContainerReleaseOutcomeStatus(d.pop("status"))

        outcome = ContainerReleaseOutcomeOutcome(d.pop("outcome"))

        final = d.pop("final")

        detail = d.pop("detail")

        def _parse_crash(data: object) -> ContainerReleaseOutcomeCrashType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                crash_type_0 = ContainerReleaseOutcomeCrashType0.from_dict(data)

                return crash_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ContainerReleaseOutcomeCrashType0 | None, data)

        crash = _parse_crash(d.pop("crash"))

        cause = ContainerReleaseOutcomeCause(d.pop("cause"))

        subject = d.pop("subject")

        fix = []
        _fix = d.pop("fix")
        for fix_item_data in _fix:
            fix_item = ContainerReleaseOutcomeFixItem.from_dict(fix_item_data)

            fix.append(fix_item)

        pods = []
        _pods = d.pop("pods")
        for pods_item_data in _pods:
            pods_item = ContainerReleaseOutcomePodsItem.from_dict(pods_item_data)

            pods.append(pods_item)

        pods_read = d.pop("pods_read")

        def _parse_serving_release(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        serving_release = _parse_serving_release(d.pop("serving_release"))

        app_status = d.pop("app_status")

        def _parse_retry_after_seconds(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        retry_after_seconds = _parse_retry_after_seconds(d.pop("retry_after_seconds"))

        container_release_outcome = cls(
            release=release,
            status=status,
            outcome=outcome,
            final=final,
            detail=detail,
            crash=crash,
            cause=cause,
            subject=subject,
            fix=fix,
            pods=pods,
            pods_read=pods_read,
            serving_release=serving_release,
            app_status=app_status,
            retry_after_seconds=retry_after_seconds,
        )

        container_release_outcome.additional_properties = d
        return container_release_outcome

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
