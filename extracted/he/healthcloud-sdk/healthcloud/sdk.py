"""The ``HCSDK`` facade.

Clients are imported and constructed on first attribute access. Constructing the
facade used to import and build all nineteen clients (and through them every
connector client and generated model, ~1.7s of CPU), which every ``hc`` process
paid even when it only needed one service. The public attributes, constructor
arguments and ``set_access_token`` behave as before. ``close`` closes clients
that were used and clears their materialized attributes, so later access builds
fresh clients with the current configuration.

Each ``_build_<attribute>`` method owns one explicit ``self.<attribute> =
<Client>(...)`` assignment, so the SDK surface extractor still reads the access
paths (``ams_admin``, ``ams_admin.sessions``, ...) from the AST as before.
"""

from __future__ import annotations

from collections.abc import Mapping
from threading import RLock
from typing import Any

from .config import Environment, HCSDKConfig, ServiceName, resolve_base_url


class HCSDK:
    def __init__(
        self,
        environment: Environment = "dev",
        tenant_id: str | None = None,
        access_token: str | None = None,
        timeout: float = 30.0,
        connectors_gateway_url: str | None = None,
        mcp_base_url_override: str | None = None,
        ams_base_url_override: str | None = None,
        *,
        base_url_overrides: Mapping[ServiceName, str] | None = None,
    ):
        self.config = HCSDKConfig(
            environment=environment,
            tenant_id=tenant_id,
            access_token=access_token,
            timeout=timeout,
            connectors_gateway_url=connectors_gateway_url,
            ams_base_url_override=ams_base_url_override,
            mcp_base_url_override=mcp_base_url_override,
            base_url_overrides={} if base_url_overrides is None else base_url_overrides,
        )
        self._urls = dict(self.config.base_url_overrides)
        # Kept so a client built later is constructed with the same arguments, and
        # with a token that set_access_token() changed after construction.
        self._params: dict[str, Any] = dict(
            environment=environment,
            tenant_id=tenant_id,
            access_token=access_token,
            timeout=timeout,
            connectors_gateway_url=connectors_gateway_url,
            mcp_base_url_override=mcp_base_url_override,
            ams_base_url_override=ams_base_url_override,
        )
        self._clients: dict[str, Any] = {}
        self._client_lock = RLock()

    def _base_url(self, service: ServiceName) -> str:
        return self._urls.get(service) or resolve_base_url(self._params["environment"], service)

    def __getattr__(self, name: str) -> Any:
        """Build a client on first access; everything else stays an AttributeError."""
        if name.startswith("_"):
            raise AttributeError(name)
        try:
            builder = getattr(type(self), f"_build_{name}")
        except AttributeError:
            raise AttributeError(f"{type(self).__name__!r} object has no attribute {name!r}") from None
        with self._client_lock:
            # Another caller may have built or replaced the attribute while
            # this missing-attribute access waited for construction ownership.
            if name in self.__dict__:
                return self.__dict__[name]
            client = builder(self)
            self._clients[name] = client
            return client

    def _build_ams(self) -> Any:
        from .clients.ams import AmsClient

        params = self._params
        self.ams = AmsClient(params["environment"], params["timeout"], base_url_override=self._base_url("ams"))
        return self.ams

    def _build_ams_admin(self) -> Any:
        from .clients.ams_admin import AmsAdminClient

        params = self._params
        self.ams_admin = AmsAdminClient(
            params["environment"],
            params["access_token"],
            params["timeout"],
            base_url_override=self._base_url("ams"),
        )
        return self.ams_admin

    def _build_patient(self) -> Any:
        from .clients.patient import PatientClient

        params = self._params
        self.patient = PatientClient(
            params["environment"],
            params["tenant_id"],
            params["access_token"],
            params["timeout"],
            base_url_override=self._base_url("patient"),
        )
        return self.patient

    def _build_fieldagent(self) -> Any:
        from .clients.fieldagent import FieldAgentClient

        params = self._params
        self.fieldagent = FieldAgentClient(
            params["environment"],
            params["tenant_id"],
            params["access_token"],
            params["timeout"],
            base_url_override=self._base_url("fieldagent"),
        )
        return self.fieldagent

    def _build_vitals(self) -> Any:
        from .clients.vitals import VitalsClient

        params = self._params
        self.vitals = VitalsClient(
            params["environment"], params["access_token"], params["timeout"], base_url_override=self._base_url("vitals")
        )
        return self.vitals

    def _build_diagnostics(self) -> Any:
        from .clients.diagnostics import DiagnosticsClient

        params = self._params
        self.diagnostics = DiagnosticsClient(
            params["environment"],
            params["access_token"],
            params["timeout"],
            base_url_override=self._base_url("diagnostics"),
        )
        return self.diagnostics

    def _build_mcp(self) -> Any:
        from .clients.mcp import MCPClient

        params = self._params
        self.mcp = MCPClient(
            params["environment"],
            params["access_token"],
            params["timeout"],
            base_url_override=self._base_url("mcp"),
        )
        return self.mcp

    def _build_assistant(self) -> Any:
        from .clients.assistant import AssistantClient

        params = self._params
        self.assistant = AssistantClient(
            params["environment"], params["timeout"], base_url_override=self._base_url("patient")
        )
        return self.assistant

    def _build_communications(self) -> Any:
        from .clients.communications import CommunicationsClient

        params = self._params
        self.communications = CommunicationsClient(
            params["environment"],
            params["access_token"],
            params["timeout"],
            base_url_override=self._base_url("patient"),
        )
        return self.communications

    def _build_connectivity(self) -> Any:
        from .clients.stub import ConnectivityClient

        params = self._params
        self.connectivity = ConnectivityClient(
            params["environment"], params["access_token"], params["timeout"], base_url_overrides=self._urls
        )
        return self.connectivity

    def _build_appointments(self) -> Any:
        from .clients.appointments import AppointmentsClient

        params = self._params
        self.appointments = AppointmentsClient(
            params["environment"],
            params["access_token"],
            params["timeout"],
            base_url_override=self._base_url("appointments"),
        )
        return self.appointments

    def _build_person(self) -> Any:
        from .clients.person import PersonClient

        params = self._params
        self.person = PersonClient(
            params["environment"],
            params["tenant_id"],
            params["access_token"],
            params["timeout"],
            base_url_override=self._base_url("person"),
        )
        return self.person

    def _build_provider(self) -> Any:
        from .clients.provider import ProviderClient

        params = self._params
        self.provider = ProviderClient(
            params["environment"],
            params["tenant_id"],
            params["access_token"],
            params["timeout"],
            base_url_override=self._base_url("provider"),
        )
        return self.provider

    def _build_graph(self) -> Any:
        from .clients.graph import GraphClient

        params = self._params
        self.graph = GraphClient(
            params["environment"], params["access_token"], params["timeout"], base_url_override=self._base_url("graph")
        )
        return self.graph

    def _build_analytics(self) -> Any:
        from .clients.analytics import AnalyticsClient

        params = self._params
        self.analytics = AnalyticsClient(
            params["environment"],
            params["access_token"],
            params["timeout"],
            base_url_override=self._base_url("analytics"),
        )
        return self.analytics

    def _build_ehr(self) -> Any:
        from .clients.ehr import EhrClient

        params = self._params
        self.ehr = EhrClient(
            params["environment"], params["access_token"], params["timeout"], base_url_override=self._base_url("ehr")
        )
        return self.ehr

    def _build_rppg(self) -> Any:
        from .clients.stub import StubServiceClient

        params = self._params
        self.rppg = StubServiceClient(
            params["environment"], "rppg", params["timeout"], base_url_override=self._base_url("rppg")
        )
        return self.rppg

    def _build_session(self) -> Any:
        from .clients.stub import StubServiceClient

        params = self._params
        self.session = StubServiceClient(
            params["environment"], "session", params["timeout"], base_url_override=self._base_url("session")
        )
        return self.session

    def _build_telehealth(self) -> Any:
        from .clients.telehealth import TelehealthClient

        params = self._params
        self.telehealth = TelehealthClient(
            params["environment"],
            params["access_token"],
            params["timeout"],
            base_url_override=self._base_url("telehealth"),
        )
        return self.telehealth

    def _build_connectors(self) -> Any:
        from .connectors.namespace import ConnectorsNamespace

        params = self._params
        gateway_url = self._base_url("connectors")
        self.connectors = ConnectorsNamespace(
            gateway_url, access_token=params["access_token"], timeout=params["timeout"]
        )
        return self.connectors

    def set_access_token(self, token: str | None) -> None:
        self.config.access_token = token
        self._params["access_token"] = token
        for client in self._clients.values():
            client.set_access_token(token)

    def close(self) -> None:
        """Close owned clients; later access lazily rebuilds them."""
        for name, client in self._clients.items():
            client.close()
            if self.__dict__.get(name) is client:
                self.__dict__.pop(name, None)
        self._clients.clear()

    def __enter__(self) -> HCSDK:
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        self.close()
