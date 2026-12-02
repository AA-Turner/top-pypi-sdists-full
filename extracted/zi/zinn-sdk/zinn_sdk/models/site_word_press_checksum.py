from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="SiteWordPressChecksum")


@_attrs_define
class SiteWordPressChecksum:
    """Which of a site's WordPress core files differ from the checksums WordPress.org publishes. A modified core file is
    the classic signature of a compromise.

        Attributes:
            ok (bool): Whether nothing differs.
            files (list[str]): The core files that differ, by path. Empty when `ok` is true. Read from the vendor's path-
                keyed map, so a file is named rather than merely counted. Example: ['wp-includes/load.php'].
    """

    ok: bool
    files: list[str]

    def to_dict(self) -> dict[str, Any]:
        ok = self.ok

        files = self.files

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "ok": ok,
                "files": files,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        ok = d.pop("ok")

        files = cast(list[str], d.pop("files"))

        site_word_press_checksum = cls(
            ok=ok,
            files=files,
        )

        return site_word_press_checksum
