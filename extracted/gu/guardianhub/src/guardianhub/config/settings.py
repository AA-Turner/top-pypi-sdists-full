"""Core settings for the GuardianHub Foundation SDK."""
from __future__ import annotations

import json
import logging
import os
from functools import lru_cache
from pathlib import Path
from typing import Dict, Any, Optional, List

from pydantic import BaseModel, Field, ConfigDict
from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from guardianhub import DEFAULT_SYSTEM_TENANT_ID
from pydantic import BaseModel, Field, field_validator
# Import version from the version file
from guardianhub._version import __version__
# Set up logger for configuration loading
config_logger = logging.getLogger(__name__)

def _load_config_defaults(env: str = None) -> dict:
    """Load configuration defaults from JSON files based on environment."""
    config_logger.info(f"Loading configuration for environment: {env}")

    config_dir = Path(__file__).parent
    possible_files = [f"config_{env}.json", "config_dev.json", "config_development.json"]

    config_data = {}

    for filename in possible_files:
        config_path = config_dir / filename
        if config_path.exists():
            try:
                with open(config_path) as f:
                    config_data = json.load(f)
                    config_logger.info(f"Loaded config from {filename}")
                    break
            except Exception as e:
                config_logger.warning(f"Failed to load {filename}: {e}")
                continue

    return config_data

# --- Pydantic Models for Configuration Sections ---

DEFAULT_MODEL_KEYS: Dict[str, str] = {
    "dispatch": "judge",            # sutram: which agents run the mission (DispatchManifest)
    "risk": "judge",                # specialist risk gate before execution (RiskAnalysisReport)
    "blueprint": "reasoning-heavy", # mission blueprint design (MissionBlueprintDNA)
    "reflection": "fast-cloud",     # post-mission critique (ReflectionCritique)
    "debrief": "fast-cloud",        # end-of-mission summary (MissionDebriefReport)
    "keywords": "fast-cloud",       # memory keyword extraction (KeywordList)
    "compliance": "fast-cloud",     # pass/fail compliance check (ComplianceValidation)
}


# Log line patterns by name, read with guardianhub.clients.log_reader.log_filter. Any log source, so plain regular
# expressions (Python and RE2). Override one with GH_LOGS__FILTERS__<NAME>.
DEFAULT_LOG_FILTERS: Dict[str, str] = {
    # fatal/panic/critical too: Postgres reports its errors as "FATAL:" with no "error" in the line
    "error": r"(?i)error|exception|failed|fatal|panic|critical|keyerror|oom",
    # Lines that only quote an error: INFO/DEBUG lines (guardianhub "[ts] INFO:", uvicorn "INFO:", logfmt
    # "level=info") and the continuation lines of multi-line INFO messages (markdown tables and bullets, step-summary
    # boxes, callback payloads). Read as errors, they raised incidents about the agents' own narration (aiops: 51
    # missions). ERROR/FATAL/WARNING lines, tracebacks and bare "XError: ..." lines still match.
    "narration": (r"^(\[[^\]]*\] )?(INFO|DEBUG)\b|level=(info|debug)\b"
                  r"|^\s*([|•>#*┏┃┗╔║╚]|- |Callback payload|PROPOSED PLAN)"),
    # The platform's own trace/metric/log export failures: not incidents in the service that logs them (25 Nov 2026:
    # ~1,700 lines and the largest incident family)
    "self_telemetry": r"opentelemetry\.exporter\.otlp|Failed to export (spans|metrics|logs)",
    # Agents and the orchestrator quoting the incident they are working on
    "mission_echo": (r"LOKI_TELEMETRY-|INC-CNN-|Error Signature|Detected Bottlenecks|mission_board|sub_objective"
                     r"|Operator instruction"),
    # A call that was cut off or never reached the other end, as happens while that is being replaced
    "interrupted": (r"(?i)connect(ion)?\s?(error|refused|reset|closed|failed|call failed|attempts failed|timeout)"
                    r"|failed to connect|can.?t (reach|connect)|cannot connect|unreachable|refused|broken pipe|timed? ?out"
                    r"|disconnected|connection.{0,30}(closed|lost|terminated)|service (unavailable|restart)"
                    r"|\b50[234]\b|bad gateway|shutting down|no route to host|unexpected eof"),
    # A dependency's lines that can explain a caller's error at the same second
    "dependency_error": r"(?i)error|fatal|panic|refused|timeout|terminat|reset|unavailable|too many|shutting down",
}


