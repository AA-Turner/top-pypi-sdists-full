from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.site_permission_failure import SitePermissionFailure


T = TypeVar("T", bound="SitePermissionReport")


@_attrs_define
class SitePermissionReport:
    """The result of the vendor's file-permission check on one site. Produced by `checkSiteFilePermissions`, which **runs**
    the scan rather than reading a cached one.

        Attributes:
            check_id (int | None): The vendor's handle for this check. **Null** when the vendor gave us none, in which case
                there is nothing to apply and `actionable` is false. ⛔ A client never sends it back: `fixSiteFilePermissions`
                re-runs the check itself so a stale handle cannot be replayed against files that have changed since. Example:
                90210.
            public_html_wrong (bool): Whether the document root's own mode is wrong.
            root_wrong (bool): Whether the package root's own mode is wrong.
            failures (list[SitePermissionFailure]): The individual files the check flagged.
            actionable (bool): Whether *Fix these* can do anything: a live check handle **and** something to fix. Its own
                field so the button is not offered against a report that can only be refused.
    """

    check_id: int | None
    public_html_wrong: bool
    root_wrong: bool
    failures: list[SitePermissionFailure]
    actionable: bool

    def to_dict(self) -> dict[str, Any]:
        check_id: int | None
        check_id = self.check_id

        public_html_wrong = self.public_html_wrong

        root_wrong = self.root_wrong

        failures = []
        for failures_item_data in self.failures:
            failures_item = failures_item_data.to_dict()
            failures.append(failures_item)

        actionable = self.actionable

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "check_id": check_id,
                "public_html_wrong": public_html_wrong,
                "root_wrong": root_wrong,
                "failures": failures,
                "actionable": actionable,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_permission_failure import SitePermissionFailure  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_check_id(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        check_id = _parse_check_id(d.pop("check_id"))

        public_html_wrong = d.pop("public_html_wrong")

        root_wrong = d.pop("root_wrong")

        failures = []
        _failures = d.pop("failures")
        for failures_item_data in _failures:
            failures_item = SitePermissionFailure.from_dict(failures_item_data)

            failures.append(failures_item)

        actionable = d.pop("actionable")

        site_permission_report = cls(
            check_id=check_id,
            public_html_wrong=public_html_wrong,
            root_wrong=root_wrong,
            failures=failures,
            actionable=actionable,
        )

        return site_permission_report
