from dataclasses import dataclass
from typing import Any

import pandas as pd

from elementary_runtime.config import RuntimeConfig
from elementary_runtime.config.connections import WarehouseConnection
from elementary_runtime.warehouses import (
    BaseConnectionParams,
    WarehouseClient,
    WarehouseClientFactory,
)


class Factory:
    CONNECTION_ID = "connection-id"
    OTHER_CONNECTION_ID = "other-connection-id"
    TOKEN = "runtime-token"
    PASSWORD = "warehouse-password"
    PRIVATE_KEY = "-----BEGIN PRIVATE KEY-----\nMIIFakeKey\n-----END PRIVATE KEY-----"
    PASSPHRASE = "warehouse-passphrase"
    ACCOUNT = "ab12345.eu-central-1"
    USER = "elementary_runtime"
    ROLE = "ELEMENTARY_RUNTIME"
    WAREHOUSE = "ELEMENTARY_WH"
    DATABASE = "ANALYTICS"
    SCHEMA = "PUBLIC"
    HOST = "db.internal"
    DATABRICKS_HOST = "dbc.cloud.databricks.com"
    HTTP_PATH = "/sql/1.0/warehouses/abc"
    DATABRICKS_TOKEN = "dapi-token"
    CLIENT_ID = "databricks-client"
    CLIENT_SECRET = "databricks-secret"

    @classmethod
    def snowflake_connection(cls, **overrides: Any) -> dict[str, Any]:
        data: dict[str, Any] = {
            "warehouse_connection_id": cls.CONNECTION_ID,
            "type": "snowflake",
            "account": cls.ACCOUNT,
            "user": cls.USER,
            "password": cls.PASSWORD,
            "role": cls.ROLE,
            "warehouse": cls.WAREHOUSE,
            "database": cls.DATABASE,
        }
        data.update(overrides)
        return data

    @classmethod
    def snowflake_key_pair_connection(cls, **overrides: Any) -> dict[str, Any]:
        data = cls.snowflake_connection()
        del data["password"]
        data["private_key"] = cls.PRIVATE_KEY
        data["private_key_passphrase"] = cls.PASSPHRASE
        data.update(overrides)
        return data

    @classmethod
    def databricks_connection(cls, **overrides: Any) -> dict[str, Any]:
        data: dict[str, Any] = {
            "warehouse_connection_id": cls.CONNECTION_ID,
            "type": "databricks",
            "host": cls.DATABRICKS_HOST,
            "http_path": cls.HTTP_PATH,
            "token": cls.DATABRICKS_TOKEN,
            "catalog": cls.DATABASE,
            "schema": cls.SCHEMA,
        }
        data.update(overrides)
        return data

    @classmethod
    def databricks_oauth_connection(cls, **overrides: Any) -> dict[str, Any]:
        data = cls.databricks_connection()
        del data["token"]
        data["client_id"] = cls.CLIENT_ID
        data["client_secret"] = cls.CLIENT_SECRET
        data.update(overrides)
        return data

    @classmethod
    def postgres_connection(cls, **overrides: Any) -> dict[str, Any]:
        data: dict[str, Any] = {
            "warehouse_connection_id": cls.CONNECTION_ID,
            "type": "postgres",
            "host": cls.HOST,
            "user": cls.USER,
            "password": cls.PASSWORD,
            "database": cls.DATABASE,
            "schema": cls.SCHEMA,
            "sslmode": "require",
        }
        data.update(overrides)
        return data

    @classmethod
    def redshift_connection(cls, **overrides: Any) -> dict[str, Any]:
        data: dict[str, Any] = {
            "warehouse_connection_id": cls.CONNECTION_ID,
            "type": "redshift",
            "host": cls.HOST,
            "user": cls.USER,
            "password": cls.PASSWORD,
            "database": cls.DATABASE,
            "schema": cls.SCHEMA,
        }
        data.update(overrides)
        return data

    @classmethod
    def connection(cls, payload: dict[str, Any]) -> WarehouseConnection:
        config = RuntimeConfig.from_dict(
            {
                "version": 1,
                "cloud": {"token": cls.TOKEN},
                "connections": [payload],
            }
        )
        return config.connections[0]


@dataclass(frozen=True)
class RecordingParams(BaseConnectionParams):
    name: str

    @property
    def database_name(self) -> str:
        return self.name

    @property
    def schema_name(self) -> str | None:
        return None


class RecordingClient(WarehouseClient):
    def __init__(self, name: str) -> None:
        super().__init__(RecordingParams(name=name))
        self.close_calls = 0

    @property
    def warehouse(self) -> str:
        return "recording"

    @property
    def concurrency_supported(self) -> bool:
        return False

    def run_query(self, *args: object, **kwargs: object) -> pd.DataFrame:
        frame: pd.DataFrame = pd.DataFrame({"one": [1]})
        return frame

    def close(self) -> None:
        self.close_calls += 1
        super().close()


class RecordingFactory(WarehouseClientFactory):
    def __init__(self) -> None:
        super().__init__()
        self.created: list[str] = []

    def create(self, connection: WarehouseConnection) -> WarehouseClient:
        self.created.append(connection.warehouse_connection_id)
        return RecordingClient(connection.warehouse_connection_id)
