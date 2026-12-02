import os
import ssl

_TLS_CA_BUNDLE_ENVIRONMENT_VARIABLES = (
    "REQUESTS_CA_BUNDLE",
    "CURL_CA_BUNDLE",
    "SSL_CERT_FILE",
)


def _resolve_ca_bundle_path() -> str | None:
    for environment_variable in _TLS_CA_BUNDLE_ENVIRONMENT_VARIABLES:
        ca_bundle_path = os.environ.get(environment_variable)
        if ca_bundle_path:
            return ca_bundle_path
    return None


def resolve_requests_verification(*, allow_insecure_tls: bool) -> bool | str:
    if allow_insecure_tls:
        return False
    ca_bundle_path = _resolve_ca_bundle_path()
    if ca_bundle_path is None:
        return True
    return ca_bundle_path


def resolve_aiohttp_verification(*, allow_insecure_tls: bool) -> bool | ssl.SSLContext:
    if allow_insecure_tls:
        return False
    ca_bundle_path = _resolve_ca_bundle_path()
    if ca_bundle_path is None:
        return True
    return ssl.create_default_context(cafile=ca_bundle_path)
