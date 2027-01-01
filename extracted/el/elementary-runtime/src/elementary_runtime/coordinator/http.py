import json
import uuid
from dataclasses import dataclass
from typing import Self

from pydantic import SecretStr, ValidationError

from elementary_runtime.config.sections import CloudConfig
from elementary_runtime.protocol.base import InstanceId
from elementary_runtime.protocol.errors import ErrorBody, ErrorResponse
from elementary_runtime.protocol.http import Headers


@dataclass(frozen=True)
class HttpConfig:
    api_url: str
    token: SecretStr
    instance_id: InstanceId

    @classmethod
    def from_cloud_config(cls, cloud: CloudConfig, instance_id: InstanceId) -> Self:
        return cls(
            api_url=str(cloud.api_url).rstrip("/"),
            token=cloud.token,
            instance_id=instance_id,
        )


def get_headers(config: HttpConfig) -> dict[str, str]:
    return {
        Headers.INSTANCE_ID: config.instance_id,
        Headers.REQUEST_ID: str(uuid.uuid4()),
        "Authorization": f"Bearer {config.token.get_secret_value()}",
    }


def get_url(config: HttpConfig, path: str) -> str:
    base = config.api_url.rstrip("/")
    return f"{base}{path}"


def parse_error_body(content: bytes) -> ErrorBody | None:
    try:
        payload = json.loads(content)
        return ErrorResponse.model_validate(payload).error
    except (json.JSONDecodeError, UnicodeDecodeError, ValidationError):
        return None
