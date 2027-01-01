"""Pin the lazy SDK import surface.

An eager ``healthcloud/__init__.py`` imported all 43 connector clients and every
generated model, which cost ~1.7s of CPU in *every* ``hc`` process and pushed the
installed CLI journey suite past its timeout budget. These tests pin the property
that made the difference (importing one name imports one module) and the public
surface that must keep resolving exactly as before.

The connector package had the same problem one level down: every
``healthcloud.connectors.<vendor>.client`` module was imported by
``healthcloud/connectors/__init__.py`` and by ``connectors/namespace.py``, so any
connector *model* cost the whole vendor graph (~0.6s). The tests below pin the
same one-name-one-module property for the connectors package and its namespace.
"""

from __future__ import annotations

import ast
import os
import subprocess
import sys
import textwrap

import pytest

# The vendor subpackages of ``healthcloud.connectors``, and the attribute each one
# is exposed under on ``ConnectorsNamespace``. Spelled out (rather than derived)
# so a vendor that loses its lazy wiring fails a test instead of shrinking the
# expectation.
VENDOR_MODULES = frozenset(
    {
        "anthropic",
        "apple_auth",
        "athena_health",
        "cal",
        "carequality",
        "cms",
        "connecture",
        "elevenlabs",
        "fedex",
        "google_ai",
        "google_places",
        "grok",
        "healthie",
        "impilo",
        "junction",
        "nppes",
        "openai",
        "oura",
        "plaid",
        "quest",
        "salesforce",
        "scrapfly",
        "senaite",
        "sendgrid",
        "steadymd",
        "stedi",
        "stripe",
        "twilio",
        "uber",
        "whoop",
        "zocdoc",
        "zus",
    }
)


# Every name ``from healthcloud.connectors.namespace import *`` yielded before the module
# went lazy: the eager module had no ``__all__``, so a star import exported its public
# globals (32 vendor clients + 32 factories + ``ConnectorFactory`` +
# ``ConnectorsNamespace`` + the ``Literal`` and ``annotations`` imports). Spelled out so
# a name that stops resolving fails a test instead of shrinking the expectation.
NAMESPACE_STAR_NAMES = frozenset(
    {
        "AnthropicClient",
        "AppleAuthClient",
        "AthenaHealthClient",
        "CMSClient",
        "CalClient",
        "CareQualityClient",
        "ConnectureClient",
        "ElevenLabsClient",
        "FedexClient",
        "GoogleAIClient",
        "GooglePlacesClient",
        "GrokClient",
        "HealthieClient",
        "ImpiloClient",
        "JunctionClient",
        "NPPESClient",
        "OpenAIClient",
        "OuraClient",
        "PlaidClient",
        "QuestClient",
        "SalesforceClient",
        "ScrapflyClient",
        "SenaiteClient",
        "SendgridClient",
        "SteadyMDClient",
        "StediClient",
        "StripeClient",
        "TwilioClient",
        "UberClient",
        "WhoopClient",
        "ZocdocClient",
        "ZusClient",
        "ConnectorFactory",
        "ConnectorsNamespace",
        "AnthropicConnector",
        "AppleAuthConnector",
        "AthenaHealthConnector",
        "CMSConnector",
        "CalConnector",
        "CareQualityConnector",
        "ConnectureConnector",
        "ElevenLabsConnector",
        "FedexConnector",
        "GoogleAIConnector",
        "GooglePlacesConnector",
        "GrokConnector",
        "HealthieConnector",
        "ImpiloConnector",
        "JunctionConnector",
        "NPPESConnector",
        "OpenAIConnector",
        "OuraConnector",
        "PlaidConnector",
        "QuestConnector",
        "SalesforceConnector",
        "ScrapflyConnector",
        "SenaiteConnector",
        "SendgridConnector",
        "SteadyMDConnector",
        "StediConnector",
        "StripeConnector",
        "TwilioConnector",
        "UberConnector",
        "WhoopConnector",
        "ZocdocConnector",
        "ZusConnector",
        "Literal",
        "annotations",
    }
)


def _loaded_connector_modules(source: str) -> list[str]:
    """Return the ``healthcloud.connectors*`` modules ``source`` leaves loaded."""
    output = _run(
        source
        + "\nimport sys\n"
        + 'print(sorted(name for name in sys.modules if name.startswith("healthcloud.connectors")))\n'
    )
    return ast.literal_eval(output.strip().splitlines()[-1])


