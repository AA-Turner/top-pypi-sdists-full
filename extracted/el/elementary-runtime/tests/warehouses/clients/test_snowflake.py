from __future__ import annotations

import base64
import dataclasses
from datetime import timedelta

import pytest
import sqlalchemy.exc

from elementary_runtime.warehouses import (
    SnowflakeClient,
    SnowflakeConnectionParams,
    SQLAlchemyWarehouseClient,
    WarehouseAuthenticationError,
    WarehouseConnectivityError,
    WarehousePermissionError,
    WarehouseQueryTimeoutError,
)
from elementary_runtime.warehouses.clients.snowflake import normalize_account_name

from ._support import DriverError, timeout_sql


def snowflake_client() -> SnowflakeClient:
    return SnowflakeClient(
        SnowflakeConnectionParams(
            account="ab12345", user="u", warehouse="WH", database="DB", password="pw"
        )
    )


class TestConnectionParams:
    def test_password_is_absent_from_repr(self) -> None:
        params = SnowflakeConnectionParams(
            account="ab12345",
            user="u",
            warehouse="WH",
            database="DB",
            password="super-secret",
        )

        assert "super-secret" not in repr(params)

    def test_private_key_and_passphrase_are_absent_from_repr(self) -> None:
        params = SnowflakeConnectionParams(
            account="ab12345",
            user="u",
            warehouse="WH",
            database="DB",
            private_key="-----BEGIN PRIVATE KEY-----abc",
            private_key_passphrase="unlock-me",
        )

        rendered = repr(params)

        assert "BEGIN PRIVATE KEY" not in rendered
        assert "unlock-me" not in rendered

    def test_rejects_password_and_private_key_together(self) -> None:
        with pytest.raises(ValueError, match="not both"):
            SnowflakeConnectionParams(
                account="ab12345",
                user="u",
                warehouse="WH",
                database="DB",
                password="pw",
                private_key="pk",
            )

    def test_requires_one_authentication_method(self) -> None:
        with pytest.raises(ValueError, match="requires a password or a private key"):
            SnowflakeConnectionParams(
                account="ab12345", user="u", warehouse="WH", database="DB"
            )

    def test_is_immutable(self) -> None:
        params = SnowflakeConnectionParams(
            account="ab12345", user="u", warehouse="WH", database="DB", password="pw"
        )

        with pytest.raises(dataclasses.FrozenInstanceError):
            params.account = "other"  # type: ignore[misc]

    def test_exposes_database_and_schema(self) -> None:
        params = SnowflakeConnectionParams(
            account="ab12345",
            user="u",
            warehouse="WH",
            database="ANALYTICS",
            db_schema="PUBLIC",
            password="pw",
        )

        assert params.database_name == "ANALYTICS"
        assert params.schema_name == "PUBLIC"

    def test_schema_is_optional(self) -> None:
        params = SnowflakeConnectionParams(
            account="ab12345", user="u", warehouse="WH", database="DB", password="pw"
        )

        assert params.schema_name is None


class TestAccountNormalization:
    def test_plain_account_is_unchanged(self) -> None:
        assert normalize_account_name("ab12345.eu-central-1") == "ab12345.eu-central-1"

    def test_host_suffix_is_stripped(self) -> None:
        assert (
            normalize_account_name("ab12345.eu-central-1.snowflakecomputing.com")
            == "ab12345.eu-central-1"
        )

    def test_private_link_suffix_is_stripped(self) -> None:
        assert (
            normalize_account_name("ab12345.eu-central-1.privatelink")
            == "ab12345.eu-central-1"
        )

    def test_both_suffixes_are_stripped(self) -> None:
        assert (
            normalize_account_name(
                "ab12345.eu-central-1.privatelink.snowflakecomputing.com"
            )
            == "ab12345.eu-central-1"
        )


class TestPrivateKey:
    def generate_key_pem(self, passphrase: bytes | None = None) -> str:
        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.primitives.asymmetric import rsa

        key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        encryption: serialization.KeySerializationEncryption = (
            serialization.BestAvailableEncryption(passphrase)
            if passphrase
            else serialization.NoEncryption()
        )
        pem: bytes = key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=encryption,
        )
        return pem.decode()

    def client_for(
        self, private_key: str, passphrase: str | None = None
    ) -> SnowflakeClient:
        return SnowflakeClient(
            SnowflakeConnectionParams(
                account="ab12345",
                user="u",
                warehouse="WH",
                database="DB",
                private_key=private_key,
                private_key_passphrase=passphrase,
            )
        )

    def test_pem_key_is_converted_to_pkcs8_der(self) -> None:
        args = self.client_for(self.generate_key_pem())._get_extra_engine_args()

        private_key = args["connect_args"]["private_key"]

        assert isinstance(private_key, bytes)
        assert not private_key.startswith(b"-----BEGIN")

    def test_encrypted_pem_key_is_decrypted(self) -> None:
        pem = self.generate_key_pem(passphrase=b"unlock-me")

        args = self.client_for(pem, "unlock-me")._get_extra_engine_args()

        assert isinstance(args["connect_args"]["private_key"], bytes)

    def test_base64_der_key_is_accepted(self) -> None:
        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.primitives.asymmetric import rsa

        key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        der = key.private_bytes(
            encoding=serialization.Encoding.DER,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption(),
        )

        args = self.client_for(base64.b64encode(der).decode())._get_extra_engine_args()

        assert args["connect_args"]["private_key"] == der

    def test_host_gains_the_snowflake_suffix(self) -> None:
        args = self.client_for(self.generate_key_pem())._get_extra_engine_args()

        assert args["connect_args"]["host"] == "ab12345.snowflakecomputing.com"

    def test_password_authentication_adds_no_connect_args(self) -> None:
        assert snowflake_client()._get_extra_engine_args() == {}


