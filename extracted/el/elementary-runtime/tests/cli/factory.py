from pathlib import Path
from typing import Any


class Factory:
    CONNECTION_ID = "connection-id"
    TOKEN = "runtime-token"
    PASSWORD = "snowflake-password"
    ACCOUNT = "ab12345.eu-central-1"
    USER = "elementary_runtime"
    ROLE = "ELEMENTARY_RUNTIME"
    WAREHOUSE = "ELEMENTARY_WH"
    DATABASE = "ANALYTICS"
    API_URL = "https://app.example.test/runtime/v1"
    HOSTNAME = "runtime-1"
    POD_UID = "b5d3c2a1-4e6f-7890-abcd-ef1234567890"
    POD_NAME = "elementary-runtime-0"
    ID_PREFIX = "eu-prod"
    INSTANCE_ID = "host:runtime-1"

    @classmethod
    def snowflake_connection(cls) -> dict[str, Any]:
        return {
            "warehouse_connection_id": cls.CONNECTION_ID,
            "type": "snowflake",
            "account": cls.ACCOUNT,
            "user": cls.USER,
            "password": cls.PASSWORD,
            "role": cls.ROLE,
            "warehouse": cls.WAREHOUSE,
            "database": cls.DATABASE,
        }

    @classmethod
    def runtime_config(cls, **overrides: Any) -> dict[str, Any]:
        data: dict[str, Any] = {
            "version": 1,
            "cloud": {"token": cls.TOKEN, "api_url": cls.API_URL},
            "connections": [cls.snowflake_connection()],
        }
        data.update(overrides)
        return data

    @classmethod
    def write_config(
        cls,
        directory: Path,
        *,
        id_prefix: str | None = None,
        display_name: str | None = None,
    ) -> Path:
        token_file = directory / "token"
        token_file.write_text(cls.TOKEN, encoding="utf-8")
        password_file = directory / "password"
        password_file.write_text(cls.PASSWORD, encoding="utf-8")
        lines = [
            "version: 1",
            "cloud:",
            f"  token_file: {token_file}",
        ]
        instance_lines: list[str] = []
        if id_prefix is not None:
            instance_lines.append(f"  id_prefix: {id_prefix}")
        if display_name is not None:
            instance_lines.append(f"  display_name: {display_name}")
        if instance_lines:
            lines.append("instance:")
            lines.extend(instance_lines)
        lines.extend(
            [
                "connections:",
                f"  - warehouse_connection_id: {cls.CONNECTION_ID}",
                "    type: snowflake",
                f"    account: {cls.ACCOUNT}",
                f"    user: {cls.USER}",
                f"    password_file: {password_file}",
                f"    role: {cls.ROLE}",
                f"    warehouse: {cls.WAREHOUSE}",
                f"    database: {cls.DATABASE}",
            ]
        )
        config_path = directory / "runtime.yml"
        config_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return config_path