def _vendor_modules(loaded: list[str]) -> set[str]:
    """The vendor subpackages among the loaded ``healthcloud.connectors`` modules."""
    return {
        name.split(".")[2] for name in loaded if name.startswith("healthcloud.connectors.") and name.count(".") >= 2
    } & VENDOR_MODULES


def _run(source: str) -> str:
    """Run a snippet in a fresh interpreter so module import state starts empty."""
    result = subprocess.run(
        [sys.executable, "-c", textwrap.dedent(source)],
        capture_output=True,
        text=True,
        env={**os.environ, "PYTHONNOUSERSITE": "1"},
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    return result.stdout


def test_importing_the_package_imports_no_client_connector_or_generated_model():
    output = _run(
        """
        import sys
        import healthcloud

        loaded = sorted(
            name
            for name in sys.modules
            if name.startswith(("healthcloud.clients", "healthcloud.connectors", "healthcloud.models.generated"))
        )
        print(loaded)
        """
    )
    assert output.strip() == "[]", output


@pytest.mark.parametrize("name", ["clients", "config", "connectors", "enums", "errors", "http", "models", "sdk"])
def test_package_submodule_attributes_resolve_and_cache_without_loading_vendors(name):
    output = _run(
        f"""
        import importlib
        import sys
        import healthcloud

        module = getattr(healthcloud, {name!r})
        assert module is importlib.import_module("healthcloud." + {name!r})
        assert healthcloud.__dict__[{name!r}] is module
        assert getattr(healthcloud, {name!r}) is module
        print(sorted(name for name in sys.modules if name.startswith("healthcloud.connectors.")))
        """
    )
    assert output.strip() == "[]", output


def test_package_dir_advertises_submodules_and_exports_without_loading_them():
    _run(
        """
        import sys
        import healthcloud

        before = set(sys.modules)
        advertised = set(dir(healthcloud))
        assert {"clients", "config", "connectors", "enums", "errors", "http", "models", "sdk"} <= advertised
        assert set(healthcloud.__all__) <= advertised
        assert set(sys.modules) == before
        """
    )


def test_constructing_the_sdk_imports_no_client_module():
    output = _run(
        """
        import sys
        from healthcloud import HCSDK

        sdk = HCSDK(access_token="private-token")
        loaded = sorted(name for name in sys.modules if name.startswith("healthcloud.clients"))
        print(loaded)
        sdk.close()
        """
    )
    assert output.strip() == "[]", output


def test_touching_one_client_imports_only_that_client():
    output = _run(
        """
        import sys
        from healthcloud import HCSDK

        sdk = HCSDK(access_token="private-token")
        sdk.ams_admin
        print(sorted(name for name in sys.modules if name.startswith("healthcloud.clients")))
        sdk.close()
        """
    )
    assert "'healthcloud.clients.ams_admin'" in output, output
    for untouched in ("patient", "vitals", "ehr", "stub"):
        assert f"'healthcloud.clients.{untouched}'" not in output, output


def test_public_re_exports_still_resolve_to_the_defining_modules():
    import healthcloud
    import healthcloud.clients
    import healthcloud.models.generated
    from healthcloud.clients.ams_admin import AmsAdminClient
    from healthcloud.connectors.models import ConnectureCreateSessionRequest
    from healthcloud.models.generated.ams import AmsApplicationAgentsResponse

    assert healthcloud.AmsClient is healthcloud.clients.AmsClient
    assert healthcloud.clients.AmsAdminClient is AmsAdminClient
    assert healthcloud.HCSDK is not None
    assert healthcloud.HealthCloudError is not None
    assert healthcloud.openapi_models is not None
    # The names that used to arrive through ``from .models.generated import *``.
    assert healthcloud.AmsApplicationAgentsResponse is AmsApplicationAgentsResponse
    assert healthcloud.models.generated.AmsApplicationAgentsResponse is AmsApplicationAgentsResponse
    # Connector request models are re-exported lazily from their own modules.
    assert healthcloud.ConnectureCreateSessionRequest is ConnectureCreateSessionRequest


def test_every_advertised_name_resolves():
    import healthcloud

    missing = [name for name in healthcloud.__all__ if not hasattr(healthcloud, name)]
    assert missing == []


def test_set_access_token_applies_to_a_client_built_after_the_change():
    from healthcloud import HCSDK

    sdk = HCSDK()
    try:
        sdk.set_access_token("rotated-token")
        assert sdk.config.access_token == "rotated-token"
        assert sdk.ams_admin.access_token == "rotated-token"
        # A client constructed later inherits the rotated token, not the original None.
        assert sdk.patient.access_token == "rotated-token"
    finally:
        sdk.close()


def test_close_closes_the_clients_that_were_used():
    from healthcloud import HCSDK

    sdk = HCSDK(access_token="private-token")
    ams_admin = sdk.ams_admin
    assert ams_admin._client.is_closed is False
    sdk.close()
    assert ams_admin._client.is_closed is True


@pytest.mark.parametrize("name", ["ams_admin", "patient"])
def test_concurrent_first_access_builds_one_tracked_client(monkeypatch, name):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    from healthcloud import HCSDK

    entering = Barrier(2)
    created = []
    builder = getattr(HCSDK, f"_build_{name}")

    class RacingSDK(HCSDK):
        def __getattr__(self, attribute):
            if attribute == name:
                # Both callers have observed a missing attribute before either
                # enters the facade's construction path. No sleep is needed.
                entering.wait(timeout=10)
            return super().__getattr__(attribute)

    def build(self):
        client = builder(self)
        created.append(client)
        return client

    monkeypatch.setattr(RacingSDK, f"_build_{name}", build)
    sdk = RacingSDK(access_token="private-original-token")
    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(getattr, sdk, name) for _ in range(2)]
            clients = [future.result(timeout=15) for future in futures]
        assert clients[0] is clients[1]
        assert len(created) == 1
        sdk.set_access_token("private-next-token")
        assert all(client.access_token == "private-next-token" for client in clients)
        sdk.close()
        assert all(client._client.is_closed for client in clients)
    finally:
        sdk.close()
        # Also clean up a losing client when reproducing the original bug.
        for client in created:
            client.close()