class LogSettings(BaseModel):
    source: str = "loki"  # where workloads' logs are read from; names a reader in guardianhub.clients.log_reader
    filters: Dict[str, str] = Field(default_factory=lambda: dict(DEFAULT_LOG_FILTERS))


# Where rollouts are read (guardianhub.clients.rollouts): Prometheus queries over kube-state-metrics, $placeholders.
# Another cluster's names for the same facts go in GH_ROLLOUTS__QUERIES (JSON; merged over these by name).
DEFAULT_ROLLOUT_QUERIES: Dict[str, str] = {
    # the pods' addresses behind a Service lately (a pod being replaced has none at that moment): label ip
    "addresses": 'max by (ip) (last_over_time(kube_endpoint_address{namespace="$namespace", endpoint="$service"}[2h]))',
    # the Service that has a cluster IP: labels namespace, service
    "cluster_ip": 'max by (namespace, service) (last_over_time(kube_service_info{cluster_ip="$ip"}[10m]))',
    # the ReplicaSet of the pods that had these addresses: labels namespace, created_by_name
    "pods": ('max by (namespace, created_by_name) (last_over_time(kube_pod_info{created_by_kind="ReplicaSet", '
             'pod_ip=~"$ips"}[2h]))'),
    # when each version of a deployment was made (a rollout or a requested restart makes one): value = epoch seconds
    "created": 'max by (replicaset) (last_over_time(kube_replicaset_created{namespace="$namespace", '
               'replicaset=~"$workload-[a-z0-9]+"}[$window]))',
    # how many replicas are not available
    "unavailable": 'max(kube_deployment_status_replicas_unavailable{namespace="$namespace", deployment="$workload"})',
}


class RolloutSettings(BaseModel):
    enabled: bool = True
    url: str = "http://kube-prometheus-kube-prome-prometheus.monitoring.svc.cluster.local:9090"  # endpoints.PROMETHEUS_URL wins
    queries: Dict[str, str] = Field(default_factory=lambda: dict(DEFAULT_ROLLOUT_QUERIES))
    max_minutes: float = 15     # a rollout that takes longer excuses nothing: it is a fault itself
    grace_s: float = 45         # the old pod's last calls end after the new one is ready
    after_minutes: float = 20   # an error that starts within this time after a rollout may come from the new version


class ServiceInfo(BaseModel):
    name: str = "guardianhub-service"
    version: str = "0.0.1"
    environment: str = "development"
    sdk_version: str = __version__
    id: str = "guardian-01"
    host: str = "0.0.0.0"
    port: int = 8001
    default_model_key: str = "judge"
    # LLM model group (LiteLLM model_name) per task. Tasks not listed use default_model_key. Override one task
    # with GH_SERVICE__MODEL_KEYS__<TASK>=<group> (or the service section in Vault / config).
    #   judge            DGX (local), cloud only on outage: decisions that steer a mission
    #   reasoning-heavy  balanced cloud reasoning pool: rare, design-level work
    #   fast-cloud       balanced free-tier pool: background work nobody waits on
    model_keys: Dict[str, str] = Field(default_factory=lambda: dict(DEFAULT_MODEL_KEYS))

class LoggingSettings(BaseModel):
    level: str = "INFO"
    format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

class ModelConfig(BaseModel):
    model_name: str
    provider: str = "OPENAI"
    base_url: str
    api_key: str = "your-api-key-here"
    temperature: float = 0.1
    max_tokens: int = 2048
    streaming: bool = False
    headers: Dict[str, str] = {}
    model_kwargs: Dict[str, Any] = {}

class LLMSettings(BaseModel):
    model_configs: Dict[str, ModelConfig] = Field(default_factory=dict)
    def get_config(self, key: str = "default") -> ModelConfig:
        return self.model_configs.get(key, self.model_configs.get("default"))

class CredentialConfig(BaseModel):
    model_config = ConfigDict(extra="allow")
    def __init__(self, **data):
        processed_data = {k.upper(): v for k, v in data.items()}
        super().__init__(**processed_data)
    def get(self, key: str, default: Any = None) -> Any:
        return getattr(self, key.upper(), default)

