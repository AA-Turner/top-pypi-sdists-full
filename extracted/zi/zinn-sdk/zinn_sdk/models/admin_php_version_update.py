from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.php_version_status import PhpVersionStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.admin_php_version_line_input import AdminPhpVersionLineInput


T = TypeVar("T", bound="AdminPhpVersionUpdate")


@_attrs_define
class AdminPhpVersionUpdate:
    """Change a version's status and/or its per-line offerings. All fields optional.

    Attributes:
        status (PhpVersionStatus | Unset): A PHP version's support tier — `active` (current, recommended),
            `hardened_legacy` (past upstream EOL but security-patched via CloudLinux alt-php), or `eol` (kept only because a
            grandfathered site still references it).
        product_lines (list[AdminPhpVersionLineInput] | Unset):
        reason (str | Unset): Why. Required (else 409) when the change moves new sites off the policy default on a line:
            it hides or deactivates the newest offered version, or lowers the line's default below it. Recorded in the audit
            row.
        hold (bool | Unset): A temporary hold. Lines hidden or re-offered by this change are announced to nobody (no
            `php_version.deprecated` / `php_version.available` notice), and the audit action is `hosting.php_version.hold`.
            Requires `reason` (else 422). Default: False.
    """

    status: PhpVersionStatus | Unset = UNSET
    product_lines: list[AdminPhpVersionLineInput] | Unset = UNSET
    reason: str | Unset = UNSET
    hold: bool | Unset = False
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        status: str | Unset = UNSET
        if not isinstance(self.status, Unset):
            status = self.status.value

        product_lines: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.product_lines, Unset):
            product_lines = []
            for product_lines_item_data in self.product_lines:
                product_lines_item = product_lines_item_data.to_dict()
                product_lines.append(product_lines_item)

        reason = self.reason

        hold = self.hold

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if status is not UNSET:
            field_dict["status"] = status
        if product_lines is not UNSET:
            field_dict["product_lines"] = product_lines
        if reason is not UNSET:
            field_dict["reason"] = reason
        if hold is not UNSET:
            field_dict["hold"] = hold

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_php_version_line_input import AdminPhpVersionLineInput  # noqa: PLC0415

        d = dict(src_dict)
        _status = d.pop("status", UNSET)
        status: PhpVersionStatus | Unset
        if isinstance(_status, Unset):
            status = UNSET
        else:
            status = PhpVersionStatus(_status)

        _product_lines = d.pop("product_lines", UNSET)
        product_lines: list[AdminPhpVersionLineInput] | Unset = UNSET
        if _product_lines is not UNSET:
            product_lines = []
            for product_lines_item_data in _product_lines:
                product_lines_item = AdminPhpVersionLineInput.from_dict(product_lines_item_data)

                product_lines.append(product_lines_item)

        reason = d.pop("reason", UNSET)

        hold = d.pop("hold", UNSET)

        admin_php_version_update = cls(
            status=status,
            product_lines=product_lines,
            reason=reason,
            hold=hold,
        )

        admin_php_version_update.additional_properties = d
        return admin_php_version_update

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