def test_separate_facades_can_construct_clients_independently(monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    from healthcloud import HCSDK

    constructing = Barrier(2)
    builder = HCSDK._build_ams_admin

    def build(self):
        constructing.wait(timeout=10)
        return builder(self)

    monkeypatch.setattr(HCSDK, "_build_ams_admin", build)
    with HCSDK(access_token="private-first-token") as first, HCSDK(access_token="private-second-token") as second:
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(getattr, sdk, "ams_admin") for sdk in (first, second)]
            clients = [future.result(timeout=15) for future in futures]
        assert clients[0] is not clients[1]
        assert [client.access_token for client in clients] == ["private-first-token", "private-second-token"]
    assert all(client._client.is_closed for client in clients)


@pytest.mark.parametrize("name", ["ams_admin", "patient"])
def test_close_allows_lazy_reuse_with_the_current_token(name):
    from healthcloud import HCSDK

    sdk = HCSDK(access_token="private-original-token")
    first = getattr(sdk, name)
    sdk.close()
    sdk.close()
    assert first._client.is_closed is True

    try:
        sdk.set_access_token("private-next-token")
        rebuilt = getattr(sdk, name)
        assert rebuilt is not first
        assert rebuilt._client.is_closed is False
        assert rebuilt.access_token == "private-next-token"
        sdk.set_access_token("private-latest-token")
        assert rebuilt.access_token == "private-latest-token"
    finally:
        sdk.close()
    assert rebuilt._client.is_closed is True


def test_reused_facade_sends_the_current_token_on_a_real_client_request():
    import httpx

    from healthcloud import HCSDK

    sdk = HCSDK(access_token="private-original-token", ams_base_url_override="https://ams.example.test/api/ams")
    first = sdk.ams_admin
    sdk.close()
    sdk.set_access_token("private-next-token")
    requests = []

    def respond(request):
        requests.append((request.method, request.url.path, request.headers["Authorization"]))
        return httpx.Response(200, json=[])

    try:
        client = sdk.ams_admin
        assert client is not first
        client._client.close()
        client._client = httpx.Client(transport=httpx.MockTransport(respond))
        assert client.list_agents() == []
        assert requests == [("GET", "/api/ams/agents", "Bearer private-next-token")]
    finally:
        sdk.close()
    assert first._client.is_closed is True
    assert client._client.is_closed is True


