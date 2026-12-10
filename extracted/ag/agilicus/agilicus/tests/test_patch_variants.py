"""Format-specific PATCH methods and the deprecated generic method."""

import importlib
import re
import warnings
from pathlib import Path

import yaml

from agilicus.agilicus_api.api.application_services_api import ApplicationServicesApi
from agilicus.agilicus_api.api.applications_api import ApplicationsApi
from agilicus.agilicus_api.api_client import ApiClient

MERGE = "application/merge-patch+json"
JSON_PATCH = "application/json-patch+json"


def _api(cls=ApplicationsApi):
    client = ApiClient()
    captured = {}

    def fake_call_api(*args, **kwargs):
        captured["path"] = args[0]
        captured["method"] = args[1]
        captured["path_params"] = dict(args[2])
        captured["query_params"] = dict(args[3])
        captured["header_params"] = dict(args[4])
        captured["body"] = kwargs.get("body")
        return None

    client.call_api = fake_call_api
    return cls(client), captured


def _raw():
    # Return the raw response instead of trying to deserialize the None the
    # fake call_api returns.
    return {"_preload_content": False, "_return_http_data_only": False}


def test_patch_config_merge_sets_its_content_type():
    api, captured = _api()
    api.patch_config_merge(
        "app", "prod", "cfg", "org", {"env_config_vars": []}, **_raw()
    )

    assert captured["header_params"]["Content-Type"] == MERGE
    assert captured["body"] == {"env_config_vars": []}


def test_patch_config_json_sets_its_content_type():
    api, captured = _api()
    body = [{"op": "replace", "path": "/x", "value": 1}]
    api.patch_config_json("app", "prod", "cfg", "org", body, **_raw())

    assert captured["header_params"]["Content-Type"] == JSON_PATCH
    assert captured["body"] == body


def test_variants_do_not_emit_the_deprecation_warning():
    api, _ = _api()
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        api.patch_config_merge("app", "prod", "cfg", "org", {}, **_raw())

    assert not [w for w in caught if issubclass(w.category, FutureWarning)]


def test_generic_patch_emits_the_deprecation_warning():
    api, _ = _api()
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        api.patch_config("app", "prod", "cfg", "org", {}, **_raw())

    warnings_for_patch = [
        warning
        for warning in caught
        if issubclass(warning.category, FutureWarning)
        and "patch_config is deprecated" in str(warning.message)
    ]
    assert len(warnings_for_patch) == 1
    # stacklevel must point at this caller, not at the generated endpoint.
    assert warnings_for_patch[0].filename == __file__


def test_variant_keeps_the_operation_parameters():
    api, captured = _api(ApplicationServicesApi)
    api.patch_application_service_merge("svc", "org", {"port": 8080}, **_raw())

    assert captured["path"] == "/v2/application_services/{app_service_id}"
    assert captured["path_params"] == {"app_service_id": "svc"}
    assert captured["query_params"] == {"org_id": "org"}
    assert captured["header_params"]["Content-Type"] == MERGE


def test_legacy_application_patch_has_both_variants():
    api, captured = _api()
    api.update_patch_application_merge("app", {"description": "x"}, **_raw())
    assert captured["header_params"]["Content-Type"] == MERGE

    api.update_patch_application_json(
        "app", [{"op": "replace", "path": "/description", "value": "x"}], **_raw()
    )
    assert captured["header_params"]["Content-Type"] == JSON_PATCH


def _snake(name):
    s = re.sub(r"[\s-]+", "_", name.strip())
    return re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", s).lower()


def _pascal(name):
    return "".join(
        part[0].upper() + part[1:] for part in re.split(r"[\s_-]+", name) if part
    )


def test_every_patch_with_both_media_types_has_variants():
    spec_path = Path(__file__).resolve().parents[3] / "agilicus-api.yaml"
    spec = yaml.safe_load(spec_path.read_text())
    seen = 0
    for item in spec["paths"].values():
        for method, operation in item.items():
            if method != "patch":
                continue
            content = (operation.get("requestBody") or {}).get("content") or {}
            if MERGE not in content or JSON_PATCH not in content:
                continue
            seen += 1
            tag = operation["tags"][0]
            module = importlib.import_module(f"agilicus_api.api.{_snake(tag)}_api")
            service = getattr(module, f"{_pascal(tag)}Api")(ApiClient())
            operation_id = operation["operationId"]
            assert hasattr(service, f"{operation_id}_merge"), operation_id
            assert hasattr(service, f"{operation_id}_json"), operation_id
    assert seen >= 20
