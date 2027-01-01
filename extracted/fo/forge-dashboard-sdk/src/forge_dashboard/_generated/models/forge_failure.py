from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..models.forge_failure_fault import ForgeFailureFault
from ..models.forge_failure_path import ForgeFailurePath
from ..models.forge_failure_request import ForgeFailureRequest
from ..types import UNSET, Unset
from typing import cast
import datetime






T = TypeVar("T", bound="ForgeFailure")



@_attrs_define
class ForgeFailure:
    """ The facts about a forge's last failed or missed refresh. What kind of error it was is ForgeHealth.errorKind, once
    the forge is shown as down.

        Attributes:
            path (ForgeFailurePath): "error": the read ended in a failure. "deadline": the forge had
                not answered within the scheduled deadline of three minutes and the
                read was given up. "skipped": an earlier read was still running past
                that deadline, so the forge was not asked.
            at (datetime.datetime): When that failure or miss was recorded.
            consecutive (int): How many refreshes in a row have failed or missed, this one included. It starts again after a
                full read that answers. A restart or a change of settings rebuilds the aggregator, which clears both the count
                and `failure` until the next failed refresh.
            request (ForgeFailureRequest): What was being asked. "listing": which repositories the forge has.
                "querying": the repositories themselves. "refresh": the whole
                refresh, when no single request is known, which is always so for
                a "deadline" or a "skipped" pass.
            last_read_at (datetime.datetime | Unset): About when the forge's rows were last read before this failure, worked
                out as `staleSince` is, with the same limits. Omitted for a forge never read.
            fault (ForgeFailureFault | Unset): For a request that got no response, how it came to none: "timeout"
                (no answer in time), "dns" (the name did not resolve), "refused"
                (nothing listening), "reset" (the connection was dropped), "tls"
                (the secure handshake failed) or "resources" (this host ran out of
                file handles, memory, buffers or local ports). Omitted when the
                forge answered, when the failure is a "deadline" or a "skipped"
                pass, and when none of these can be told. It is a class read from
                the transport error, never the error's text, so it carries no
                address or URL.
     """

    path: ForgeFailurePath
    at: datetime.datetime
    consecutive: int
    request: ForgeFailureRequest
    last_read_at: datetime.datetime | Unset = UNSET
    fault: ForgeFailureFault | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        path = self.path.value

        at = self.at.isoformat()

        consecutive = self.consecutive

        request = self.request.value

        last_read_at: str | Unset = UNSET
        if not isinstance(self.last_read_at, Unset):
            last_read_at = self.last_read_at.isoformat()

        fault: str | Unset = UNSET
        if not isinstance(self.fault, Unset):
            fault = self.fault.value



        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "path": path,
            "at": at,
            "consecutive": consecutive,
            "request": request,
        })
        if last_read_at is not UNSET:
            field_dict["lastReadAt"] = last_read_at
        if fault is not UNSET:
            field_dict["fault"] = fault

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        path = ForgeFailurePath(d.pop("path"))




        at = datetime.datetime.fromisoformat(d.pop("at"))




        consecutive = d.pop("consecutive")

        request = ForgeFailureRequest(d.pop("request"))




        _last_read_at = d.pop("lastReadAt", UNSET)
        last_read_at: datetime.datetime | Unset
        if isinstance(_last_read_at,  Unset):
            last_read_at = UNSET
        else:
            last_read_at = datetime.datetime.fromisoformat(_last_read_at)




        _fault = d.pop("fault", UNSET)
        fault: ForgeFailureFault | Unset
        if isinstance(_fault,  Unset):
            fault = UNSET
        else:
            fault = ForgeFailureFault(_fault)




        forge_failure = cls(
            path=path,
            at=at,
            consecutive=consecutive,
            request=request,
            last_read_at=last_read_at,
            fault=fault,
        )


        forge_failure.additional_properties = d
        return forge_failure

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
