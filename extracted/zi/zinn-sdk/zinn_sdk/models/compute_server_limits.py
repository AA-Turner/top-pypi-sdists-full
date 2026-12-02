from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="ComputeServerLimits")


@_attrs_define
class ComputeServerLimits:
    """What a machine may HOLD — ceilings, not measurements.

    ⭐ Separate from `ComputeServerHealth` on purpose. Health answers "how hard is it working now" and is never cached; a
    limit answers "what did you sell me" and changes only when the contract does.

    ⛔ **Three states on one integer, and a client must render all three.** `null` the provider did not say, `-1`
    **unlimited**, `>= 0` a real count. The platform's one genuinely uncapped compute quantity lives here: the resold
    range answers `"INF"` for the number of websites a machine may hold, and until this schema existed that fact was
    written only in a code comment and reachable by no screen at all.

        Attributes:
            packages (int | None): How many hosting packages (websites) may live on the machine. `null` not stated, `-1`
                unlimited, otherwise the count.
    """

    packages: int | None

    def to_dict(self) -> dict[str, Any]:
        packages: int | None
        packages = self.packages

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "packages": packages,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_packages(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        packages = _parse_packages(d.pop("packages"))

        compute_server_limits = cls(
            packages=packages,
        )

        return compute_server_limits