def test_close_preserves_a_user_replacement_for_a_materialized_attribute():
    from healthcloud import HCSDK

    sdk = HCSDK()
    owned = sdk.ams_admin
    replacement = object()
    sdk.ams_admin = replacement

    sdk.close()

    assert owned._client.is_closed is True
    assert sdk.ams_admin is replacement


def test_the_facade_still_refuses_unknown_attributes():
    import pytest

    from healthcloud import HCSDK

    sdk = HCSDK()
    try:
        with pytest.raises(AttributeError):
            sdk.no_such_client
    finally:
        sdk.close()


def test_importing_the_connectors_package_imports_no_vendor_module():
    loaded = _loaded_connector_modules("import healthcloud.connectors")
    assert _vendor_modules(loaded) == set(), loaded
    assert loaded == ["healthcloud.connectors"], loaded


def test_importing_the_connectors_namespace_imports_no_vendor_module():
    loaded = _loaded_connector_modules("from healthcloud.connectors.namespace import ConnectorsNamespace")
    assert _vendor_modules(loaded) == set(), loaded


def test_touching_one_connector_imports_only_that_connector():
    loaded = _loaded_connector_modules(
        "import healthcloud.connectors\n"
        "assert healthcloud.connectors.CalClient.__module__ == 'healthcloud.connectors.cal.client'\n"
    )
    assert "healthcloud.connectors.cal.client" in loaded, loaded
    assert _vendor_modules(loaded) == {"cal"}, loaded


def test_importing_a_connector_model_does_not_import_a_vendor_client():
    loaded = _loaded_connector_modules("from healthcloud.connectors.models import ConnectorResponse")
    assert _vendor_modules(loaded) == set(), loaded


def test_the_connectors_package_advertises_its_surface_in_dir_without_importing_it():
    output = _run(
        """
        import sys
        import healthcloud.connectors as connectors

        print(sorted(set(connectors.__all__) - set(dir(connectors))))
        print(sorted(name for name in sys.modules if name.startswith("healthcloud.connectors")))
        """
    )
    missing, loaded = output.strip().splitlines()
    assert missing == "[]", missing
    assert ast.literal_eval(loaded) == ["healthcloud.connectors"], loaded


def test_every_connectors_export_still_resolves_to_its_defining_module():
    import healthcloud.connectors as connectors
    from healthcloud.connectors.anthropic import client as anthropic_client
    from healthcloud.connectors.cal import client as cal_client
    from healthcloud.connectors.models import ConnectorListResponse, ConnectorResponse
    from healthcloud.connectors.namespace import ConnectorsNamespace

    missing = [name for name in connectors.__all__ if not hasattr(connectors, name)]
    assert missing == []
    assert len(connectors.__all__) == 36, connectors.__all__
    assert connectors.CalClient is cal_client.CalClient
    assert connectors.AnthropicClient is anthropic_client.AnthropicClient
    assert connectors.ConnectorResponse is ConnectorResponse
    assert connectors.ConnectorListResponse is ConnectorListResponse
    assert connectors.ConnectorsNamespace is ConnectorsNamespace


def test_the_connectors_package_still_exposes_its_submodules_as_attributes():
    """The eager package imported every submodule, so ``connectors.models`` was a name."""
    loaded = _loaded_connector_modules(
        "import healthcloud.connectors as connectors\n"
        "assert connectors.models.ConnectorResponse.__name__ == 'ConnectorResponse'\n"
    )
    # Only the submodule that was asked for, and nothing else in the vendor graph.
    assert _vendor_modules(loaded) == set(), loaded

    import healthcloud.connectors as connectors
    from healthcloud.connectors.cal import client as cal_client
    from healthcloud.connectors.factory import ConnectorFactory
    from healthcloud.connectors.models import ConnectorResponse

    assert connectors.models.ConnectorResponse is ConnectorResponse
    assert connectors.factory.ConnectorFactory is ConnectorFactory
    assert connectors.cal.client.CalClient is cal_client.CalClient


