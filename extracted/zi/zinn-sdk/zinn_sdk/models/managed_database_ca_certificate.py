from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.managed_database_ca_certificate_server_ca import ManagedDatabaseCaCertificateServerCa

T = TypeVar("T", bound="ManagedDatabaseCaCertificate")


@_attrs_define
class ManagedDatabaseCaCertificate:
    """The root CA that verifies a managed database's server certificate. Public (a CA certificate is not a secret); save
    `pem` as `filename` and pass it as `sslrootcert` (PostgreSQL) with `sslmode=verify-full`. One root serves every Zinn
    Digital® managed database, so the same file works for all of a customer's databases.

        Attributes:
            database_id (UUID):
            server_ca (ManagedDatabaseCaCertificateServerCa):
            verify_full_ready (bool): True when this server already presents a certificate signed by this CA. False for a
                server still on the operator's certificate (built before 2026-11-27) until it is moved over.
            filename (str):  Example: zinn-managed-db-ca.crt.
            pem (str): The CA certificate, PEM-encoded.
            subject (str):
            fingerprint_sha256 (str): SHA-256 fingerprint of the DER certificate, colon-separated hex.
            not_after (datetime.datetime):
    """

    database_id: UUID
    server_ca: ManagedDatabaseCaCertificateServerCa
    verify_full_ready: bool
    filename: str
    pem: str
    subject: str
    fingerprint_sha256: str
    not_after: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        database_id = str(self.database_id)

        server_ca = self.server_ca.value

        verify_full_ready = self.verify_full_ready

        filename = self.filename

        pem = self.pem

        subject = self.subject

        fingerprint_sha256 = self.fingerprint_sha256

        not_after = self.not_after.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "database_id": database_id,
                "server_ca": server_ca,
                "verify_full_ready": verify_full_ready,
                "filename": filename,
                "pem": pem,
                "subject": subject,
                "fingerprint_sha256": fingerprint_sha256,
                "not_after": not_after,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        database_id = UUID(d.pop("database_id"))

        server_ca = ManagedDatabaseCaCertificateServerCa(d.pop("server_ca"))

        verify_full_ready = d.pop("verify_full_ready")

        filename = d.pop("filename")

        pem = d.pop("pem")

        subject = d.pop("subject")

        fingerprint_sha256 = d.pop("fingerprint_sha256")

        not_after = datetime.datetime.fromisoformat(d.pop("not_after"))

        managed_database_ca_certificate = cls(
            database_id=database_id,
            server_ca=server_ca,
            verify_full_ready=verify_full_ready,
            filename=filename,
            pem=pem,
            subject=subject,
            fingerprint_sha256=fingerprint_sha256,
            not_after=not_after,
        )

        managed_database_ca_certificate.additional_properties = d
        return managed_database_ca_certificate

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
