from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.container_logs_part_type_1 import ContainerLogsPartType1
from ..models.container_logs_part_type_2_type_1 import ContainerLogsPartType2Type1
from ..models.container_logs_part_type_3_type_1 import ContainerLogsPartType3Type1
from ..models.container_logs_source import ContainerLogsSource
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.container_logs_cause import ContainerLogsCause
    from ..models.container_logs_filter_type_0 import ContainerLogsFilterType0
    from ..models.container_logs_pods_item import ContainerLogsPodsItem


T = TypeVar("T", bound="ContainerLogs")


@_attrs_define
class ContainerLogs:
    """
    Attributes:
        lines (int): The lines read per pod after clamping.
        cause (ContainerLogsCause): The common failure the app's own output names, read from the first pod whose output
            matches; when none does and the last crash is a failed health check, why nothing answered it (`slow_start`,
            `wrong_port`, `binds_localhost`, `health_check_failing`). `cause` is empty when none matches: the dashboard then
            offers a support ticket, never a guess.
        previous (bool): True when this is each pod's last crashed run.
        pods (list[ContainerLogsPodsItem]):
        filter_ (ContainerLogsFilterType0 | None | Unset): Null unless `q`, `errors`, `since` or `until` was given.
        source (ContainerLogsSource | Unset): Read from the running pods now, or kept from release `release`.
        release (int | Unset): Only with `source` `kept`.
        part (ContainerLogsPartType1 | ContainerLogsPartType2Type1 | ContainerLogsPartType3Type1 | None | Unset): Only
            with `source` `kept`; null when nothing was kept.
        kept_at (datetime.datetime | None | Unset): When the output was kept.
        since_seconds (int | None | Unset): The window read after clamping (1..3600), or null when the whole tail was
            read.
    """

    lines: int
    cause: ContainerLogsCause
    previous: bool
    pods: list[ContainerLogsPodsItem]
    filter_: ContainerLogsFilterType0 | None | Unset = UNSET
    source: ContainerLogsSource | Unset = UNSET
    release: int | Unset = UNSET
    part: ContainerLogsPartType1 | ContainerLogsPartType2Type1 | ContainerLogsPartType3Type1 | None | Unset = UNSET
    kept_at: datetime.datetime | None | Unset = UNSET
    since_seconds: int | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.container_logs_filter_type_0 import ContainerLogsFilterType0  # noqa: PLC0415

        lines = self.lines

        cause = self.cause.to_dict()

        previous = self.previous

        pods = []
        for pods_item_data in self.pods:
            pods_item = pods_item_data.to_dict()
            pods.append(pods_item)

        filter_: dict[str, Any] | None | Unset
        if isinstance(self.filter_, Unset):
            filter_ = UNSET
        elif isinstance(self.filter_, ContainerLogsFilterType0):
            filter_ = self.filter_.to_dict()
        else:
            filter_ = self.filter_

        source: str | Unset = UNSET
        if not isinstance(self.source, Unset):
            source = self.source.value

        release = self.release

        part: None | str | Unset
        if isinstance(self.part, Unset):
            part = UNSET
        elif isinstance(self.part, ContainerLogsPartType1):
            part = self.part.value
        elif isinstance(self.part, ContainerLogsPartType2Type1):
            part = self.part.value
        elif isinstance(self.part, ContainerLogsPartType3Type1):
            part = self.part.value
        else:
            part = self.part

        kept_at: None | str | Unset
        if isinstance(self.kept_at, Unset):
            kept_at = UNSET
        elif isinstance(self.kept_at, datetime.datetime):
            kept_at = self.kept_at.isoformat()
        else:
            kept_at = self.kept_at

        since_seconds: int | None | Unset
        if isinstance(self.since_seconds, Unset):
            since_seconds = UNSET
        else:
            since_seconds = self.since_seconds

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "lines": lines,
                "cause": cause,
                "previous": previous,
                "pods": pods,
            }
        )
        if filter_ is not UNSET:
            field_dict["filter"] = filter_
        if source is not UNSET:
            field_dict["source"] = source
        if release is not UNSET:
            field_dict["release"] = release
        if part is not UNSET:
            field_dict["part"] = part
        if kept_at is not UNSET:
            field_dict["kept_at"] = kept_at
        if since_seconds is not UNSET:
            field_dict["since_seconds"] = since_seconds

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.container_logs_cause import ContainerLogsCause  # noqa: PLC0415
        from ..models.container_logs_filter_type_0 import ContainerLogsFilterType0  # noqa: PLC0415
        from ..models.container_logs_pods_item import ContainerLogsPodsItem  # noqa: PLC0415

        d = dict(src_dict)
        lines = d.pop("lines")

        cause = ContainerLogsCause.from_dict(d.pop("cause"))

        previous = d.pop("previous")

        pods = []
        _pods = d.pop("pods")
        for pods_item_data in _pods:
            pods_item = ContainerLogsPodsItem.from_dict(pods_item_data)

            pods.append(pods_item)

        def _parse_filter_(data: object) -> ContainerLogsFilterType0 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                filter_type_0 = ContainerLogsFilterType0.from_dict(data)

                return filter_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ContainerLogsFilterType0 | None | Unset, data)

        filter_ = _parse_filter_(d.pop("filter", UNSET))

        _source = d.pop("source", UNSET)
        source: ContainerLogsSource | Unset
        if isinstance(_source, Unset):
            source = UNSET
        else:
            source = ContainerLogsSource(_source)

        release = d.pop("release", UNSET)

        def _parse_part(
            data: object,
        ) -> ContainerLogsPartType1 | ContainerLogsPartType2Type1 | ContainerLogsPartType3Type1 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                part_type_1 = ContainerLogsPartType1(data)

                return part_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                part_type_2_type_1 = ContainerLogsPartType2Type1(data)

                return part_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                part_type_3_type_1 = ContainerLogsPartType3Type1(data)

                return part_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                ContainerLogsPartType1 | ContainerLogsPartType2Type1 | ContainerLogsPartType3Type1 | None | Unset, data
            )

        part = _parse_part(d.pop("part", UNSET))

        def _parse_kept_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                kept_at_type_0 = datetime.datetime.fromisoformat(data)

                return kept_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        kept_at = _parse_kept_at(d.pop("kept_at", UNSET))

        def _parse_since_seconds(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        since_seconds = _parse_since_seconds(d.pop("since_seconds", UNSET))

        container_logs = cls(
            lines=lines,
            cause=cause,
            previous=previous,
            pods=pods,
            filter_=filter_,
            source=source,
            release=release,
            part=part,
            kept_at=kept_at,
            since_seconds=since_seconds,
        )

        container_logs.additional_properties = d
        return container_logs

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