def test_the_namespace_module_still_reexports_what_its_eager_imports_bound():
    """``namespace`` used to re-export every vendor client and ``ConnectorFactory``."""
    loaded = _loaded_connector_modules(
        "from healthcloud.connectors.namespace import AnthropicClient, ConnectorFactory\n"
        "assert AnthropicClient.__module__ == 'healthcloud.connectors.anthropic.client'\n"
    )
    assert _vendor_modules(loaded) == {"anthropic"}, loaded

    from healthcloud.connectors import namespace as namespace_module
    from healthcloud.connectors.anthropic.client import AnthropicClient
    from healthcloud.connectors.factory import ConnectorFactory
    from healthcloud.connectors.zus.client import ZusClient

    assert namespace_module.AnthropicClient is AnthropicClient
    assert namespace_module.ZusClient is ZusClient
    assert namespace_module.ConnectorFactory is ConnectorFactory


def test_the_connectors_package_still_refuses_unknown_attributes():
    import pytest

    import healthcloud.connectors

    with pytest.raises(AttributeError):
        healthcloud.connectors.no_such_client


def test_the_namespace_module_star_import_still_yields_its_eager_surface():
    """``import *`` cannot reach ``__getattr__``, so the surface needs an ``__all__``.

    Without one, the 33 classes this module is *made of* would silently disappear from
    a star import while names it never bound (from the parent package's fallback) appear.
    """
    output = _run(
        """
        bound = {}
        exec("from healthcloud.connectors.namespace import *", bound)
        print(sorted(name for name in bound if not name.startswith("__")))
        """
    )
    assert ast.literal_eval(output.strip().splitlines()[-1]) == sorted(NAMESPACE_STAR_NAMES), output


def test_the_namespace_module_advertises_its_own_all_not_the_packages():
    """`namespace.__all__` is this module's surface, and reading it imports no vendor."""
    output = _run(
        """
        import sys
        import healthcloud.connectors as connectors
        from healthcloud.connectors import namespace

        print(sorted(namespace.__all__))
        print(namespace.__all__ == connectors.__all__, namespace.__all__ is connectors.__all__)
        print(sorted(name for name in sys.modules if name.startswith("healthcloud.connectors")))
        """
    )
    advertised, shared, loaded = output.strip().splitlines()
    assert ast.literal_eval(advertised) == sorted(NAMESPACE_STAR_NAMES), advertised
    assert shared == "False False", shared
    assert ast.literal_eval(loaded) == [
        "healthcloud.connectors",
        "healthcloud.connectors.namespace",
    ], loaded


def test_the_namespace_module_refuses_names_its_eager_imports_never_bound():
    """The old fallback forwarded *any* unknown name to the parent package."""
    import pytest

    from healthcloud.connectors import namespace as namespace_module

    for name in ("ConnectorResponse", "ConnectorListResponse", "ConnectorClient", "NoSuchConnector"):
        with pytest.raises(AttributeError, match="healthcloud.connectors.namespace"):
            getattr(namespace_module, name)


def test_the_namespace_module_dir_advertises_only_names_that_resolve():
    import healthcloud.connectors.namespace as namespace_module

    assert set(NAMESPACE_STAR_NAMES) <= set(dir(namespace_module))
    missing = [name for name in dir(namespace_module) if not hasattr(namespace_module, name)]
    assert missing == []


def test_the_namespace_module_still_exposes_its_connector_factories():
    import pytest

    from healthcloud.connectors import namespace as namespace_module
    from healthcloud.connectors.factory import ConnectorFactory
    from healthcloud.connectors.namespace import AnthropicConnector, ConnectorsNamespace, ZusConnector

    assert issubclass(AnthropicConnector, ConnectorFactory)
    assert issubclass(ZusConnector, ConnectorFactory)
    assert ConnectorsNamespace is not None
    with pytest.raises(AttributeError):
        namespace_module.NoSuchConnector


def test_the_connectors_namespace_still_builds_every_vendor_factory():
    from healthcloud import HCSDK
    from healthcloud.connectors.factory import ConnectorFactory

    sdk = HCSDK(access_token="private-token")
    try:
        factories = {name for name, value in vars(sdk.connectors).items() if isinstance(value, ConnectorFactory)}
    finally:
        sdk.close()
    assert factories == set(VENDOR_MODULES), sorted(factories)
