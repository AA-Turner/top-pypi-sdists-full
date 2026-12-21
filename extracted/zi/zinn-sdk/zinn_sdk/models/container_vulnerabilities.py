from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.container_vulnerabilities_counts import ContainerVulnerabilitiesCounts
    from ..models.container_vulnerabilities_findings_item import ContainerVulnerabilitiesFindingsItem
    from ..models.container_vulnerabilities_secrets_item import ContainerVulnerabilitiesSecretsItem


T = TypeVar("T", bound="ContainerVulnerabilities")


@_attrs_define
class ContainerVulnerabilities:
    """
    Attributes:
        scanned (bool): False until a scan of the running image exists.
        image (str): The scanned image reference.
        scanned_at (datetime.datetime | None):
        counts (ContainerVulnerabilitiesCounts):
        findings (list[ContainerVulnerabilitiesFindingsItem]):
        secrets_scanned (bool): False until a secret scan of the running image exists; never "no secrets".
        secrets (list[ContainerVulnerabilitiesSecretsItem]): API keys, tokens and private keys found in the files the
            image ships (for example a key pasted into the browser bundle), worst first. The kind and the file only: the
            matched text is never returned.
    """

    scanned: bool
    image: str
    scanned_at: datetime.datetime | None
    counts: ContainerVulnerabilitiesCounts
    findings: list[ContainerVulnerabilitiesFindingsItem]
    secrets_scanned: bool
    secrets: list[ContainerVulnerabilitiesSecretsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        scanned = self.scanned

        image = self.image

        scanned_at: None | str
        if isinstance(self.scanned_at, datetime.datetime):
            scanned_at = self.scanned_at.isoformat()
        else:
            scanned_at = self.scanned_at

        counts = self.counts.to_dict()

        findings = []
        for findings_item_data in self.findings:
            findings_item = findings_item_data.to_dict()
            findings.append(findings_item)

        secrets_scanned = self.secrets_scanned

        secrets = []
        for secrets_item_data in self.secrets:
            secrets_item = secrets_item_data.to_dict()
            secrets.append(secrets_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "scanned": scanned,
                "image": image,
                "scanned_at": scanned_at,
                "counts": counts,
                "findings": findings,
                "secrets_scanned": secrets_scanned,
                "secrets": secrets,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.container_vulnerabilities_counts import ContainerVulnerabilitiesCounts  # noqa: PLC0415
        from ..models.container_vulnerabilities_findings_item import ContainerVulnerabilitiesFindingsItem  # noqa: PLC0415
        from ..models.container_vulnerabilities_secrets_item import ContainerVulnerabilitiesSecretsItem  # noqa: PLC0415

        d = dict(src_dict)
        scanned = d.pop("scanned")

        image = d.pop("image")

        def _parse_scanned_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                scanned_at_type_0 = datetime.datetime.fromisoformat(data)

                return scanned_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        scanned_at = _parse_scanned_at(d.pop("scanned_at"))

        counts = ContainerVulnerabilitiesCounts.from_dict(d.pop("counts"))

        findings = []
        _findings = d.pop("findings")
        for findings_item_data in _findings:
            findings_item = ContainerVulnerabilitiesFindingsItem.from_dict(findings_item_data)

            findings.append(findings_item)

        secrets_scanned = d.pop("secrets_scanned")

        secrets = []
        _secrets = d.pop("secrets")
        for secrets_item_data in _secrets:
            secrets_item = ContainerVulnerabilitiesSecretsItem.from_dict(secrets_item_data)

            secrets.append(secrets_item)

        container_vulnerabilities = cls(
            scanned=scanned,
            image=image,
            scanned_at=scanned_at,
            counts=counts,
            findings=findings,
            secrets_scanned=secrets_scanned,
            secrets=secrets,
        )

        container_vulnerabilities.additional_properties = d
        return container_vulnerabilities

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
