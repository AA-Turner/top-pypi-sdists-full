from typing import Any

from elementary_runtime.config.connections import WarehouseType


class Factory:
    CONNECTION_ID = "connection-id"
    OTHER_CONNECTION_ID = "other-connection-id"
    TOKEN = "runtime-token"
    PASSWORD = "snowflake-password"
    PRIVATE_KEY = "-----BEGIN PRIVATE KEY-----\nMIIFakeKey\n-----END PRIVATE KEY-----"
    PASSPHRASE = "snowflake-passphrase"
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
    ID_PREFIX = "eu-prod"
    DISPLAY_NAME = "runtime-1"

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
        }
        data.update(overrides)
        return data

    @classmethod
    def connection_for_type(cls, warehouse_type: WarehouseType) -> dict[str, Any]:
        builders = {
            WarehouseType.SNOWFLAKE: cls.snowflake_connection,
            WarehouseType.DATABRICKS: cls.databricks_connection,
            WarehouseType.POSTGRES: cls.postgres_connection,
            WarehouseType.REDSHIFT: cls.redshift_connection,
        }
        return builders[warehouse_type]()

    @classmethod
    def cloud(cls, **overrides: Any) -> dict[str, Any]:
        data: dict[str, Any] = {"token": cls.TOKEN}
        data.update(overrides)
        return data

    @classmethod
    def runtime_config(cls, **overrides: Any) -> dict[str, Any]:
        data: dict[str, Any] = {
            "version": 1,
            "cloud": cls.cloud(),
            "connections": [cls.snowflake_connection()],
        }
        data.update(overrides)
        return data
