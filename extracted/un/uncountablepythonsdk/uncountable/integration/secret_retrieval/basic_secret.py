import base64
import functools
import importlib.util
import json
import os
from typing import Final, assert_never, override

import boto3
import msgspec
from botocore import UNSIGNED
from botocore.config import Config

from pkgs.argument_parser import CachedParser
from uncountable.core import environment
from uncountable.types import overrides_t
from uncountable.types.job_definition_t import ProfileMetadata
from uncountable.types.secret_retrieval_t import (
    ClientSecretRetrieval,
    SecretRetrieval,
    SecretRetrievalAWS,
    SecretRetrievalEnv,
)

_SECRETS_MANAGER_SERVICE_NAME: Final = "secretsmanager"


class _AwsSecretCache(msgspec.Struct, kw_only=True):
    values: dict[SecretRetrievalAWS, str] = msgspec.field(default_factory=dict)


@functools.cache
def _get_aws_secret_cache() -> _AwsSecretCache:
    return _AwsSecretCache()


class SecretRetrievalError(Exception):
    def __init__(
        self, secret_retrieval: SecretRetrieval, message: str | None = None
    ) -> None:
        self.secret_retrieval = secret_retrieval
        self.message = message

    @override
    def __str__(self) -> str:
        append_message = ""
        if self.message is not None:
            append_message = f": {self.message}"
        return f"{self.secret_retrieval.type} secret retrieval failed{append_message}"


def _get_aws_secret(*, secret_retrieval: SecretRetrievalAWS) -> str:
    cache = _get_aws_secret_cache().values
    if secret_retrieval in cache:
        return cache[secret_retrieval]

    client = boto3.client(
        _SECRETS_MANAGER_SERVICE_NAME, region_name=secret_retrieval.region
    )
    response = client.get_secret_value(SecretId=secret_retrieval.secret_name)

    if "SecretString" in response:
        raw_secret = response["SecretString"]
    else:
        raw_secret = base64.b64decode(response["SecretBinary"])

    value = json.loads(raw_secret)

    if secret_retrieval.sub_key is not None:
        assert isinstance(value, dict)
        secret = str(value[secret_retrieval.sub_key])
    else:
        secret = str(value)
    cache[secret_retrieval] = secret
    return secret


def clear_basic_secret_retrieval_cache(
    *secret_retrievals: ClientSecretRetrieval,
) -> None:
    for secret_retrieval in secret_retrievals:
        match secret_retrieval:
            case SecretRetrievalAWS():
                _get_aws_secret_cache().values.pop(secret_retrieval, None)
            case SecretRetrievalEnv():
                continue
            case _:
                assert_never(secret_retrieval)


@functools.cache
def _load_secret_overrides(profile_name: str) -> dict[SecretRetrieval, str]:
    overrides_parser = CachedParser(overrides_t.Overrides)
    profiles_module = environment.get_profiles_module()
    profile_package = f"{profiles_module}.{profile_name}"
    if importlib.util.find_spec(profile_package) is None:
        raise RuntimeError(
            f"Profile package {profile_package} does not exist. ProfileMetadata.name"
            f" must name a profile package in UNC_PROFILES_MODULE {profiles_module}"
        )
    try:
        overrides = overrides_parser.parse_yaml_resource(
            package=profile_package,
            resource="local_overrides.yaml",
        )
        return {
            override.secret_retrieval: override.value for override in overrides.secrets
        }
    except FileNotFoundError:
        return {}


def secret_override(
    secret_retrieval: SecretRetrieval, profile_metadata: ProfileMetadata
) -> str | None:
    return _load_secret_overrides(profile_metadata.name).get(secret_retrieval)


def retrieve_basic_secret(
    secret_retrieval: ClientSecretRetrieval, profile_metadata: ProfileMetadata
) -> str:
    value_from_override = secret_override(secret_retrieval, profile_metadata)
    if value_from_override is not None:
        return value_from_override

    match secret_retrieval:
        case SecretRetrievalEnv():
            env_name = f"UNC_{profile_metadata.name.upper()}_{secret_retrieval.env_key.upper()}"
            secret = os.environ.get(env_name)
            if secret is not None:
                return secret
            secret_file = os.environ.get(f"{env_name}_FILE")
            if secret_file is None:
                raise SecretRetrievalError(
                    secret_retrieval,
                    f"environment variable {env_name} or {env_name}_FILE missing",
                )
            with open(secret_file, encoding="utf-8") as file:
                return file.read().rstrip("\n")
        case SecretRetrievalAWS():
            try:
                return _get_aws_secret(secret_retrieval=secret_retrieval)
            except Exception as e:
                raise SecretRetrievalError(secret_retrieval) from e
        case _:
            assert_never(secret_retrieval)


def _warm_secrets_manager_client_caches(*, region_name: str) -> None:
    boto3.client(
        _SECRETS_MANAGER_SERVICE_NAME,
        region_name=region_name,
        config=Config(signature_version=UNSIGNED),
    )


def preload_basic_secret_retrieval(*, secret_retrieval: ClientSecretRetrieval) -> None:
    match secret_retrieval:
        case SecretRetrievalEnv():
            return
        case SecretRetrievalAWS():
            _warm_secrets_manager_client_caches(region_name=secret_retrieval.region)
        case _:
            assert_never(secret_retrieval)
