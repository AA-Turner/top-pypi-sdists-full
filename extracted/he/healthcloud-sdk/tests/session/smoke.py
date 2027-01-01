"""Read-only smoke configuration and pinned connectivity assertions."""

from healthcloud.models.generated.common import ConnectResponse


def load_environment(environ):
    environment = environ.get("HC_SESSION_ENVIRONMENT")
    if environment not in {"dev", "uat"}:
        raise ValueError("Set HC_SESSION_ENVIRONMENT to dev or uat for session smoke")
    return environment


def assert_connect(response):
    # The pinned schema requires strings, but defines no enum or exact values.
    assert isinstance(response, ConnectResponse), "Expected a connect response"
    assert isinstance(response.service, str), "Expected a service string"
    assert isinstance(response.status, str), "Expected a status string"


def assert_swagger(document):
    # /swagger.json has an undeclared response schema; validate document structure.
    assert isinstance(document, dict), "Expected an OpenAPI document"
    assert isinstance(document.get("openapi"), str), "Expected an OpenAPI version"
    assert document["openapi"].startswith("3."), "Expected OpenAPI 3"
    assert isinstance(document.get("info"), dict), "Expected OpenAPI info"
    assert isinstance(document.get("paths"), dict), "Expected OpenAPI paths"
    assert isinstance(document["paths"].get("/connect", {}).get("get"), dict), "Expected GET /connect"