class VaultSettings(BaseModel):
    url: str = "http://vault.vault.svc.cluster.local:8200"
    token: Optional[str] = None  # VAULT_TOKEN / GH_VAULT__TOKEN; in-cluster, Kubernetes auth (GH_VAULT__ROLE)
    mount_point: str = "secret"
    enabled: bool = False

class SpecialistSettings(BaseModel):
    agent_name: str = "specialist-default"
    agent_domain: str = "infrastructure"
    capabilities: List[str] = Field(default_factory=list)
    hop_limit: int = 3
    callback_timeout: int = 300
    task_queue: str = "acme-corp-specialist-queue"

    def __init__(self, **data):
        processed_data = {k.replace('-', '_'): v for k, v in data.items()}
        super().__init__(**processed_data)

class ServiceEndpoints(BaseModel):
    model_config = ConfigDict(extra="allow")
    ENVIRONMENT: str = "development"
    CONSUL_HTTP_ADDR: str = "http://consul-server.consul.svc.cluster.local:8500"
    LLM_URL: str = "http://litellm-proxy.yantram-mind.svc.cluster.local:4000"
    GRAPH_DB_URL: str = "http://graph-db-service.yantram-core.svc.cluster.local:8009"
    LANGFUSE_HOST: str = "http://langfuse-web.yantram-obs.svc.cluster.local:3000"
    POSTGRES_URL: str = ""  # Vault core/postgres_cred
    TEXT_EMBEDDING_SERVICE_URL: str = "http://text-embedding-service.yantram-mind.svc.cluster.local:8010"
    TOOL_REGISTRY_URL: str = "http://localhost:8000"
    TOOL_EXECUTOR_URL: str = "http://localhost:8003"
    VECTOR_SERVICE_URL: str = "http://vector-db-service.yantram-well.svc.cluster.local:8005"
    TEMPORAL_HOST_URL: str = "guardianhub-temporal-frontend.yantram-well.svc.cluster.local:7233"
    SUTRAM_CALLBACK_URL: str = "http://sutram-ai-host-service.yantram-core.svc.cluster.local:8001/api/v1/agent/callback"
    SUTRAM_RESUME_URL: str = "http://sutram-ai-host-service.yantram-core.svc.cluster.local:8001/api/v1/chat/resume"
    SUTRAM_BASE_URL: str = "http://sutram-ai-host-service.yantram-core.svc.cluster.local:8001"
    # Sutram's base URL; callers append the paths below (SUTRAM_CHAT_COMPLETIONS, ...), never a full per-path URL.
    SUTRAM_SERVICE_URL: str = "http://sutram-ai-host-service.yantram-core.svc.cluster.local:8001"
    SUTRAM_CHAT_STREAM: str = "/api/v1/chat/stream"
    SUTRAM_CHAT_COMPLETIONS: str = "/api/v1/chat/completions"
    SUTRAM_CHAT_RESUME: str = "/api/v1/chat/resume"
    SUTRAM_CHAT_CALLBACK: str = "/api/v1/agent/callback"
    VAULT_MANAGER_URL: str = "http://vault.vault.svc.cluster.local:8200"
    CLASSIFICATION_SERVICE_URL: str = "http://localhost:8000/v1/agent/callback"
    METADATA_EXTRACTION_SERVICE_URL: str = "http://localhost:8000/v1/agent/callback"
    PAPERLESS_SERVICE_URL: str = "http://localhost:8000/v1/agent/callback"

    def __init__(self, **data):
        # Merge defaults with runtime data (case-insensitive)
        super().__init__(**{k.upper(): v for k, v in data.items()})

    def get(self, key: str, default: Any = None) -> Any:
        return getattr(self, key.upper(), default)