class TestConnectionUrl:
    def test_url_carries_the_normalized_account_and_session_settings(self) -> None:
        pytest.importorskip("snowflake.sqlalchemy")
        client = SnowflakeClient(
            SnowflakeConnectionParams(
                account="ab12345.eu-central-1.privatelink",
                user="elementary_runtime",
                warehouse="ELEMENTARY_WH",
                database="ANALYTICS",
                db_schema="PUBLIC",
                role="ELEMENTARY_RUNTIME",
                password="p@ss word",
            )
        )

        url = str(client._get_connection_url())

        assert "ab12345.eu-central-1" in url
        assert "privatelink" not in url
        assert "p%40ss%20word" in url
        assert "p@ss word" not in url
        assert "warehouse=ELEMENTARY_WH" in url
        assert "role=ELEMENTARY_RUNTIME" in url


class TestStatementTimeout:
    def test_timeouts_are_supported(self) -> None:
        assert snowflake_client().supports_statement_timeout

    def test_sets_the_session_timeout_in_seconds(self) -> None:
        assert timeout_sql(snowflake_client(), timedelta(seconds=30)) == [
            "ALTER SESSION SET STATEMENT_TIMEOUT_IN_SECONDS = 30"
        ]


class TestErrorClassification:
    @pytest.mark.parametrize(
        ("message", "error_type"),
        [
            ("250001 (08001): failed", WarehouseAuthenticationError),
            ("250003 (08001): failed", WarehouseAuthenticationError),
            ("390100 (08001): failed", WarehouseAuthenticationError),
            ("390101 (08001): failed", WarehouseAuthenticationError),
            ("390114 (08001): failed", WarehouseAuthenticationError),
            ("390144 (08001): failed", WarehouseAuthenticationError),
            ("390507 (08001): locked", WarehouseAuthenticationError),
            ("390913 (08001): failed", WarehouseAuthenticationError),
            ("390100 (28000): bad", WarehouseAuthenticationError),
            ("290404 (08001): gone", WarehouseConnectivityError),
            ("002003 (42000): denied", WarehousePermissionError),
            ("003001 (42501): denied", WarehousePermissionError),
            ("Object is not authorized", WarehousePermissionError),
            ("Insufficient privileges to operate", WarehousePermissionError),
            (
                "Statement reached its statement or warehouse timeout",
                WarehouseQueryTimeoutError,
            ),
            ("something odd", None),
        ],
    )
    def test_classifies_error(
        self, message: str, error_type: type[Exception] | None
    ) -> None:
        classified = snowflake_client()._classify_error(DriverError(message))

        if error_type is None:
            assert classified is None
        else:
            assert isinstance(classified, error_type)

    def test_short_error_codes_are_zero_padded(self) -> None:
        classified = snowflake_client()._classify_error(DriverError("inactive", 93182))

        assert isinstance(classified, WarehouseAuthenticationError)

    def test_timeout_seconds_are_parsed_from_the_message(self) -> None:
        classified = snowflake_client()._classify_error(
            DriverError(
                "Statement reached its statement or warehouse timeout of 300 seconds"
            )
        )

        assert isinstance(classified, WarehouseQueryTimeoutError)
        assert classified.warehouse_timeout_seconds == 300

    def test_url_field_validation_argument_error_is_connectivity_error(self) -> None:
        error = sqlalchemy.exc.ArgumentError(
            "'account' contains characters that cannot be safely placed in the "
            "connection URL: '<redacted>'. Only alphanumeric characters, hyphens, "
            "dots, and underscores are allowed."
        )

        classified = snowflake_client()._classify_error(error)

        assert isinstance(classified, WarehouseConnectivityError)

    def test_unrelated_argument_error_is_not_classified(self) -> None:
        error = sqlalchemy.exc.ArgumentError("Could not parse SQLAlchemy URL")

        assert snowflake_client()._classify_error(error) is None

    def test_open_with_invalid_account_raises_connectivity_error(self) -> None:
        pytest.importorskip("snowflake.sqlalchemy")
        client = SnowflakeClient(
            SnowflakeConnectionParams(
                account="<redacted>",
                user="u",
                warehouse="WH",
                database="DB",
                password="pw",
            )
        )

        with pytest.raises(WarehouseConnectivityError):
            client.open()


class TestFetchColumns:
    def programming_error(self, errno: int) -> sqlalchemy.exc.ProgrammingError:
        driver_error = Exception("Cannot perform SELECT")
        driver_error.errno = errno  # type: ignore[attr-defined]
        return sqlalchemy.exc.ProgrammingError(
            "select * from information_schema.columns", None, driver_error
        )

    def fail_with(self, monkeypatch: pytest.MonkeyPatch, error: Exception) -> None:
        def raise_error(self: object, schema_name: str, table_name: str) -> list[str]:
            raise error

        monkeypatch.setattr(SQLAlchemyWarehouseClient, "fetch_columns", raise_error)

    def test_a_missing_database_context_yields_no_columns(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        self.fail_with(monkeypatch, self.programming_error(90105))

        assert snowflake_client().fetch_columns("analytics", "orders") == []

    def test_other_programming_errors_still_surface(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        self.fail_with(monkeypatch, self.programming_error(2003))

        with pytest.raises(sqlalchemy.exc.ProgrammingError):
            snowflake_client().fetch_columns("analytics", "orders")

    def test_unrelated_failures_still_surface(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        self.fail_with(monkeypatch, RuntimeError("connection reset"))

        with pytest.raises(RuntimeError):
            snowflake_client().fetch_columns("analytics", "orders")
