from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_own_domain_diagnosis_problem import SiteOwnDomainDiagnosisProblem
from ..models.site_own_domain_diagnosis_status import SiteOwnDomainDiagnosisStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_own_domain_diagnosis_expected import SiteOwnDomainDiagnosisExpected
    from ..models.site_own_domain_diagnosis_set import SiteOwnDomainDiagnosisSet


T = TypeVar("T", bound="SiteOwnDomainDiagnosis")


@_attrs_define
class SiteOwnDomainDiagnosis:
    """What is set, what is expected, what is wrong and the exact fix, for a person or an AI. `fix` is plain English for
    the assistant and the support-ticket AI to relay; screens render `problem` through their own catalogue. `registrar`
    and the registry nameservers are filled only by the live check (POST .../check).

        Attributes:
            status (SiteOwnDomainDiagnosisStatus):
            problem (SiteOwnDomainDiagnosisProblem):
            fix (str):
            set_ (SiteOwnDomainDiagnosisSet):
            expected (SiteOwnDomainDiagnosisExpected):
            may_advise_nameservers (bool | None | Unset): The support AI's DNS rule, filled by the live check: true only
                when our zone already serves the site's web and mail records, so naming nameservers cannot take the site or its
                mail offline. null on a GET.
            dns_case (str | Unset): The support AI's DNS case (`dns_truth`); empty on a GET.
            registrar (str | Unset):
            registered_with_us (bool | Unset):
    """

    status: SiteOwnDomainDiagnosisStatus
    problem: SiteOwnDomainDiagnosisProblem
    fix: str
    set_: SiteOwnDomainDiagnosisSet
    expected: SiteOwnDomainDiagnosisExpected
    may_advise_nameservers: bool | None | Unset = UNSET
    dns_case: str | Unset = UNSET
    registrar: str | Unset = UNSET
    registered_with_us: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        status = self.status.value

        problem = self.problem.value

        fix = self.fix

        set_ = self.set_.to_dict()

        expected = self.expected.to_dict()

        may_advise_nameservers: bool | None | Unset
        if isinstance(self.may_advise_nameservers, Unset):
            may_advise_nameservers = UNSET
        else:
            may_advise_nameservers = self.may_advise_nameservers

        dns_case = self.dns_case

        registrar = self.registrar

        registered_with_us = self.registered_with_us

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "status": status,
                "problem": problem,
                "fix": fix,
                "set": set_,
                "expected": expected,
            }
        )
        if may_advise_nameservers is not UNSET:
            field_dict["may_advise_nameservers"] = may_advise_nameservers
        if dns_case is not UNSET:
            field_dict["dns_case"] = dns_case
        if registrar is not UNSET:
            field_dict["registrar"] = registrar
        if registered_with_us is not UNSET:
            field_dict["registered_with_us"] = registered_with_us

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_own_domain_diagnosis_expected import SiteOwnDomainDiagnosisExpected  # noqa: PLC0415
        from ..models.site_own_domain_diagnosis_set import SiteOwnDomainDiagnosisSet  # noqa: PLC0415

        d = dict(src_dict)
        status = SiteOwnDomainDiagnosisStatus(d.pop("status"))

        problem = SiteOwnDomainDiagnosisProblem(d.pop("problem"))

        fix = d.pop("fix")

        set_ = SiteOwnDomainDiagnosisSet.from_dict(d.pop("set"))

        expected = SiteOwnDomainDiagnosisExpected.from_dict(d.pop("expected"))

        def _parse_may_advise_nameservers(data: object) -> bool | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(bool | None | Unset, data)

        may_advise_nameservers = _parse_may_advise_nameservers(d.pop("may_advise_nameservers", UNSET))

        dns_case = d.pop("dns_case", UNSET)

        registrar = d.pop("registrar", UNSET)

        registered_with_us = d.pop("registered_with_us", UNSET)

        site_own_domain_diagnosis = cls(
            status=status,
            problem=problem,
            fix=fix,
            set_=set_,
            expected=expected,
            may_advise_nameservers=may_advise_nameservers,
            dns_case=dns_case,
            registrar=registrar,
            registered_with_us=registered_with_us,
        )

        site_own_domain_diagnosis.additional_properties = d
        return site_own_domain_diagnosis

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