class VectorSettings(BaseModel):
    vector_collection_name: str = "mission_templates"
    default_collection: str = "mission_templates"
    max_document_length: int = 100000
    max_query_length: int = 1000
    health_check_interval: int = 30
    circuit_breaker_timeout: int = 60
    circuit_breaker_threshold: int = 5
    max_retries: int = 3
    retry_delay: float = 1.0
    max_batch_size: int = 100
    additional_collections: List[str] = Field(default_factory=lambda: ["ace_context_bullets", "episodes", "lessons", "cmdb_reconciliation_audit","sutram_tools","mission_taxonomy"])

    # 🎯 The Universal Immunization Guard: Automatically cast dynamic inputs
    @field_validator("max_retries", "circuit_breaker_threshold", "max_document_length", "max_batch_size", mode="before")
    @classmethod
    def coerce_integers(cls, v):
        return int(v) if v is not None else v

    @field_validator("retry_delay", "circuit_breaker_timeout", mode="before")
    @classmethod
    def coerce_floats(cls, v):
        return float(v) if v is not None else v

class DBSettings(BaseModel):
    db_host: str = "postgres-db-service.yantram-well.svc.cluster.local"
    db_name: str = "db_guardian_tenant_master"
    db_password: str = ""  # secrets: Vault core/postgres_cred, or GH_DB__* env
    db_port: str = "5432"
    db_username: str = "adminuser"
    master_tenant_db: str = "db_guardian_tenant_master"
    master_db_admin: str = "adminuser"
    master_db_admin_password: str = ""
    master_tenant_admin: str = "tenantuser"
    master_tenant_admin_password: str = ""
    db_ssl_mode: str = "disable"

class RedisSettings(BaseModel):
    host: str = "yantram-redis-service.yantram-well.svc.cluster.local"
    password: str = ""  # Vault or GH_REDIS__PASSWORD
    port: str = "6379"

# --- Main Settings Class ---

class CoreSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="GH_",
        env_nested_delimiter="__",
        extra="allow",
        arbitrary_types_allowed=True
    )
    vault: VaultSettings = Field(default_factory=VaultSettings)
    specialist: SpecialistSettings = Field(default_factory=SpecialistSettings)
    service: ServiceInfo = Field(default_factory=ServiceInfo)
    logging: LoggingSettings = Field(default_factory=LoggingSettings)
    llm: LLMSettings = Field(default_factory=LLMSettings)
    # 🎯 FIX: Restored clean callable factory reference
    endpoints: ServiceEndpoints = Field(default_factory=ServiceEndpoints)
    credentials: CredentialConfig = Field(default_factory=CredentialConfig)
    vector: VectorSettings = Field(default_factory=VectorSettings)
    db: DBSettings = Field(default_factory=DBSettings)
    redis: RedisSettings = Field(default_factory=RedisSettings)
    logs: LogSettings = Field(default_factory=LogSettings)
    rollouts: RolloutSettings = Field(default_factory=RolloutSettings)

    @model_validator(mode="before")
    @classmethod
    def _bootstrap_config(cls, data: Any) -> Any:
        """
        🚀 THE HIGH-PRECEDENCE BOOTSTRAP LAYER:
        Forces system environment variables to overwrite static JSON data maps.
        """
        config_logger.info("🎬 [BOOTSTRAP] Initializing Foundation SDK Configuration Bootstrap...")

        # 1. Fall back gracefully to active environment profile context clues
        if isinstance(data, dict):
            # Check for passed dictionary or environment variables
            service_dict = data.get("service", {})
            env = (
                    service_dict.get("environment") or
                    os.environ.get("GH_SERVICE__ENVIRONMENT") or
                    os.environ.get("ENVIRONMENT") or
                    "development"
            )

        config_logger.info(f"🎬 [BOOTSTRAP] Initializing for: [{env.upper()}]")

        # 2. Extract baseline fallback file properties
        config_logger.debug("📖 [BOOTSTRAP] Ingesting filesystem baseline defaults...")
        config_data = _load_config_defaults(env) or {}
        # The environment the config was loaded for is the service's environment unless GH_SERVICE__ENVIRONMENT
        # says otherwise: a deployment that sets only ENVIRONMENT=prod was reported as "development" (trace labels,
        # banner, /health) because service.environment kept its model default.
        config_data.setdefault("service", {}).setdefault("environment", env)

        # 3. Vault coordinates: HashiCorp's own variable names count too (never a token in code)
        vault_override_url = os.environ.get("VAULT_ADDR") or os.environ.get("GH_VAULT__URL")
        vault_override_token = os.environ.get("VAULT_TOKEN") or os.environ.get("GH_VAULT__TOKEN")
        config_data.setdefault("vault", {})
        config_data["vault"].pop("token", None)  # a token in a packaged config file is a leaked token
        if vault_override_url:
            config_data["vault"]["url"] = vault_override_url
        if vault_override_token:
            config_data["vault"]["token"] = vault_override_token

        # 4. Vault system layer: credentials and URLs come from Vault, not from code or deployment env
        #    (see config/vault_source.py; tenant-specific values are read per tenant, later)
        from guardianhub.config.vault_source import bootstrap_layer, deep_merge
        vault_layer = bootstrap_layer()
        if vault_layer:
            config_data = deep_merge(config_data, vault_layer)

        # 5. Environment / .env on top, key by key. A plain {**file, **env} made one GH_ENDPOINTS__X replace the
        #    whole endpoints section, which is why deployments restated every URL.
        if isinstance(data, dict):
            config_logger.debug(f"🔄 [BOOTSTRAP] Env/.env sections overriding: {sorted(data.keys())}")
            return deep_merge(config_data, data)

        config_logger.warning(
            "⚠️ [BOOTSTRAP] Incoming runtime data layout was not a dictionary. Returning fallback file values.")
        return config_data

    def apply_environment_overrides(self) -> None:
        """
        🚀 THE ULTIMATE ZERO-MAINTENANCE ENGINE (PROPERLY TYPED)
        Dynamically extracts active configurations from the environment,
        deep-merges them with current states, and forces a recursive pass
        through Pydantic's native validation layer to eliminate raw dict leaks.
        """
        config_logger.debug("🛡️ [OVERRIDE ENGINE] Dynamically extracting active environment variables...")

        def deep_update(mapping: dict, overrides: dict) -> dict:
            """Recursively updates nested dictionaries to prevent wiping out sibling fields."""
            for k, v in overrides.items():
                if isinstance(v, dict) and k in mapping and isinstance(mapping[k], dict):
                    mapping[k] = deep_update(mapping[k], v)
                else:
                    mapping[k] = v
            return mapping

        try:
            from pydantic_settings.sources import EnvSettingsSource

            # 1. Extract values using Pydantic's native EnvSettingsSource directly
            env_source = EnvSettingsSource(settings_cls=self.__class__)
            env_settings = env_source()  # Structured dictionary parsed from env flags

            config_logger.debug(f"🔍 [OVERRIDE ENGINE] Discovered active env sections: {list(env_settings.keys())}")

            # 2. Iterate through sections and enforce strict Pydantic parsing
            for section, values in env_settings.items():
                if hasattr(self, section) and isinstance(values, dict):
                    target_submodel = getattr(self, section)

                    if isinstance(target_submodel, BaseModel):
                        # a. Export a clean dict representation of the current submodel state
                        current_data = target_submodel.model_dump()

                        # b. Deep-merge the fresh environment overrides over the top of it
                        updated_data = deep_update(current_data, values)

                        # c. 🎯 THE MAGIC: Force re-validation through Pydantic's type-coercion engine
                        validated_submodel = target_submodel.__class__.model_validate(updated_data)

                        # d. Safely swap the fully-typed object back into place
                        setattr(self, section, validated_submodel)

                        # Log cleaner tracing (hiding secrets)
                        for key in values.keys():
                            config_logger.debug(
                                f"   ⚓ [Dynamic Override] settings.{section}.{key} -> Coerced & Verified Natively"
                            )
        except Exception as e:
            config_logger.error(f"❌ [OVERRIDE ENGINE FAILURE] Failed to apply runtime environment overrides: {e}",
                                exc_info=True)

@lru_cache()
def get_cached_settings() -> CoreSettings:
    return CoreSettings()


settings: CoreSettings = get_cached_settings()


def model_for(task: str) -> str:
    """The LLM model group for a task (settings.service.model_keys), else settings.service.default_model_key."""
    # Overrides merge over the defaults: GH_SERVICE__MODEL_KEYS__REFLECTION=judge replaces the whole dict in
    # pydantic-settings, which would otherwise send every other task to default_model_key
    keys = {**DEFAULT_MODEL_KEYS, **{str(k).lower(): v for k, v in (settings.service.model_keys or {}).items()}}
    return keys.get(task.lower()) or settings.service.default_model_key
