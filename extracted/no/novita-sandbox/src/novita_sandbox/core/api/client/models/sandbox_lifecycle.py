from collections.abc import Mapping
from typing import (
    Any,
    TypeVar,
    Union,
)

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.sandbox_on_timeout import SandboxOnTimeout
from ..types import UNSET, Unset

T = TypeVar("T", bound="SandboxLifecycle")


@_attrs_define
class SandboxLifecycle:
    """Sandbox lifecycle policy returned by sandbox info.

    Attributes:
        auto_resume (bool): Whether the sandbox can auto-resume.
        on_timeout (SandboxOnTimeout): Action taken when the sandbox times out.
        idle_timeout (Union[Unset, int]): Idle timeout in seconds for a sandbox.
        long_running (Union[Unset, bool]): Whether the sandbox runs beyond the normal tier timeout.
        timeout (Union[Unset, int]): Configured sandbox timeout in seconds, when reported.
    """

    auto_resume: bool
    on_timeout: SandboxOnTimeout
    idle_timeout: Union[Unset, int] = UNSET
    long_running: Union[Unset, bool] = UNSET
    timeout: Union[Unset, int] = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        auto_resume = self.auto_resume

        on_timeout = self.on_timeout.value

        idle_timeout = self.idle_timeout

        long_running = self.long_running

        timeout = self.timeout

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "autoResume": auto_resume,
                "onTimeout": on_timeout,
            }
        )
        if idle_timeout is not UNSET:
            field_dict["idleTimeout"] = idle_timeout
        if long_running is not UNSET:
            field_dict["longRunning"] = long_running
        if timeout is not UNSET:
            field_dict["timeout"] = timeout

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        auto_resume = d.pop("autoResume")

        on_timeout = SandboxOnTimeout(d.pop("onTimeout"))

        idle_timeout = d.pop("idleTimeout", UNSET)

        long_running = d.pop("longRunning", UNSET)

        timeout = d.pop("timeout", UNSET)

        sandbox_lifecycle = cls(
            auto_resume=auto_resume,
            on_timeout=on_timeout,
            idle_timeout=idle_timeout,
            long_running=long_running,
            timeout=timeout,
        )

        sandbox_lifecycle.additional_properties = d
        return sandbox_lifecycle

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
