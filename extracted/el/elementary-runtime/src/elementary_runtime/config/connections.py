from enum import Enum
from typing import Annotated, Literal, Self

from pydantic import Field, model_validator

from elementary_runtime.config.base import ConfigModel
from elementary_runtime.config.secrets import FileBackedSecret
from elementary_runtime.protocol import IdStr, NonEmptyStr

Port = Annotated[int, Field(ge=1, le=65535)]
SchemaName = Annotated[NonEmptyStr | None, Field(default=None, alias="schema")]


class WarehouseType(str, Enum):
    SNOWFLAKE = "snowflake"
    DATABRICKS = "databricks"
    POSTGRES = "postgres"
    REDSHIFT = "redshift"


class SslMode(str, Enum):
    DISABLE = "disable"
    ALLOW = "allow"
    PREFER = "prefer"
    REQUIRE = "require"
    VERIFY_CA = "verify-ca"
    VERIFY_FULL = "verify-full"


class WarehouseConnectionConfig(ConfigModel):
    warehouse_connection_id: Annotated[
        IdStr, Field(description="Elementary Cloud connection id")
    ]
    type: WarehouseType


class SnowflakeConnectionConfig(WarehouseConnectionConfig):
    type: Literal[WarehouseType.SNOWFLAKE] = WarehouseType.SNOWFLAKE
    account: NonEmptyStr
    user: NonEmptyStr
    warehouse: Annotated[NonEmptyStr, Field(description="Snowflake compute warehouse")]
    database: NonEmptyStr
    password: FileBackedSecret | None = None
    private_key: Annotated[
        FileBackedSecret | None, Field(description="key-pair auth")
    ] = None
    private_key_passphrase: FileBackedSecret | None = None
    role: NonEmptyStr | None = None
    db_schema: SchemaName = None

    @model_validator(mode="after")
    def _password_or_private_key(self) -> Self:
        if self.password is None and self.private_key is None:
            raise ValueError("password or private_key is required")
        if self.password is not None and self.private_key is not None:
            raise ValueError("password and private_key cannot both be set")
        if self.private_key_passphrase is not None and self.private_key is None:
            raise ValueError("private_key_passphrase cannot be set without private_key")
        if self.password is not None and self.private_key_passphrase is not None:
            raise ValueError("private_key_passphrase cannot be set with password")
        return self


class DatabricksConnectionConfig(WarehouseConnectionConfig):
    type: Literal[WarehouseType.DATABRICKS] = WarehouseType.DATABRICKS
    host: NonEmptyStr
    http_path: NonEmptyStr
    catalog: NonEmptyStr | None = None
    db_schema: SchemaName = None
    token: FileBackedSecret | None = None
    client_id: NonEmptyStr | None = None
    client_secret: FileBackedSecret | None = None

    @model_validator(mode="after")
    def _token_or_oauth(self) -> Self:
        oauth = self.client_id is not None or self.client_secret is not None
        if self.token is None and not oauth:
            raise ValueError("token or client_id and client_secret is required")
        if self.token is not None and oauth:
            raise ValueError("token and client_id/client_secret cannot both be set")
        if self.client_id is None and self.client_secret is not None:
            raise ValueError("client_id is required when client_secret is set")
        if self.client_secret is None and self.client_id is not None:
            raise ValueError("client_secret is required when client_id is set")
        return self


class PostgresConnectionConfig(WarehouseConnectionConfig):
    type: Literal[WarehouseType.POSTGRES] = WarehouseType.POSTGRES
    host: NonEmptyStr
    port: Port = 5432
    user: NonEmptyStr
    password: FileBackedSecret
    database: NonEmptyStr
    db_schema: SchemaName = None
    sslmode: SslMode | None = None


class RedshiftConnectionConfig(WarehouseConnectionConfig):
    type: Literal[WarehouseType.REDSHIFT] = WarehouseType.REDSHIFT
    host: NonEmptyStr
    port: Port = 5439
    user: NonEmptyStr
    password: FileBackedSecret
    database: NonEmptyStr
    db_schema: SchemaName = None
    sslmode: SslMode = SslMode.VERIFY_CA


WarehouseConnection = Annotated[
    SnowflakeConnectionConfig
    | DatabricksConnectionConfig
    | PostgresConnectionConfig
    | RedshiftConnectionConfig,
    Field(discriminator="type"),
]
