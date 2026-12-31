import re
import uuid
from datetime import datetime, timezone
from uuid import UUID as UUIDType, uuid4
from enum import Enum
from typing import Union, Optional, Dict, Any, List
from sqlalchemy.orm import synonym
from pydantic import HttpUrl
from sqlalchemy import (
    func, ForeignKey, String, Text, JSON, DateTime, Table,
    BigInteger, Index, Integer, Float, Boolean, TIMESTAMP, Column, UniqueConstraint, Enum as SQLEnum
)
from sqlalchemy.dialects.postgresql import ARRAY, UUID as PG_UUID, JSONB
from sqlalchemy.ext.declarative import as_declarative, declared_attr
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates

from fastapi_users_db_sqlalchemy.access_token import SQLAlchemyBaseAccessTokenTableUUID
from fastapi_users_db_sqlalchemy import (
    SQLAlchemyBaseOAuthAccountTable,
    SQLAlchemyBaseUserTable,
)
from fastapi_users import schemas
from sqlalchemy.sql.ddl import DDL
from sqlalchemy import String, DateTime, ForeignKey, event, DDL
from sqlalchemy.ext.hybrid import hybrid_property

# =====================================================================
# BASE & MIXIN CLASSES
# =====================================================================

@as_declarative()
class Base:
    """Base class for all SQLAlchemy models."""
    id: Any
    __name__: str

    async def to_dict(self) -> dict:
        return {
            c.key: getattr(self, c.key)
            for c in self.__mapper__.columns
        }


class BaseMixin:
    """Base mixin providing UUID primary keys, timestamps, name, title, and description."""
    id: Mapped[UUIDType] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
        unique=True,
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    name: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False,
        index=True,
        doc="Unique programmatic name"
    )

    title: Mapped[Optional[str]] = mapped_column(
        String(500),
        nullable=True,
        doc="Human-readable title"
    )

    description: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        doc="Detailed description"
    )

    @validates('name')
    def validate_name(self, key, name):
        if not name:
            raise ValueError("Name cannot be empty")
        if not re.match(r'^[a-zA-Z0-9_-]+$', name):
            raise ValueError("Name must be URL-safe (letters, numbers, underscores, hyphens only)")
        return name

    @declared_attr
    def __table_args__(cls) -> Any:
        if hasattr(cls, '__mapper_args__') and cls.__mapper_args__.get('polymorphic_identity'):
            return {'extend_existing': True}
        return {}


class BaseMixinNameOptional:
    """Base mixin for models where programmatic name is optional."""
    id: Mapped[UUIDType] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
        unique=True,
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    name: Mapped[Optional[str]] = mapped_column(
        String(255),
        unique=True,
        nullable=True,
        index=True
    )

    title: Mapped[Optional[str]] = mapped_column(
        String(500),
        nullable=True
    )

    description: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True
    )


# --- User Schemas ---

class UserRead(schemas.BaseUser[uuid.UUID]):
    pass


class UserCreate(schemas.BaseUserCreate):
    pass


class UserUpdate(schemas.BaseUserUpdate):
    pass


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc), nullable=False
    )


class OAuthAccount(SQLAlchemyBaseOAuthAccountTable[uuid.UUID], Base):
    __tablename__ = "oauth_account"

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    user_id: Mapped[UUIDType] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False
    )

    user: Mapped["User"] = relationship("User", back_populates="oauth_accounts")


class UserInvitation(Base):
    """
    Invitation for a user to join a tenant. Lives in the master registry DB
    (db_guardian_tenant_master); written by the tenant service.

    Only the SHA-256 of the invite token is stored; the raw token exists only in the email link.

    NOTE: tenant_id intentionally has no ORM ForeignKey to tenants.id. The `tenants` table is
    defined in the tenant service, not in this SDK, so a ForeignKey here would make
    Base.metadata.create_all() fail in every other service. Add the FK in a migration instead.
    """
    __tablename__ = "user_invitations"

    id: Mapped[UUIDType] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    email: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    role_name: Mapped[str] = mapped_column(String(100), nullable=False)
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    invited_by: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    expires_at: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), nullable=False)
    accepted_at: Mapped[Optional[datetime]] = mapped_column(TIMESTAMP(timezone=True), nullable=True)
    revoked_at: Mapped[Optional[datetime]] = mapped_column(TIMESTAMP(timezone=True), nullable=True)
    last_sent_at: Mapped[Optional[datetime]] = mapped_column(TIMESTAMP(timezone=True), nullable=True)
    send_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    @property
    def status(self) -> str:
        """pending | accepted | revoked | expired"""
        if self.accepted_at:
            return "accepted"
        if self.revoked_at:
            return "revoked"
        if self.expires_at and self.expires_at <= datetime.now(timezone.utc):
            return "expired"
        return "pending"


# =====================================================================
# AGENT REGISTRY (master registry DB)
# =====================================================================

AGENT_TIERS = ("system", "product", "operator")


class AgentRegistration(Base):
    """
    Platform-wide catalogue of agent microservices (domain_agents/*). Lives in the master
    registry DB (db_guardian_tenant_master) and is managed by the tenant service.

    Each registered agent gets an API key (sent as X-Agent-Key). Only a SHA-256 hash and a
    short lookup prefix are stored; the raw key is shown once at registration / rotation.

    This is the *service* identity. The per-tenant `agents` table (Agent) keeps the rich
    agent definition (prompts, tools, missions) inside each tenant silo.
    """
    __tablename__ = "agent_registrations"

    id: Mapped[UUIDType] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    # Matches settings.specialist.agent_name (GH_SPECIALIST__AGENT_NAME), e.g. "dhruv-specialist"
    agent_name: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    display_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    domain: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    service_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    task_queue: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    capabilities: Mapped[List[str]] = mapped_column(ARRAY(String), nullable=False, default=list)
    default_config: Mapped[Dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)

    # active | disabled
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="active")
    # Who the agent serves (AGENT_TIERS): system = every active tenant, never offered for selection (Dhruv, consent,
    # onboarding); product = the tenants subscribed to it; operator = the platform-operator tenant only (our own
    # cluster's watchers). Set with the agent's registration, never by a tenant admin.
    tier: Mapped[str] = mapped_column(String(20), nullable=False, default="product", server_default="product")

    api_key_prefix: Mapped[str] = mapped_column(String(16), nullable=False, unique=True, index=True)
    api_key_hash: Mapped[str] = mapped_column(String(64), nullable=False)

    last_seen_at: Mapped[Optional[datetime]] = mapped_column(TIMESTAMP(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc), nullable=False
    )

    subscriptions: Mapped[List["TenantAgentSubscription"]] = relationship(
        "TenantAgentSubscription", back_populates="agent", cascade="all, delete-orphan", lazy="selectin"
    )

    @property
    def is_active(self) -> bool:
        return self.status == "active"


class TenantAgentSubscription(Base):
    """
    Which tenants may use which registered agents (master registry DB).

    tenant_id has no ORM ForeignKey to tenants.id for the same reason as UserInvitation:
    `tenants` is defined in the tenant service, not in this SDK.
    """
    __tablename__ = "tenant_agent_subscriptions"

    id: Mapped[UUIDType] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    agent_id: Mapped[UUIDType] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("agent_registrations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # active | suspended
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="active")
    # Per-tenant overrides merged over AgentRegistration.default_config
    config: Mapped[Dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    subscribed_by: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc), nullable=False
    )

    agent: Mapped["AgentRegistration"] = relationship("AgentRegistration", back_populates="subscriptions", lazy="joined")

    __table_args__ = (
        UniqueConstraint("tenant_id", "agent_id", name="uq_tenant_agent_subscription"),
    )

    @property
    def is_active(self) -> bool:
        return self.status == "active" and self.agent is not None and self.agent.is_active


class TenantUserGrant(Base):
    """
    A tenant admin's grant of one agent to one of the tenant's users (master registry DB), e.g. the tenant's
    self-organization agent. `persona` says the agent keeps a persona prompt for that user
    (Langfuse users/<tenant>/<user_id>/PERSONA), which the prompt manager merges under the tenant's policy.

    user_id is the user's id in the tenant silo; user_email is kept to resolve missions that only carry the email.
    tenant_id has no ORM ForeignKey for the same reason as TenantAgentSubscription.
    """
    __tablename__ = "tenant_user_grants"

    id: Mapped[UUIDType] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    user_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    user_email: Mapped[str] = mapped_column(String(320), nullable=False, index=True)
    agent_id: Mapped[UUIDType] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("agent_registrations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    persona: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    # active | revoked
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="active")
    granted_by: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc), nullable=False
    )

    agent: Mapped["AgentRegistration"] = relationship("AgentRegistration", lazy="joined")

    __table_args__ = (
        UniqueConstraint("tenant_id", "user_id", "agent_id", name="uq_tenant_user_grant"),
    )

    @property
    def is_active(self) -> bool:
        return self.status == "active" and self.agent is not None and self.agent.is_active


# =====================================================================
# ASSOCIATION TABLES
# =====================================================================

gateway_config_user_association = Table(
    "gateway_config_users",
    Base.metadata,
    Column(
        "gateway_config_id",
        PG_UUID(as_uuid=True),
        ForeignKey("gateway_configurations.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "user_id",
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)

gateway_profile_user_association = Table(
    "gateway_profile_users",
    Base.metadata,
    Column(
        "gateway_profile_id",
        PG_UUID(as_uuid=True),
        ForeignKey("gateway_profiles.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "user_id",
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)


# =====================================================================
# SYSTEM USERS & ROLES
# =====================================================================

class Role(Base):
    __tablename__ = "roles"
    id: Mapped[UUIDType] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    users: Mapped[List["User"]] = relationship("User", back_populates="role")

    def __repr__(self):
        return f"<Role(name='{self.name}')>"


class User(SQLAlchemyBaseUserTable[uuid.UUID], Base):
    __tablename__ = "users"

    id: Mapped[UUIDType] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    db_name: Mapped[str] = mapped_column(String(255), nullable=False, default="db_default")

    first_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    last_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    role_id: Mapped[Optional[UUIDType]] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("roles.id"), nullable=True)
    role: Mapped[Optional["Role"]] = relationship("Role", lazy="joined", back_populates="users")

    gateway_configs: Mapped[List["GatewayConfiguration"]] = relationship(
        "GatewayConfiguration",
        secondary=gateway_config_user_association,
        back_populates="assigned_users",
        lazy="selectin"
    )

    gateway_profiles: Mapped[List["GatewayProfile"]] = relationship(
        "GatewayProfile",
        secondary=gateway_profile_user_association,
        back_populates="assigned_users",
        lazy="selectin"
    )

    # RECOMMENDED (Timezone-Aware Standard):
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    # 🟢 FIX: Added lazy="selectin"
    oauth_accounts: Mapped[List[OAuthAccount]] = relationship(
        "OAuthAccount",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    def __repr__(self):
        return f"<User(email='{self.email}', is_superuser={self.is_superuser})>"


class AccessToken(SQLAlchemyBaseAccessTokenTableUUID, Base):
    user_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False
    )


class AgenticStatus(str, Enum):
    DRAFT = "draft"
    PUBLISHED = "published"
    ACTIVE = "published"  # 👈 Alias OR add "active" to SQL enum
    DISABLED = "disabled"

# =====================================================================
# TOOL REGISTRY MODELS
# =====================================================================

class RetryPolicy(Base, BaseMixin):
    __tablename__ = "retry_policies"

    max_attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=3)
    backoff: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    max_delay: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    jitter: Mapped[bool] = mapped_column(Boolean, default=True)


class WorkflowStep(Base, BaseMixin):
    __tablename__ = "workflow_steps"

    tool: Mapped[str] = mapped_column(String(255), nullable=False)
    severity: Mapped[str] = mapped_column(String(50), default="medium")
    timeout_seconds: Mapped[int] = mapped_column(Integer, default=300)
    retry_policy_id: Mapped[Optional[UUIDType]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("retry_policies.id", ondelete="SET NULL")
    )
    parameters: Mapped[Dict[str, Any]] = mapped_column(JSONB, default=dict)
    store_as: Mapped[Optional[str]] = mapped_column(String(255))

    retry_policy: Mapped[Optional["RetryPolicy"]] = relationship("RetryPolicy")


class Tool(Base, BaseMixin):
    __tablename__ = "tools"

    type: Mapped[str] = mapped_column(String(50), nullable=False, doc="Discriminator for polymorphic loading")
    version: Mapped[str] = mapped_column(String(50), default="1.0.0", nullable=False)
    base_url: Mapped[Optional[str]] = mapped_column(String(500))
    external_docs: Mapped[Optional[str]] = mapped_column(String(500))
    auth_schema: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON)
    tags: Mapped[Optional[List[str]]] = mapped_column(ARRAY(String))
    raw_spec: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON)

    constituent_tools: Mapped[List[str]] = mapped_column(
        ARRAY(String),
        nullable=False,
        default=list
    )

    __mapper_args__ = {
        'polymorphic_identity': 'tool',
        'polymorphic_on': 'type'
    }

    async def to_dict(self) -> Dict[str, Any]:
        result = {
            'id': str(self.id),
            'name': self.name,
            'description': self.description,
            'version': self.version,
            'base_url': self.base_url,
            'external_docs': self.external_docs,
            'auth_schema': self.auth_schema,
            'tags': self.tags or [],
            'type': self.type,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'raw_spec': self.raw_spec,
            'operations': [await op.to_dict() for op in self.operations] if hasattr(self, 'operations') else []
        }
        return {k: v for k, v in result.items() if v is not None}


class ToolOperation(Base, BaseMixin):
    __tablename__ = "tool_operations"

    tool_id: Mapped[UUIDType] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("concrete_tools.id", ondelete="CASCADE"),
        nullable=False
    )

    operation_id: Mapped[str] = mapped_column(String(255), nullable=False)
    name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    title: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    method: Mapped[str] = mapped_column(String(10), nullable=False)
    path: Mapped[str] = mapped_column(String(500), nullable=False)
    parameters: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONB)
    request_body: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONB)
    responses: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONB)
    security: Mapped[Optional[List[Dict[str, List[str]]]]] = mapped_column(JSONB)

    concrete_tool: Mapped["ConcreteTool"] = relationship(
        "ConcreteTool",
        back_populates="operations",
        lazy="selectin"
    )

    semantic_workflow_steps: Mapped[List["SemanticWorkflowStep"]] = relationship(
        "SemanticWorkflowStep",
        back_populates="operation",
        cascade="all, delete-orphan"
    )

    async def to_dict(self) -> Dict[str, Any]:
        return {
            'id': str(self.id),
            'tool_id': str(self.tool_id),
            'operation_id': self.operation_id,
            'name': self.name,
            'title': self.title,
            'method': self.method,
            'path': self.path,
            'parameters': self.parameters or {},
            'request_body': self.request_body or {},
            'responses': self.responses or {},
            'security': self.security or [],
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }


class ConcreteTool(Tool):
    __tablename__ = 'concrete_tools'

    __mapper_args__ = {
        'polymorphic_identity': 'CONCRETE',
    }

    id: Mapped[UUIDType] = mapped_column(
        ForeignKey(Tool.id, ondelete="CASCADE"),
        primary_key=True
    )
    operations: Mapped[List["ToolOperation"]] = relationship(
        "ToolOperation",
        back_populates="concrete_tool",
        cascade="all, delete-orphan",
        lazy="selectin"
    )
    connections: Mapped[List["ToolConnection"]] = relationship(
        "ToolConnection",
        back_populates="concrete_tool",
        cascade="all, delete-orphan",
        lazy="selectin"
    )

    @validates('path')
    def validate_path(self, key: str, value: Union[str, HttpUrl]) -> str:
        return str(value) if isinstance(value, HttpUrl) else value

    async def to_dict(self) -> Dict[str, Any]:
        result = await super().to_dict()
        operations = []
        if hasattr(self, 'operations') and self.operations is not None:
            operations = [op.to_dict() if not hasattr(op, 'to_dict') else await op.to_dict()
                          for op in self.operations]

        result.update({'operations': operations})
        return {k: v for k, v in result.items() if v is not None}


class ToolConnection(Base, BaseMixin):
    """
    Per-tenant connection configuration for a ConcreteTool.
    Stores Vault secret references/paths—never raw secrets, keys, or credentials.
    """
    __tablename__ = "tool_connections"
    __table_args__ = (
        UniqueConstraint("tenant_id", "concrete_tool_id", "name", name="uq_tool_connection_tenant_tool_name"),
        {"extend_existing": True},
    )

    name: Mapped[str] = mapped_column(
        String(255),
        unique=False,
        nullable=False,
        index=True,
        doc="Connection name unique within a tenant and concrete tool"
    )

    # tenant_id has no ORM ForeignKey to tenants.id (same reason as UserInvitation:
    # `tenants` is defined in the tenant service, not in this SDK).
    tenant_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    concrete_tool_id: Mapped[UUIDType] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("concrete_tools.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    endpoint_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    auth_type: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    settings: Mapped[Dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)

    # Vault reference only; never store raw secret values in the database
    vault_secret_path: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    vault_secret_key: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    status: Mapped[str] = mapped_column(String(32), nullable=False, default="UNKNOWN", index=True)
    last_tested_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    last_test_http_status: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    last_test_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    created_by: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    updated_by: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    concrete_tool: Mapped["ConcreteTool"] = relationship("ConcreteTool", back_populates="connections", lazy="selectin")

    async def to_dict(self) -> Dict[str, Any]:
        base = await super().to_dict()
        return {
            **base,
            "tenant_id": self.tenant_id,
            "concrete_tool_id": str(self.concrete_tool_id),
            "endpoint_url": self.endpoint_url,
            "auth_type": self.auth_type,
            "settings": self.settings or {},
            "vault_secret_path": self.vault_secret_path,
            "vault_secret_key": self.vault_secret_key,
            "status": self.status,
            "last_tested_at": self.last_tested_at.isoformat() if self.last_tested_at else None,
            "last_test_http_status": self.last_test_http_status,
            "last_test_message": self.last_test_message,
            "created_by": self.created_by,
            "updated_by": self.updated_by,
        }


class SemanticTool(Tool):
    __tablename__ = 'semantic_tools'
    __mapper_args__ = {
        'polymorphic_identity': 'SEMANTIC',
    }

    id: Mapped[UUIDType] = mapped_column(
        ForeignKey(Tool.id, ondelete="CASCADE"),
        primary_key=True
    )

    steps: Mapped[List["SemanticWorkflowStep"]] = relationship(
        "SemanticWorkflowStep",
        back_populates="semantic_tool",
        cascade="all, delete-orphan",
        lazy="selectin",
        order_by="SemanticWorkflowStep.created_at"
    )

    post_process_script_id: Mapped[Optional[UUIDType]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("post_process_scripts.id", ondelete="SET NULL"),
        nullable=True
    )
    post_process_script: Mapped[Optional["PostProcessScript"]] = relationship(
        "PostProcessScript",
        back_populates="semantic_tools",
        lazy="selectin"
    )
    post_process_parameters: Mapped[Optional[Dict[str, Any]]] = mapped_column(
        JSONB,
        nullable=True,
        default=dict
    )

    async def to_dict(self) -> Dict[str, Any]:
        base = await super().to_dict()
        return {
            **base,
            'steps': [await step.to_dict() for step in self.steps],
            'post_process': self.post_process_script.to_dict() if self.post_process_script else None,
            'parameters': self.post_process_parameters
        }


class SemanticWorkflowStep(Base, BaseMixinNameOptional):
    __tablename__ = "semantic_workflow_steps"

    semantic_tool_id: Mapped[UUIDType] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("semantic_tools.id", ondelete="CASCADE"),
        nullable=False
    )
    name: Mapped[Optional[str]] = mapped_column(
        String(255),
        unique=False,
        nullable=True,
        index=True
    )

    operation_id: Mapped[UUIDType] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("tool_operations.id", ondelete="CASCADE"),
        nullable=False
    )

    parameters: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONB)
    store_as: Mapped[Optional[str]] = mapped_column(String(255))

    semantic_tool: Mapped["SemanticTool"] = relationship(
        "SemanticTool",
        back_populates="steps",
        lazy="selectin"
    )

    operation: Mapped["ToolOperation"] = relationship(
        "ToolOperation",
        back_populates="semantic_workflow_steps",
        lazy="joined",
        innerjoin=True
    )

    __table_args__ = (
        UniqueConstraint('semantic_tool_id', 'name', name='_tool_step_uc'),
    )

    async def to_dict(self) -> Dict[str, Any]:
        return {
            "id": str(self.id),
            "name": self.name,
            "operation": self.operation.operation_id if self.operation else None,
            "parameters": self.parameters or {},
            "store_as": self.store_as,
        }


class PostProcessScript(Base, BaseMixin):
    __tablename__ = "post_process_scripts"

    version: Mapped[str] = mapped_column(String(50), default="1.0.0", nullable=False)
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    parameters_schema: Mapped[Dict[str, Any]] = mapped_column(JSONB, default=dict)
    script_content: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    semantic_tools: Mapped[List["SemanticTool"]] = relationship(
        "SemanticTool",
        back_populates="post_process_script"
    )

    __table_args__ = (
        UniqueConstraint('name', 'version', name='_post_process_script_name_version_uc'),
    )

    def to_dict(self, include_content: bool = False) -> dict:
        result = {
            "name": self.name,
            "version": self.version,
            "file_path": self.file_path,
            "parameters_schema": self.parameters_schema,
        }
        if include_content:
            result["script_content"] = self.script_content
        return result


# =====================================================================
# MISSION DNA & AGENT MODELS
# =====================================================================

class MissionDNA(Base, BaseMixin):
    __tablename__ = "mission_dna"

    intent_key: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    aura_data: Mapped[Dict[str, Any]] = mapped_column(JSONB, nullable=False, default={})

    agent_links: Mapped[List["AgentMissionLink"]] = relationship(
        "AgentMissionLink", back_populates="mission_dna"
    )


class AgentMissionLink(Base):
    __tablename__ = "agent_mission_links"

    id: Mapped[UUIDType] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    agent_id: Mapped[UUIDType] = mapped_column(ForeignKey("agents.id", ondelete="CASCADE"), nullable=False)
    mission_dna_id: Mapped[UUIDType] = mapped_column(ForeignKey("mission_dna.id", ondelete="CASCADE"), nullable=False)
    semantic_tool_id: Mapped[UUIDType] = mapped_column(ForeignKey("semantic_tools.id", ondelete="CASCADE"),
                                                       nullable=False)

    local_constraints: Mapped[Optional[str]] = mapped_column(Text)

    agent: Mapped["Agent"] = relationship("Agent", back_populates="mission_links")
    mission_dna: Mapped["MissionDNA"] = relationship("MissionDNA", back_populates="agent_links")
    semantic_tool: Mapped["SemanticTool"] = relationship("SemanticTool")

    __table_args__ = (
        UniqueConstraint('agent_id', 'mission_dna_id', 'semantic_tool_id', name='_agent_mission_tool_uc'),
    )


class Agent(Base, BaseMixin):
    __tablename__ = "agents"

    consul_service_name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    semantic_identity: Mapped[str] = mapped_column(String(255), nullable=False)
    domain: Mapped[str] = mapped_column(String(255), nullable=False, default="Infrastructure")

    system_prompt: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[AgenticStatus] = mapped_column(SQLEnum(AgenticStatus), default=AgenticStatus.DRAFT, nullable=False)

    agent_config: Mapped[Dict[str, Any]] = mapped_column(JSONB, nullable=False, default={})
    memory_config: Mapped[Dict[str, Any]] = mapped_column(JSONB, nullable=False, default={})
    decision_parameters: Mapped[Dict[str, Any]] = mapped_column(JSONB, nullable=False, default={})

    default_tools: Mapped[List[str]] = mapped_column(ARRAY(String), nullable=False, default=[])
    tool_timeouts: Mapped[Dict[str, Any]] = mapped_column(JSONB, nullable=False, default={})

    input_schema: Mapped[Dict[str, Any]] = mapped_column(JSONB, nullable=False, default={})
    output_schema: Mapped[Dict[str, Any]] = mapped_column(JSONB, nullable=False, default={})

    tags: Mapped[List[str]] = mapped_column(ARRAY(String), nullable=False, default=[])
    access_control: Mapped[Dict[str, Any]] = mapped_column(JSONB, nullable=False, default={})

    mission_links: Mapped[List["AgentMissionLink"]] = relationship(
        "AgentMissionLink",
        back_populates="agent",
        cascade="all, delete-orphan",
        lazy="selectin"
    )


class SearchResult(Base, BaseMixinNameOptional):
    __tablename__ = "search_results"

    query: Mapped[str] = mapped_column(Text, index=True)
    source: Mapped[str] = mapped_column(String(50), default="searxng")
    results: Mapped[Dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    context_metadata: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONB, default=dict)
    # The live table has result_count NOT NULL (legacy column). Without it here every insert through this
    # model fails with NotNullViolation (result sets, the CNN classifier bundle, Loki corpus caches).
    result_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")


class Embedding(Base, BaseMixinNameOptional):
    __tablename__ = "embeddings"

    target_id: Mapped[UUIDType] = mapped_column(PG_UUID(as_uuid=True), nullable=False, index=True)
    target_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)

    vector_provider: Mapped[str] = mapped_column(String(50), default="chroma")
    chroma_id: Mapped[str] = mapped_column(String, unique=True, index=True)

    embedding_model: Mapped[str] = mapped_column(String(100), nullable=False)
    text_snippet: Mapped[str] = mapped_column(Text, nullable=False)

    level: Mapped[int] = mapped_column(Integer, default=0)
    parent_id: Mapped[Optional[UUIDType]] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("embeddings.id", ondelete="CASCADE"), nullable=True
    )


# =====================================================================
# ASHTADHYAYI & IRE LEXICON REGISTRIES
# =====================================================================

paninian_pattern_association = Table(
    "paninian_pattern_association",
    Base.metadata,
    Column(
        "paninian_relationship_id",
        PG_UUID(as_uuid=True),
        ForeignKey("paninian_relational_manifest.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "ire_pattern_id",
        PG_UUID(as_uuid=True),
        ForeignKey("ire_patterns.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)


class IREPattern(Base, BaseMixinNameOptional):
    __tablename__ = "ire_patterns"

    pattern_syntax: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    source_provider: Mapped[str] = mapped_column(String(100), nullable=False, default="ServiceNow CMDB")

    manifest_entries: Mapped[List["PaninianRelationalManifest"]] = relationship(
        "PaninianRelationalManifest",
        secondary=paninian_pattern_association,
        back_populates="patterns",
        lazy="selectin"
    )

    async def to_dict(self) -> Dict[str, Any]:
        return {
            "id": str(self.id),
            "name": self.name,
            "title": self.title,
            "description": self.description,
            "pattern_syntax": self.pattern_syntax,
            "source_provider": self.source_provider,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class PaninianRelationalManifest(Base, BaseMixin):
    __tablename__ = "paninian_relational_manifest"

    paninian_category: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    karaka_role: Mapped[str] = mapped_column(String(100), nullable=False)
    action_directive: Mapped[str] = mapped_column(String(255), nullable=False)
    blast_radius_multiplier: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    upstream_conflict_policy: Mapped[Optional[str]] = mapped_column(Text, nullable=True, default="CASCADE_NOTIFY")
    downstream_conflict_policy: Mapped[Optional[str]] = mapped_column(Text, nullable=True, default="HALT_ON_FAILURE")
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="PENDING_APPROVAL")
    require_human_verification: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    user_feedback: Mapped[Dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)

    patterns: Mapped[List[IREPattern]] = relationship(
        "IREPattern",
        secondary=paninian_pattern_association,
        back_populates="manifest_entries",
        lazy="selectin"
    )

    __table_args__ = (
        UniqueConstraint('paninian_category', name='_paninian_relational_manifest_category_uc'),
    )

    async def to_dict(self) -> Dict[str, Any]:
        return {
            "id": str(self.id),
            "name": self.name,
            "title": self.title,
            "description": self.description,
            "paninian_category": self.paninian_category,
            "karaka_role": self.karaka_role,
            "action_directive": self.action_directive,
            "blast_radius_multiplier": self.blast_radius_multiplier,
            "upstream_conflict_policy": self.upstream_conflict_policy,
            "downstream_conflict_policy": self.downstream_conflict_policy,
            "patterns": [await p.to_dict() for p in self.patterns] if self.patterns else [],
            "status": self.status,
            "require_human_verification": self.require_human_verification,
            "user_feedback": self.user_feedback or {},
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


# =====================================================================
# GATEWAY REGISTRY & GATEWAY PROFILES
# =====================================================================

class GatewayConfiguration(Base, BaseMixin):
    __tablename__ = "gateway_configurations"

    gateway_key: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    gateway_name: Mapped[str] = mapped_column(String(500), nullable=False, default="")

    runtime_expression: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        default="user.role == 'admin'",
        doc="Dynamic expression evaluated at runtime (e.g. user.role == 'admin' or session.user_id)"
    )

    # 🚀 Allow access to all logged-in tenant users without individual user binding
    allow_all_logged_in_users: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False,
        doc="If True, any authenticated tenant user can view/action this gateway."
    )

    agent_name: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
        doc="Registered Agent identifier from Agent Registry (e.g., 'sutram-ingress-gatekeeper')"
    )
    agent_reference_id: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
        doc="Agent UUID or reference ID in Agent Registry"
    )

    service_url: Mapped[Optional[str]] = mapped_column(
        String(500),
        nullable=True,
        doc="Agent endpoint service URL responsible for gateway approval/rejection"
    )
    ui_node_id: Mapped[Optional[UUIDType]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("ui_nodes.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        doc="Reference to associated SDUI profile node entity"
    )

    anchor_event: Mapped[str] = mapped_column(
        String(100), default="READY", nullable=False
    )
    lifecycle_stages: Mapped[List[str]] = mapped_column(
        JSONB, nullable=False, default=lambda: ["Pending", "In-Progress", "Approved", "Rejected"]
    )

    assigned_users: Mapped[List["User"]] = relationship(
        "User",
        secondary=gateway_config_user_association,
        back_populates="gateway_configs",
        lazy="selectin"
    )

    # Relationship to UINode
    ui_node: Mapped[Optional["UINode"]] = relationship("UINode", lazy="selectin")

    metadata_info: Mapped[Dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict,

    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    async def to_dict(self) -> Dict[str, Any]:
        formatted_actors = []

        # If allow_all_logged_in_users is active, add a dynamic ALL_LOGGED_IN_USERS actor entry
        if getattr(self, "allow_all_logged_in_users", False):
            formatted_actors.append({
                "user_id": None,
                "Approver": "All Logged-in Users",
                "approver_name": "All Logged-in Users",
                "approver_email": "all_users@tenant",
                "Order": 1,
                "Status": "Active",
                "entity_type": "ALL_LOGGED_IN_USERS"
            })

        # B. STATIC ASSIGNED USERS (From PostgreSQL Many-to-Many relationship)
        if hasattr(self, "assigned_users") and self.assigned_users:
            for idx, u in enumerate(self.assigned_users):
                formatted_actors.append({
                    "user_id": str(u.id),
                    "Approver": "TenantAdmin",
                    "approver_name": f"{getattr(u, 'first_name', '') or ''} {getattr(u, 'last_name', '') or ''}".strip() or u.email,
                    "approver_email": u.email,
                    "Order": len(formatted_actors) + idx + 1,
                    "Status": "Pending",
                    "entity_type": "USER",
                    "entity_id": str(u.id)
                })
        elif isinstance(self.metadata_info, dict) and "actors" in self.metadata_info:
            formatted_actors.extend(self.metadata_info.get("actors", []))

        # 1. Resolve node_name from loaded relationship OR metadata_info fallback
        node_name = None
        if hasattr(self, "ui_node") and self.ui_node:
            node_name = getattr(self.ui_node, "title", None) or getattr(self.ui_node, "name", None)
        elif isinstance(self.metadata_info, dict):
            node_name = self.metadata_info.get("ui_node_name") or (
                self.metadata_info.get("ui_nodes", [None])[0] if self.metadata_info.get("ui_nodes") else None
            )

        # 2. Build ui_nodes list for frontend compatibility
        ui_nodes_list = []
        if node_name:
            ui_nodes_list = [node_name]
        elif isinstance(self.metadata_info, dict) and "ui_nodes" in self.metadata_info:
            ui_nodes_list = self.metadata_info.get("ui_nodes") or []

        return {
            "id": str(self.id) if self.id else None,
            "gateway_key": self.gateway_key or getattr(self, "name", ""),
            "name": getattr(self, "name", self.gateway_key),
            "title": getattr(self, "title", self.gateway_name),
            "allow_all_logged_in_users": self.allow_all_logged_in_users,
            "agent_name": getattr(self, "agent_name", None),
            "agent_reference_id": getattr(self, "agent_reference_id", None),
            "service_url": self.service_url,
            "ui_node_id": str(self.ui_node_id) if self.ui_node_id else (
                self.metadata_info.get("ui_node_id") if isinstance(self.metadata_info, dict) else None
            ),
            "ui_node_name": node_name,
            "ui_nodes": ui_nodes_list,  # 👈 MUST BE EXPLICITLY RETURNED
            "runtime_expression": getattr(self, "runtime_expression", "user.role == 'admin'"),
            "anchor_event": self.anchor_event,
            "lifecycle_stages": self.lifecycle_stages or [],
            "metadata_info": self.metadata_info or {},
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if hasattr(self, "created_at") and self.created_at else None,
            "updated_at": self.updated_at.isoformat() if hasattr(self, "updated_at") and self.updated_at else None,
        }


class GatewayProfile(Base, BaseMixin):
    """
    Stores Gateway Profile groupings mapped to enabled gateways and dynamic hierarchical Lineage/DNA mappings.
    Inherits from BaseMixin (uses 'name' for profile key and 'title' for profile name).
    """
    __tablename__ = "gateway_profiles"

    profile_name: Mapped[Optional[str]] = mapped_column(
        String(500),
        nullable=True,
        doc="Legacy column alias bound to title"
    )

    # 🚀 GATEWAY INTEGRATION FIELDS FOR PROFILES
    service_url: Mapped[Optional[str]] = mapped_column(
        String(500),
        nullable=True,
        doc="Agent endpoint service URL responsible for gateway profile approvals"
    )

    agent_name: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
        doc="Registered Agent identifier from Agent Registry (e.g., 'sutram-ingress-gatekeeper')"
    )
    agent_reference_id: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
        doc="Agent UUID or reference ID in Agent Registry"
    )
    ui_node_id: Mapped[Optional[UUIDType]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("ui_nodes.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        doc="Reference to associated SDUI profile node entity"
    )

    enabled_gateways: Mapped[List[str]] = mapped_column(
        JSONB, nullable=False, default=list
    )

    dna_mappings: Mapped[Dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict
    )

    # Runtime governance for the missions this profile governs (models/governance.py RuntimePolicy): risk bands,
    # budget, plan confidence, steps held, purpose, review. Sutram stamps it into each run's metadata.governance.
    runtime_policy: Mapped[Dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict
    )

    assigned_users: Mapped[List["User"]] = relationship(
        "User",
        secondary=gateway_profile_user_association,
        back_populates="gateway_profiles",
        lazy="selectin"
    )

    # Relationship to UINode
    ui_node: Mapped[Optional["UINode"]] = relationship("UINode", lazy="selectin")

    additional_actors: Mapped[List[Dict[str, Any]]] = mapped_column(
        JSONB, nullable=False, default=list
    )

    is_default: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    async def to_dict(self) -> Dict[str, Any]:
        resolved_node_name = None
        if hasattr(self, "ui_node") and self.ui_node:
            resolved_node_name = getattr(self, "ui_node", None).title or getattr(self, "ui_node", None).name

        return {
            "id": str(self.id),
            "name": self.name,
            "title": self.title or self.profile_name or self.name,
            "description": self.description,
            # 🚀 PRESERVES PERSISTED VALUES ACROSS FRONTEND REHYDRATION
            "service_url": self.service_url or "",
            "ui_node_id": str(self.ui_node_id) if self.ui_node_id else "",
            "ui_node_name": resolved_node_name or "",
            "enabled_gateways": self.enabled_gateways or [],
            "dna_mappings": self.dna_mappings or {},
            "runtime_policy": self.runtime_policy or {},
            "assigned_users": [
                {
                    "user_id": str(u.id),
                    "name": f"{u.first_name or ''} {u.last_name or ''}".strip() or u.email,
                    "email": u.email
                } for u in (getattr(self, "assigned_users", []) or [])
            ],
            "additional_actors": self.additional_actors or [],
            "is_default": self.is_default,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if getattr(self, "created_at", None) else None,
            "updated_at": self.updated_at.isoformat() if getattr(self, "updated_at", None) else None,
        }

# =====================================================================
# QUESTION REGISTRY & PROFILES
# =====================================================================

class QuestionItem(Base, BaseMixin):
    """
    Question Item Master: Represents individual form questions/fields.
    Inherits UUID 'id', 'created_at', 'updated_at', programmatic 'name' (question_key),
    'title' (label), and 'description' from BaseMixin.
    """
    __tablename__ = "question_items"

    type: Mapped[str] = mapped_column(String(50), nullable=False, default="input_text")
    placeholder: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    content: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    options: Mapped[List[str]] = mapped_column(JSONB, nullable=False, default=list)
    section_group: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    entity_type: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    validation_pattern: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    validation_procedure_hook: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    ui_component_spec: Mapped[Dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)

    item_metadata: Mapped[Dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    async def to_dict(self) -> Dict[str, Any]:
        return {
            "id": str(self.id),
            "question_key": self.name,
            "name": self.name,
            "title": self.title,
            "label": self.title,
            "description": self.description,
            "type": self.type,
            "placeholder": self.placeholder,
            "content": self.content,
            "options": self.options or [],
            "section_group": self.section_group,
            "entity_type": self.entity_type,
            "validation_pattern": self.validation_pattern,
            "validation_procedure_hook": self.validation_procedure_hook,
            "ui_component_spec": self.ui_component_spec or {},
            "item_metadata": self.item_metadata or {},
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class QuestionProfile(Base, BaseMixin):
    """
    Question Profile Master: Groupings of questions mapped to lineages and categories.
    Inherits UUID 'id', 'created_at', 'updated_at', programmatic 'name' (profile_key),
    'title' (profile_name), and 'description' from BaseMixin.
    """
    __tablename__ = "question_profiles"

    ui_type: Mapped[str] = mapped_column(String(50), nullable=False, default="dynamic_tree_ui")

    enabled_question_keys: Mapped[List[str]] = mapped_column(JSONB, nullable=False, default=list)
    lineage_mappings: Mapped[List[str]] = mapped_column(JSONB, nullable=False, default=list)
    category_mappings: Mapped[List[str]] = mapped_column(JSONB, nullable=False, default=list)
    actions_config: Mapped[List[Dict[str, Any]]] = mapped_column(JSONB, nullable=False, default=list)

    is_default: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    async def to_dict(self) -> Dict[str, Any]:
        return {
            "id": str(self.id),
            "profile_key": self.name,
            "name": self.name,
            "profile_name": self.title or self.name,
            "title": self.title or self.name,
            "description": self.description,
            "ui_type": self.ui_type,
            "enabled_question_keys": self.enabled_question_keys or [],
            "lineage_mappings": self.lineage_mappings or [],
            "category_mappings": self.category_mappings or [],
            "actions_config": self.actions_config or [],
            "is_default": self.is_default,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


# --- Association Table for Many-to-Many Relationships ---
dhatu_sutra_association = Table(
    "dhatu_sutra_association",
    Base.metadata,
    Column("dhatu_id", PG_UUID(as_uuid=True), ForeignKey("ashtadhyayi_dhatus.id", ondelete="CASCADE"),
           primary_key=True),
    Column("sutra_id", PG_UUID(as_uuid=True), ForeignKey("ashtadhyayi_sutras.id", ondelete="CASCADE"),
           primary_key=True),
)


class AshtadhyayiGana(Base, BaseMixin):
    """
    Gaṇa Table: Taxonomic functional groupings and operational classifications
    """
    __tablename__ = "ashtadhyayi_ganas"

    governance_tier: Mapped[str] = mapped_column(
        String(100), nullable=False, default="AUTONOMOUS_K8S_RECON",
        doc="Governance tier controlling autonomy and execution limits (e.g., AUTONOMOUS_K8S_RECON)"
    )

    gana_metadata: Mapped[Dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict,
        doc="Additional functional metadata or execution rule parameters for this Gaṇa"
    )

    parent_id: Mapped[Optional[PG_UUID]] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("ashtadhyayi_ganas.id", ondelete="SET NULL"), nullable=True, index=True,
        doc="The wider gaṇa this one belongs to: ganas form the code type's subtype tree (CA compliance -> GST)"
    )

    code_type: Mapped[Optional[str]] = mapped_column(
        String(20), nullable=True, index=True,
        doc="The code type whose subtypes this gaṇa groups (SAMJNA_CODE_TYPES), or empty for a CI family"
    )

    nampadas: Mapped[List["AshtadhyayiNampada"]] = relationship(
        "AshtadhyayiNampada", back_populates="gana", lazy="selectin"
    )

    async def to_dict(self) -> Dict[str, Any]:
        base_dict = await super().to_dict()
        return {
            **base_dict,
            "gana_key": self.name,
            "governance_tier": self.governance_tier,
            "gana_metadata": self.gana_metadata or {},
            "parent_id": str(self.parent_id) if self.parent_id else None,
            "code_type": self.code_type,
        }


class AshtadhyayiGuna(Base, BaseMixin):
    """
    Guṇa Table: Innate operational attributes and qualitative properties
    """
    __tablename__ = "ashtadhyayi_gunas"

    guna_metadata: Mapped[Dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict,
        doc="Additional structural attributes or weights associated with this Guṇa"
    )

    nampadas: Mapped[List["AshtadhyayiNampada"]] = relationship(
        "AshtadhyayiNampada", back_populates="guna", lazy="selectin"
    )

    async def to_dict(self) -> Dict[str, Any]:
        base_dict = await super().to_dict()
        return {
            **base_dict,
            "guna_key": self.name,
            "guna_metadata": self.guna_metadata or {}
        }


# The code object (docs: 02-principles/foundation/unified-code-lexicon.md). Every code the platform classifies into
# is a samjñā with a type; gaṇa (subtype), dhātu (action), nāmpada (object), guṇa (qualities) and sūtra (rule) describe
# it. Only VERIFIED codes are offered to classifiers and agents.
SAMJNA_CODE_TYPES = ("PURPOSE", "FAULT", "LEAD", "SKIP", "DOCUMENT")
SAMJNA_STATUSES = ("PROPOSED", "VERIFIED", "PUBLISHED", "RETIRED")
SAMJNA_ORIGINS = ("seed", "cnn", "llm", "admin", "corpus", "migration")
# Code types that sit under a purpose (adhikāra); PURPOSE codes are the purposes, SKIP codes never become missions
SAMJNA_GOVERNED_TYPES = ("FAULT", "LEAD", "DOCUMENT")
SAMJNA_NEW_CODE = "UNCLASSIFIED_NEW"   # reserved, one per code type: what no known or SKIP code matched

samjna_guna_association = Table(
    "samjna_guna",
    Base.metadata,
    Column("samjna_id", PG_UUID(as_uuid=True), ForeignKey("ashtadhyayi_samjnas.id", ondelete="CASCADE"),
           primary_key=True),
    Column("guna_id", PG_UUID(as_uuid=True), ForeignKey("ashtadhyayi_gunas.id", ondelete="CASCADE"),
           primary_key=True),
)


class AshtadhyayiSamjna(Base, BaseMixin):
    """
    Samjñā Table: Stores formal grammatical terms, technical definitions — and, with `code` and `code_type` set, a
    code the platform classifies into (a DPDP purpose, an AIOps fault, a lead, a SKIP pattern, a document type).
    """
    __tablename__ = "ashtadhyayi_samjnas"
    __table_args__ = (
        UniqueConstraint("code_type", "code", name="_ashtadhyayi_samjna_type_code_uc"),
    )

    pada: Mapped[str] = mapped_column(
        String(100), nullable=False,
        doc="Inflected pada string (e.g., vfdDiH)"
    )

    primary_sutra_id: Mapped[Optional[str]] = mapped_column(
        String(50),
        ForeignKey("ashtadhyayi_sutras.sutra_id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        doc="Primary governing Sūtra ID associated with this technical term"
    )

    definitions_payload: Mapped[List[Dict[str, Any]]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        doc="Array of structural definitions containing sutra_id, defn breakdown, and execution rules"
    )

    # --- The code object. Links are plain foreign keys (no relationships: a gaṇa eagerly loads its nāmpadas).
    code: Mapped[Optional[str]] = mapped_column(
        String(128), nullable=True, index=True,
        doc="Stable code, unique within its type (CA_GST_RECONCILIATION_FILING, SAMARTHYA_KSHAYA); a PURPOSE code "
            "equals its dpdp_purposes.purpose_code"
    )
    code_type: Mapped[Optional[str]] = mapped_column(
        String(20), nullable=True, index=True, doc="SAMJNA_CODE_TYPES; empty for a pure grammar term"
    )
    gana_id: Mapped[Optional[PG_UUID]] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("ashtadhyayi_ganas.id", ondelete="SET NULL"), nullable=True, index=True,
        doc="The subtype (gaṇa); its governance tier applies"
    )
    dhatu_id: Mapped[Optional[PG_UUID]] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("ashtadhyayi_dhatus.id", ondelete="SET NULL"), nullable=True,
        doc="The action (dhātu) and its bound tool"
    )
    nampada_id: Mapped[Optional[PG_UUID]] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("ashtadhyayi_nampadas.id", ondelete="SET NULL"), nullable=True,
        doc="The object acted on (nāmpada): a CI class, data category or document type"
    )
    triggers: Mapped[List[str]] = mapped_column(
        JSONB, nullable=False, default=list, doc="Words and patterns the rule tier matches"
    )
    examples: Mapped[List[str]] = mapped_column(
        JSONB, nullable=False, default=list,
        doc="Reviewed example texts, stored masked (never raw, never PII): what the classifier retrains from"
    )
    weight: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="PROPOSED", index=True, doc="SAMJNA_STATUSES"
    )
    origin: Mapped[str] = mapped_column(String(20), nullable=False, default="seed", doc="SAMJNA_ORIGINS")
    verified_by: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    lexicon_key: Mapped[Optional[str]] = mapped_column(
        String(255), nullable=True, index=True, doc="Stable key across tenants, for the shared lexicon"
    )
    lexicon_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    adhikara_code: Mapped[Optional[str]] = mapped_column(
        String(128), nullable=True, index=True,
        doc="The adhikāra: the PURPOSE code that governs this FAULT / LEAD / DOCUMENT code (a code has one parent "
            "purpose; a mission classified into the code runs under it). Held as the purpose's code, not a row id, "
            "so it stays valid when a code moves to another tenant. Empty for PURPOSE and SKIP codes "
            "(local_ai_guardian docs/plans/active/lexicon-specialist-and-transport-2026-12-21.md, step 1)."
    )

    # 🟢 Add this back_populates relationship to link Samjñā to DPDP Purposes
    purposes: Mapped[List["DpdpPurpose"]] = relationship(
        "DpdpPurpose", back_populates="samjna", lazy="selectin"
    )

    async def to_dict(self) -> Dict[str, Any]:
        base_dict = await super().to_dict()
        return {
            **base_dict,
            "term": self.name,
            "pada": self.pada,
            "primary_sutra_id": self.primary_sutra_id,
            "defns": self.definitions_payload or [],
            "code": self.code,
            "code_type": self.code_type,
            "gana_id": str(self.gana_id) if self.gana_id else None,
            "dhatu_id": str(self.dhatu_id) if self.dhatu_id else None,
            "nampada_id": str(self.nampada_id) if self.nampada_id else None,
            "triggers": self.triggers or [],
            "examples": self.examples or [],
            "weight": self.weight,
            "status": self.status,
            "origin": self.origin,
            "verified_by": self.verified_by,
            "verified_at": self.verified_at.isoformat() if self.verified_at else None,
            "lexicon_key": self.lexicon_key,
            "lexicon_version": self.lexicon_version,
            "adhikara_code": self.adhikara_code,
        }


class SamjnaAuditLog(Base, BaseMixinNameOptional):
    """Every lifecycle change of a code (proposed, completed, verified, published, retired, merged): who, when, why."""
    __tablename__ = "samjna_audit_logs"

    samjna_id: Mapped[Optional[PG_UUID]] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("ashtadhyayi_samjnas.id", ondelete="SET NULL"), nullable=True, index=True
    )
    code: Mapped[Optional[str]] = mapped_column(String(128), nullable=True, index=True)
    code_type: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    action: Mapped[str] = mapped_column(String(32), nullable=False)
    from_status: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    to_status: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    actor_id: Mapped[str] = mapped_column(String(255), nullable=False)
    reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    details: Mapped[Dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)

    async def to_dict(self) -> Dict[str, Any]:
        base_dict = await super().to_dict()
        return {**base_dict, "samjna_id": str(self.samjna_id) if self.samjna_id else None, "code": self.code,
                "code_type": self.code_type, "action": self.action, "from_status": self.from_status,
                "to_status": self.to_status, "actor_id": self.actor_id, "reason": self.reason,
                "details": self.details or {}}


class AshtadhyayiNampada(Base, BaseMixin):
    """
    Nāmpada Table: Nominal stems, ServiceNow CMDB CI entities, and linguistic morphology.
    """
    __tablename__ = "ashtadhyayi_nampadas"

    target_ci_class: Mapped[str] = mapped_column(
        String(255), unique=True, index=True, nullable=False,
        doc="CMDB CI class identifier (e.g., cmdb_ci_ai_inference_gateway)"
    )

    domain: Mapped[Optional[str]] = mapped_column(
        String(255), nullable=True, default="YantramOps Enterprise AIOps & Cognitive Core",
        doc="Operational AI domain context"
    )

    pratipadika_key: Mapped[str] = mapped_column(
        String(255), nullable=False, index=True,
        doc="Nominal stem / root noun (e.g., prajñā)"
    )
    devanagari_label: Mapped[Optional[str]] = mapped_column(
        String(255), nullable=True,
        doc="Primary Devanagari script label (e.g., प्रज्ञा)"
    )
    english_translation: Mapped[Optional[str]] = mapped_column(
        String(255), nullable=True,
        doc="English translation or literal meaning (e.g., Supreme Intelligence / Oracle)"
    )

    linga: Mapped[str] = mapped_column(String(50), nullable=False, default="STRILINGA",
                                       doc="Linga category (e.g., STRILINGA, PULLINGA)")
    linga_devanagari: Mapped[Optional[str]] = mapped_column(String(50), nullable=True,
                                                            doc="Devanagari Linga label (e.g., स्त्रीलिङ्ग)")

    vachana: Mapped[str] = mapped_column(String(50), nullable=False, default="EKAVACHANA",
                                         doc="Vachana category (e.g., EKAVACHANA, BAHUVACHANA)")
    vachana_devanagari: Mapped[Optional[str]] = mapped_column(String(50), nullable=True,
                                                              doc="Devanagari Vachana label (e.g., बहुवचन)")

    synonyms: Mapped[List[str]] = mapped_column(JSONB, nullable=False, default=list, doc="Alternative string triggers")
    k8s_selectors: Mapped[List[str]] = mapped_column(JSONB, nullable=False, default=list,
                                                     doc="Kubernetes resource label selectors (e.g., app=aura-llm)")

    paninian_compilation: Mapped[Dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict,
        doc="Detailed compilation trace, secondary guṇas, and gaṇapāṭha binding metadata"
    )

    status: Mapped[str] = mapped_column(
        String(50), nullable=False, default="ENTERPRISE_REGISTERED",
        doc="Curation lifecycle status"
    )

    gana_id: Mapped[Optional[PG_UUID]] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("ashtadhyayi_ganas.id", ondelete="SET NULL"), nullable=True
    )
    guna_id: Mapped[Optional[PG_UUID]] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("ashtadhyayi_gunas.id", ondelete="SET NULL"), nullable=True
    )

    gana: Mapped[Optional["AshtadhyayiGana"]] = relationship("AshtadhyayiGana", back_populates="nampadas",
                                                             lazy="selectin")
    guna: Mapped[Optional["AshtadhyayiGuna"]] = relationship("AshtadhyayiGuna", back_populates="nampadas",
                                                             lazy="selectin")
    dhatus: Mapped[List["AshtadhyayiDhatu"]] = relationship(
        "AshtadhyayiDhatu", back_populates="nampada", lazy="selectin", cascade="all, delete-orphan"
    )

    async def to_dict(self) -> Dict[str, Any]:
        base_dict = await super().to_dict()
        return {
            **base_dict,
            "target_ci_class": self.target_ci_class,
            "domain": self.domain,
            "linguistic_morphology": {
                "pratipadika_key": self.pratipadika_key,
                "devanagari_label": self.devanagari_label,
                "english_translation": self.english_translation,
                "linga": self.linga,
                "linga_devanagari": self.linga_devanagari,
                "vachana": self.vachana,
                "vachana_devanagari": self.vachana_devanagari,
                "synonyms": self.synonyms or [],
                "k8s_selectors": self.k8s_selectors or []
            },
            "paninian_compilation": self.paninian_compilation or {},
            "status": self.status,
            "gana": self.gana.name if self.gana else None,
            "guna": self.guna.name if self.guna else None,
        }


class AshtadhyayiDhatu(Base, BaseMixin):
    """
    Dhātu Table: Traditional Sanskrit verbal roots and execution actions
    """
    __tablename__ = "ashtadhyayi_dhatus"

    dhatu_root: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False,
                                            doc="Raw root string (e.g., BU, eDa~\\)")
    gana_class: Mapped[str] = mapped_column(String(100), nullable=False, index=True,
                                            doc="Conjugational class group (e.g., BvAdi)")
    it_type: Mapped[str] = mapped_column(String(50), nullable=False, default="sew", doc="Augment class: sew vs anit")
    padi_voice: Mapped[str] = mapped_column(String(50), nullable=False, default="parasmE",
                                            doc="Voice: parasmE, Atmane, etc.")
    artha: Mapped[Optional[str]] = mapped_column(String(255), nullable=True,
                                                 doc="Traditional semantic meaning (e.g., sattA/yAm)")
    x_anta: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, doc="Ending category: iganta, halanta")
    x_upadhaha: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, doc="Penult category")

    directive: Mapped[Optional[str]] = mapped_column(String(255), nullable=True,
                                                     doc="Operational directive (e.g., EXECUTE_RESOURCE_SCALING)")
    bound_tool: Mapped[Optional[str]] = mapped_column(String(255), nullable=True,
                                                      doc="Concrete execution tool bound to this root")
    karaka_role: Mapped[str] = mapped_column(String(50), nullable=False, default="karma", doc="Grammatical Kāraka role")
    default_args: Mapped[Dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    subsequent_root: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    nampada_id: Mapped[Optional[PG_UUID]] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("ashtadhyayi_nampadas.id", ondelete="SET NULL"), nullable=True
    )

    nampada: Mapped[Optional["AshtadhyayiNampada"]] = relationship("AshtadhyayiNampada", back_populates="dhatus",
                                                                   lazy="selectin")
    sutras: Mapped[List["AshtadhyayiSutra"]] = relationship(
        "AshtadhyayiSutra", secondary=dhatu_sutra_association, back_populates="dhatus", lazy="selectin"
    )

    async def to_dict(self) -> Dict[str, Any]:
        base_dict = await super().to_dict()
        return {
            **base_dict,
            "dhatu": self.dhatu_root,
            "gaRa": self.gana_class,
            "iT": self.it_type,
            "padi": self.padi_voice,
            "artha": self.artha,
            "x_anta": self.x_anta,
            "x_upadhA": self.x_upadhaha,
            "directive": self.directive,
            "bound_tool": self.bound_tool,
            "karaka_role": self.karaka_role,
            "default_args": self.default_args or {},
            "subsequent_root": self.subsequent_root,
        }


class AshtadhyayiSutra(Base, BaseMixin):
    """
    Sūtra Table: Governing Pāṇinian grammatical rules
    """
    __tablename__ = "ashtadhyayi_sutras"

    sutra_id: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False,
                                          doc="Canonical Sūtra ID (e.g., 1.1.1)")
    adhyaaya: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    paada: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    sutra_num: Mapped[int] = mapped_column(Integer, nullable=False)
    sutra_krama: Mapped[int] = mapped_column(Integer, unique=True, index=True, nullable=False)

    akaaraadi_krama: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    kaumudi_krama: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    sutra_types: Mapped[List[str]] = mapped_column(JSONB, nullable=False, default=list,
                                                   doc="Sūtra category tags (e.g., ['saMjYA'])")
    term: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, doc="Term defined (e.g., vfdDiH)")
    sutra_text: Mapped[str] = mapped_column(Text, nullable=False, doc="Original Sanskrit text in Velthuis encoding")

    padaccheda: Mapped[List[Dict[str, Any]]] = mapped_column(JSONB, nullable=False, default=list,
                                                             doc="Word split breakdown with vibhakti/vachana")
    samasaccheda: Mapped[Optional[List[Dict[str, Any]]]] = mapped_column(JSONB, nullable=True,
                                                                         doc="Compound word breakdown")
    anuvrtti: Mapped[Optional[List[Any]]] = mapped_column(JSONB, nullable=True, doc="Inherited context rules")
    pada_tags: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONB, nullable=True,
                                                                doc="Special pada classifications")

    operational_effect: Mapped[Dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)

    dhatus: Mapped[List["AshtadhyayiDhatu"]] = relationship(
        "AshtadhyayiDhatu", secondary=dhatu_sutra_association, back_populates="sutras", lazy="selectin"
    )

    async def to_dict(self) -> Dict[str, Any]:
        base_dict = await super().to_dict()
        return {
            **base_dict,
            "sutra_id": self.sutra_id,
            "Adhyaaya": self.adhyaaya,
            "Paada": self.paada,
            "Sutra_num": self.sutra_num,
            "Sutra_krama": self.sutra_krama,
            "Akaaraadi_krama": self.akaaraadi_krama,
            "Kaumudi_krama": self.kaumudi_krama,
            "Sutra_type": self.sutra_types,
            "Term": self.term,
            "Commentary": self.description,
            "Sutra_text": self.sutra_text,
            "PadacCheda": self.padaccheda,
            "SamasacCheda": self.samasaccheda,
            "Anuvrtti": self.anuvrtti,
            "Pada_tags": self.pada_tags,
        }


class AshtadhyayiUpadesha(Base, BaseMixin):
    """
    Upadeśa Table: Primal phonetic formulas (Māheśvara Sūtras)
    """
    __tablename__ = "ashtadhyayi_upadeshas"

    source_category: Mapped[str] = mapped_column(
        String(100), nullable=False, default="mAheSvara",
        index=True, doc="Authoritative source category of the Upadeśa"
    )

    varnas: Mapped[List[str]] = mapped_column(
        JSONB, nullable=False, default=list,
        doc="Sequence of individual varnas (phonemes) including It-markers"
    )

    pseq_payload: Mapped[Dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict,
        doc="Full serialized PadaSequence structure containing labels, parts, and view states"
    )

    async def to_dict(self) -> Dict[str, Any]:
        base_dict = await super().to_dict()
        return {
            **base_dict,
            "token": self.name,
            "source_category": self.source_category,
            "varnas": self.varnas or [],
            "pseq_payload": self.pseq_payload or {}
        }


class AshtadhyayiVidhi(Base, BaseMixin):
    """
    Vidhi Table: Prescriptive and operational rule groupings
    """
    __tablename__ = "ashtadhyayi_vidhis"

    snums: Mapped[List[str]] = mapped_column(
        JSONB, nullable=False, default=list,
        doc="List of Sūtra ID strings belonging to this operational Vidhi category (e.g., ['11005', '22018'])"
    )

    vidhi_metadata: Mapped[Dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict,
        doc="Additional compiler parameters or execution triggers associated with this Vidhi group"
    )

    async def to_dict(self) -> Dict[str, Any]:
        base_dict = await super().to_dict()
        return {
            **base_dict,
            "category_key": self.name,
            "snums": self.snums or [],
            "vidhi_metadata": self.vidhi_metadata or {}
        }


# =====================================================================
# SERVER-DRIVEN UI (SDUI) & DYNAMIC RENDERER MODELS
# =====================================================================

class Component(Base, BaseMixin):
    """
    Catalog of registered UI building blocks available in the system
    (e.g., 'GridContainer', 'FormBlock', 'Card', 'GrafanaBlock').
    """
    __tablename__ = "components"

    category: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        doc="Component category (e.g., 'layout', 'form', 'display')"
    )

    props_schema: Mapped[Dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default='{}',
        doc="JSON Schema specification to validate instance properties"
    )

    nodes: Mapped[List["UINode"]] = relationship(
        "UINode",
        back_populates="component"
    )

    async def to_dict(self) -> Dict[str, Any]:
        return {
            "id": str(self.id),
            "name": self.name,
            "title": self.title,
            "description": self.description,
            "category": self.category,
            "props_schema": self.props_schema or {},
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class UILayout(Base, BaseMixin):
    """
    Page/Screen registry representing top-level dynamic views.
    Inherits URL-safe slug capability via BaseMixin.name (e.g. name='settings-profile').
    """
    __tablename__ = "ui_layouts"

    slug: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        nullable=False,
        index=True,
        doc="URL route path or lookup key for the page"
    )

    version: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1,
        server_default="1"
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default="true"
    )

    nodes: Mapped[List["UINode"]] = relationship(
        "UINode",
        back_populates="layout",
        cascade="all, delete-orphan",
        order_by="UINode.sort_order"
    )

    async def to_dict(self) -> Dict[str, Any]:
        return {
            "id": str(self.id),
            "name": self.name,
            "title": self.title,
            "description": self.description,
            "slug": self.slug,
            "version": self.version,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class UINode(Base, BaseMixinNameOptional):
    """
    Hierarchical component tree node & standalone SDUI Profile entity.
    Houses properties like JSONForms contracts (jsonSchema, uiSchema) or Grafana configs.
    """
    __tablename__ = "ui_nodes"

    # Made layout_id optional so standalone SDUI profiles can exist independently
    layout_id: Mapped[Optional[UUIDType]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("ui_layouts.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )

    component_id: Mapped[UUIDType] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("components.id", ondelete="RESTRICT"),
        nullable=False,
        index=True
    )

    parent_id: Mapped[Optional[UUIDType]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("ui_nodes.id", ondelete="CASCADE"),
        nullable=True,
        index=True
    )

    # Direct Route Slug for fast SDUI API lookups by slug
    slug: Mapped[Optional[str]] = mapped_column(
        String(255),
        unique=True,
        nullable=True,
        index=True,
        doc="Route slug (e.g. '/admin/nodes/user-onboarding')"
    )

    version: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1,
        server_default="1"
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default="true"
    )

    sort_order: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0"
    )

    props: Mapped[Dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default='{}',
        doc="Node configuration: holds jsonSchema/uiSchema for forms, or panel configs for Grafana"
    )

    layout: Mapped[Optional["UILayout"]] = relationship("UILayout", back_populates="nodes")
    component: Mapped["Component"] = relationship("Component", back_populates="nodes", lazy="selectin")

    parent: Mapped[Optional["UINode"]] = relationship(
        "UINode",
        remote_side="UINode.id",
        back_populates="children"
    )

    children: Mapped[List["UINode"]] = relationship(
        "UINode",
        back_populates="parent",
        cascade="all, delete-orphan",
        order_by="UINode.sort_order",
        lazy="selectin"
    )

    @property
    def json_schema(self) -> Dict[str, Any]:
        """Extracts jsonSchema from the node props object."""
        if isinstance(self.props, dict):
            return self.props.get("jsonSchema") or self.props.get("json_schema") or {}
        return {}

    @property
    def ui_schema(self) -> Dict[str, Any]:
        """Extracts uiSchema from the node props object."""
        if isinstance(self.props, dict):
            return self.props.get("uiSchema") or self.props.get("ui_schema") or {"type": "VerticalLayout"}
        return {"type": "VerticalLayout"}

    async def to_dict(self) -> Dict[str, Any]:
        return {
            "id": str(self.id),
            "node_id": str(self.id),
            "name": self.name,
            "title": self.title,
            "description": self.description,
            "slug": self.slug,
            "node_slug": self.slug,
            "version": self.version,
            "is_active": self.is_active,
            "layout_id": str(self.layout_id) if self.layout_id else None,
            "component_id": str(self.component_id),
            "component_name": self.component.name if self.component else None,
            "parent_id": str(self.parent_id) if self.parent_id else None,
            "sort_order": self.sort_order,
            "jsonSchema": self.json_schema,
            "uiSchema": self.ui_schema,
            "props": self.props or {},
            "children": [await child.to_dict() for child in self.children] if self.children else [],
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
# =====================================================================
# NORMALIZED RELATIONAL FORM & SDUI MODELS
# =====================================================================

class FormDefinition(Base):
    """
    Form Metadata Definition Table.
    Matches physical PostgreSQL schema (id, form_key, version, commit_hash, title, description, custom_schema_extension, is_active, created_at, updated_at).
    """
    __tablename__ = "form_definitions"
    __table_args__ = (
        UniqueConstraint("form_key", "version", name="unique_form_key_version"),
        {'extend_existing': True}
    )

    id: Mapped[UUIDType] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    form_key: Mapped[str] = mapped_column("form_key", String(100), nullable=False, index=True)
    name = synonym("form_key")  # 🚀 Clean ORM attribute synonym

    version: Mapped[str] = mapped_column(String(20), nullable=False, default="v1.0.0")
    commit_hash: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    custom_schema_extension: Mapped[Dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), onupdate=func.now(), server_default=func.now())

    field_mappings: Mapped[List["FormFieldMapping"]] = relationship(
        "FormFieldMapping", back_populates="form", cascade="all, delete-orphan", lazy="selectin"
    )

    async def to_dict(self) -> Dict[str, Any]:
        return {
            "id": str(self.id),
            "form_key": self.form_key,
            "name": self.form_key,
            "version": self.version,
            "commit_hash": self.commit_hash,
            "title": self.title,
            "description": self.description,
            "custom_schema_extension": self.custom_schema_extension or {},
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class FormField(Base):
    """
    Field/Question Registry Table.
    Matches physical PostgreSQL schema (id, field_key, label, placeholder, description, presidio_*, enable_pii_masking, masking_strategy, created_at, updated_at).
    """
    __tablename__ = "form_fields"
    __table_args__ = {'extend_existing': True}

    id: Mapped[UUIDType] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    field_key: Mapped[str] = mapped_column("field_key", String(100), unique=True, nullable=False, index=True)
    name = synonym("field_key")  # 🚀 Clean ORM attribute synonym

    label: Mapped[str] = mapped_column("label", String(255), nullable=False)
    title = synonym("label")    # 🚀 Clean ORM attribute synonym

    placeholder: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Presidio & PII Attributes
    presidio_entity_type: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    presidio_regex_pattern: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    enable_pii_masking: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    masking_strategy: Mapped[str] = mapped_column(String(50), nullable=False, default="REDACT")

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), onupdate=func.now(), server_default=func.now())

    mappings: Mapped[List["FormFieldMapping"]] = relationship("FormFieldMapping", back_populates="field", cascade="all, delete-orphan")
    options: Mapped[List["FieldOption"]] = relationship("FieldOption", back_populates="field", cascade="all, delete-orphan", lazy="selectin")

    async def to_dict(self) -> Dict[str, Any]:
        return {
            "id": str(self.id),
            "field_key": self.field_key,
            "name": self.field_key,
            "label": self.label,
            "title": self.label,
            "placeholder": self.placeholder,
            "description": self.description,
            "presidio_entity_type": self.presidio_entity_type,
            "presidio_regex_pattern": self.presidio_regex_pattern,
            "enable_pii_masking": self.enable_pii_masking,
            "masking_strategy": self.masking_strategy,
            "options": [await opt.to_dict() for opt in self.options] if self.options else [],
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class UIController(Base):
    """
    UI Controller Catalog Table.
    Matches physical PostgreSQL schema (id, controller_key, json_schema_type, schema_format, description, created_at).
    """
    __tablename__ = "ui_controllers"
    __table_args__ = {'extend_existing': True}

    id: Mapped[UUIDType] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    controller_key: Mapped[str] = mapped_column("controller_key", String(50), unique=True, nullable=False, index=True)
    name = synonym("controller_key")  # 🚀 Clean ORM attribute synonym

    json_schema_type: Mapped[str] = mapped_column(String(50), nullable=False)
    schema_format: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    mappings: Mapped[List["FormFieldMapping"]] = relationship("FormFieldMapping", back_populates="controller")

    async def to_dict(self) -> Dict[str, Any]:
        return {
            "id": str(self.id),
            "controller_key": self.controller_key,
            "name": self.controller_key,
            "json_schema_type": self.json_schema_type,
            "schema_format": self.schema_format,
            "description": self.description,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class FormFieldMapping(Base):
    """
    Junction Table linking Form, Field, and Controller.
    Matches physical PostgreSQL schema.
    """
    __tablename__ = "form_field_mappings"
    __table_args__ = (
        UniqueConstraint("form_id", "field_id", name="unique_form_field"),
        {'extend_existing': True}
    )

    id: Mapped[UUIDType] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    form_id: Mapped[UUIDType] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("form_definitions.id", ondelete="CASCADE"), nullable=False, index=True)
    field_id: Mapped[UUIDType] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("form_fields.id", ondelete="CASCADE"), nullable=False, index=True)
    controller_id: Mapped[UUIDType] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("ui_controllers.id", ondelete="RESTRICT"), nullable=False)
    parent_id: Mapped[Optional[UUIDType]] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("form_field_mappings.id", ondelete="CASCADE"), nullable=True, index=True)
    section_name: Mapped[str] = mapped_column(String(100), nullable=False, default="General")
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_required: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    ui_options: Mapped[Dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), onupdate=func.now(), server_default=func.now())

    form: Mapped["FormDefinition"] = relationship("FormDefinition", back_populates="field_mappings")
    field: Mapped["FormField"] = relationship("FormField", back_populates="mappings", lazy="selectin")
    controller: Mapped["UIController"] = relationship("UIController", back_populates="mappings", lazy="selectin")

    async def to_dict(self) -> Dict[str, Any]:
        return {
            "id": str(self.id),
            "form_id": str(self.form_id),
            "field": await self.field.to_dict() if self.field else None,
            "controller": await self.controller.to_dict() if self.controller else None,
            "parent_id": str(self.parent_id) if self.parent_id else None,
            "section_name": self.section_name,
            "sort_order": self.sort_order,
            "is_required": self.is_required,
            "ui_options": self.ui_options or {},
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class FieldOption(Base):
    """
    Dropdown / Radio selection options.
    Matches physical PostgreSQL schema.
    """
    __tablename__ = "field_options"
    __table_args__ = {'extend_existing': True}

    id: Mapped[UUIDType] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    field_id: Mapped[UUIDType] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("form_fields.id", ondelete="CASCADE"), nullable=False, index=True)
    option_label: Mapped[str] = mapped_column(String(255), nullable=False)
    option_value: Mapped[str] = mapped_column(String(255), nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    field: Mapped["FormField"] = relationship("FormField", back_populates="options")

    async def to_dict(self) -> Dict[str, Any]:
        return {
            "id": str(self.id),
            "field_id": str(self.field_id),
            "option_label": self.option_label,
            "option_value": self.option_value,
            "sort_order": self.sort_order,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }

"""
DPDP Purpose Master Table: Defines explicit processing purposes, retention windows,
allowed data categories, and direct bindings to Ashtadhyayi Sūtra lineages.
"""


class DpdpDataPrincipal(Base, BaseMixin):
    """
    Data Principal Master: Represents the individual or client whose data is processed
    under statutory consent. Directly linked to User and Role access control systems.
    """
    __tablename__ = "dpdp_data_principals"

    tenant_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True, doc="Tenant identifier (Fiduciary)")

    user_id: Mapped[Optional[UUIDType]] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True,
        doc="Associated platform user account if principal has system login access"
    )
    role_id: Mapped[Optional[UUIDType]] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("roles.id", ondelete="SET NULL"), nullable=True,
        doc="Role classification governing data principal permissions"
    )

    principal_identifier: Mapped[str] = mapped_column(
        String(128), unique=True, index=True, nullable=False,
        doc="Unique primary key (Client Email, PAN, or Mobile Number)"
    )
    full_name: Mapped[str] = mapped_column(String(255), nullable=False, doc="Full legal name")
    preferred_language: Mapped[str] = mapped_column(String(10), nullable=False, default="en",
                                                    doc="Language ('en' or 'hi')")
    contact_meta: Mapped[Dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict,
                                                         doc="Contact parameters & nominee meta")
    is_verified: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="ACTIVE")

    # Relationships
    user: Mapped[Optional["User"]] = relationship("User", lazy="selectin")
    role: Mapped[Optional["Role"]] = relationship("Role", lazy="selectin")
    consents: Mapped[List["DpdpConsent"]] = relationship("DpdpConsent", back_populates="principal",
                                                         cascade="all, delete-orphan", lazy="selectin")
    grievances: Mapped[List["DpdpGrievance"]] = relationship("DpdpGrievance", back_populates="principal",
                                                             cascade="all, delete-orphan", lazy="selectin")

    async def to_dict(self) -> Dict[str, Any]:
        base_dict = await super().to_dict()
        return {
            **base_dict,
            "tenant_id": self.tenant_id,
            "user_id": str(self.user_id) if self.user_id else None,
            "role_id": str(self.role_id) if self.role_id else None,
            "principal_identifier": self.principal_identifier,
            "full_name": self.full_name,
            "preferred_language": self.preferred_language,
            "contact_meta": self.contact_meta or {},
            "is_verified": self.is_verified,
            "status": self.status
        }


class DpdpConsent(Base, BaseMixin):
    """
    DPDP Consent Table: Data Principal consent tracking, status, and submitted form data.
    """
    __tablename__ = "dpdp_consents"

    tenant_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    data_principal_id: Mapped[str] = mapped_column(
        String(128), ForeignKey("dpdp_data_principals.principal_identifier", ondelete="CASCADE"), nullable=False,
        index=True
    )
    purpose_code: Mapped[str] = mapped_column(
        String(128), ForeignKey("dpdp_notices.purpose_code", ondelete="CASCADE"), nullable=False, index=True
    )
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="PENDING", index=True)
    form_submission_data: Mapped[Dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    consent_given_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    revoked_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    # The notice the person was shown (DPDP Act s.6(10): the fiduciary proves notice and consent). `notice_version` is
    # None when the wording shown was not one of the purpose's published versions; the text is kept either way.
    notice_version: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    notice_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    notice_sha256: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)

    principal: Mapped[Optional["DpdpDataPrincipal"]] = relationship("DpdpDataPrincipal", back_populates="consents",
                                                                    lazy="selectin")

    # 🟢 Explicitly specify primaryjoin using purpose_code since notice links via purpose_code instead of id
    notice: Mapped[Optional["DpdpNotice"]] = relationship(
        "DpdpNotice",
        back_populates="consents",
        primaryjoin="DpdpConsent.purpose_code == DpdpNotice.purpose_code",
        lazy="selectin"
    )

    audit_logs: Mapped[List["DpdpConsentAuditLog"]] = relationship("DpdpConsentAuditLog", back_populates="consent",
                                                                   cascade="all, delete-orphan", lazy="selectin")

    async def to_dict(self) -> Dict[str, Any]:
        base_dict = await super().to_dict()
        return {
            **base_dict,
            "tenant_id": self.tenant_id,
            "data_principal_id": self.data_principal_id,
            "purpose_code": self.purpose_code,
            "status": self.status,
            "form_submission_data": self.form_submission_data or {},
            "consent_given_at": self.consent_given_at.isoformat() if self.consent_given_at else None,
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "revoked_at": self.revoked_at.isoformat() if self.revoked_at else None,
            "notice_version": self.notice_version,
            "notice_text": self.notice_text,
            "notice_sha256": self.notice_sha256,
        }


class DpdpPurpose(Base, BaseMixin):
    """
    DPDP Purpose Master: Governs why data is collected and retained.
    Tied directly to Ashtadhyayi Sūtra lineages and AshtadhyayiSamjna (Grammatical Terms/Consent Types).
    """
    __tablename__ = "dpdp_purposes"

    tenant_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    purpose_code: Mapped[str] = mapped_column(String(128), unique=True, index=True, nullable=False)

    domain: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        default="GENERAL",
        index=True,
        doc="Operational domain key (e.g., 'CA_COMPLIANCE', 'SCHOOL_ADMINISTRATION', 'HOTEL_HOSPITALITY', 'AI_OPS_INFRASTRUCTURE')"
    )

    samjna_id: Mapped[Optional[UUIDType]] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("ashtadhyayi_samjnas.id", ondelete="SET NULL"), nullable=True, index=True,
        doc="Binds this statutory consent purpose directly to an Ashtadhyayi formal grammatical definition term"
    )

    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    lineage_key: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    retention_period_days: Mapped[int] = mapped_column(Integer, nullable=False, default=365)
    allowed_data_categories: Mapped[List[str]] = mapped_column(JSONB, nullable=False, default=list)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="ACTIVE")
    # Why the firm may process the data (DPDP Act s.4): consent (s.6) unless an admin names a use under s.7
    lawful_ground: Mapped[str] = mapped_column(String(40), nullable=False, default="CONSENT", server_default="CONSENT")
    ground_law: Mapped[Optional[str]] = mapped_column(Text, nullable=True, doc="The law or reason, when not consent")
    ground_set_by: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    ground_set_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    documents_node: Mapped[Optional[str]] = mapped_column(
        String(255), nullable=True, doc="SDUI node (its name) that asks a person for this purpose's documents")
    masked_entities: Mapped[Optional[List[str]]] = mapped_column(
        JSONB(none_as_null=True), nullable=True,
        doc="Kinds of personal data masked before a model sees them; none listed: the platform's identifiers")

    samjna: Mapped[Optional["AshtadhyayiSamjna"]] = relationship("AshtadhyayiSamjna", back_populates="purposes",
                                                                 lazy="selectin")
    notices: Mapped[List["DpdpNotice"]] = relationship("DpdpNotice", back_populates="purpose",
                                                       cascade="all, delete-orphan", lazy="selectin")

    async def to_dict(self) -> Dict[str, Any]:
        base_dict = await super().to_dict()
        return {
            **base_dict,
            "tenant_id": self.tenant_id,
            "purpose_code": self.purpose_code,
            "domain": self.domain,
            "samjna_term": self.samjna.name if self.samjna else None,
            "title": self.title,
            "description": self.description,
            "lineage_key": self.lineage_key,
            "retention_period_days": self.retention_period_days,
            "allowed_data_categories": self.allowed_data_categories or [],
            "status": self.status,
            "lawful_ground": self.lawful_ground or "CONSENT",
            "ground_law": self.ground_law,
            "ground_set_by": self.ground_set_by,
            "ground_set_at": self.ground_set_at.isoformat() if self.ground_set_at else None,
            "documents_node": self.documents_node,
            "masked_entities": self.masked_entities,
        }


class AbilityRule(Base):
    """
    What missions may do (guardianhub.agents.abilities), set for the organization, a purpose, a lineage or a DNA, or
    for one tool of one agent ({"use": "ask" | "never"}).
    Append-only: a change is a new row and the newest of a (level, key) holds, so who changed what, and from what,
    stays on record.
    """
    __tablename__ = "ability_rules"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    level: Mapped[str] = mapped_column(String(20), nullable=False, doc="organization | purpose | lineage | dna | tool")
    key: Mapped[str] = mapped_column(String(255), nullable=False, default="", server_default="",
                                     doc="The purpose code (upper case), lineage key, DNA id or <agent>/<tool>; empty for the organization")
    mode: Mapped[Optional[str]] = mapped_column(String(10), nullable=True, doc="shadow | enforce")
    abilities: Mapped[Dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    note: Mapped[Optional[str]] = mapped_column(Text, nullable=True, doc="Why, in the words of who set it")
    set_by: Mapped[str] = mapped_column(String(255), nullable=False)
    set_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

    __table_args__ = (Index("ix_ability_rules_level_key", "level", "key", "id"),)


class DpdpNotice(Base, BaseMixin):
    """
    DPDP Notice Table: Statutory disclosures, purpose codes, and required json-forms metadata.
    """
    __tablename__ = "dpdp_notices"

    tenant_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    purpose_code: Mapped[str] = mapped_column(
        String(128),
        ForeignKey("dpdp_purposes.purpose_code", ondelete="CASCADE"),
        nullable=False,
        index=True,
        unique=True,  # 👈 FIX: Added unique=True so foreign keys can reference this column
    )
    lineage_key: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    notice_text: Mapped[str] = mapped_column(Text, nullable=False)
    required_fields: Mapped[List[Dict[str, Any]]] = mapped_column(JSONB, nullable=False, default=list)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    purpose: Mapped[Optional["DpdpPurpose"]] = relationship("DpdpPurpose", back_populates="notices", lazy="selectin")
    consents: Mapped[List["DpdpConsent"]] = relationship("DpdpConsent", back_populates="notice",
                                                         cascade="all, delete-orphan", lazy="selectin")

    async def to_dict(self) -> Dict[str, Any]:
        base_dict = await super().to_dict()
        return {
            **base_dict,
            "tenant_id": self.tenant_id,
            "purpose_code": self.purpose_code,
            "lineage_key": self.lineage_key,
            "notice_text": self.notice_text,
            "required_fields": self.required_fields or [],
            "version": self.version
        }


class DpdpNoticeVersion(Base):
    """
    Every wording of a purpose's notice, one row per version, never changed or deleted (a database trigger refuses it).
    `dpdp_notices` holds the current one.
    """
    __tablename__ = "dpdp_notice_versions"
    __table_args__ = (UniqueConstraint("tenant_id", "purpose_code", "version", name="uq_dpdp_notice_version"),)

    id: Mapped[UUIDType] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    tenant_id: Mapped[str] = mapped_column(String(64), nullable=False)
    # No foreign key: a version outlives its purpose, as the evidence of what people were told
    purpose_code: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    notice_text: Mapped[str] = mapped_column(Text, nullable=False)
    notice_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    required_fields: Mapped[List[Dict[str, Any]]] = mapped_column(JSONB, nullable=False, default=list)
    published_by: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    published_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

    async def to_dict(self) -> Dict[str, Any]:
        return {
            "purpose_code": self.purpose_code,
            "version": self.version,
            "notice_text": self.notice_text,
            "notice_sha256": self.notice_sha256,
            "required_fields": self.required_fields or [],
            "published_by": self.published_by,
            "published_at": self.published_at.isoformat() if self.published_at else None,
        }


for _ddl in ("""
CREATE OR REPLACE FUNCTION refuse_dpdp_notice_version_change()
RETURNS TRIGGER AS $$
BEGIN
    RAISE EXCEPTION 'DPDP notice versions are evidence: a published version is never changed or deleted.';
END;
$$ LANGUAGE plpgsql;
""", "DROP TRIGGER IF EXISTS trg_dpdp_notice_versions_append_only ON dpdp_notice_versions;", """
CREATE TRIGGER trg_dpdp_notice_versions_append_only
BEFORE UPDATE OR DELETE ON dpdp_notice_versions
FOR EACH ROW EXECUTE FUNCTION refuse_dpdp_notice_version_change();
"""):
    event.listen(DpdpNoticeVersion.__table__, "after_create", DDL(_ddl).execute_if(dialect="postgresql"))


class DpdpConsentAuditLog(Base, BaseMixin):
    """
    DPDP Consent Audit Log Table: Immutable WORM (Write Once, Read Many) compliance audit trail
    enforced at the database level via a PostgreSQL BEFORE UPDATE OR DELETE trigger.
    """
    __tablename__ = "dpdp_consent_audit_logs"

    consent_id: Mapped[Optional[PG_UUID]] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("dpdp_consents.id", ondelete="SET NULL"), nullable=True, index=True
    )
    tenant_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    data_principal_id: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    action_taken: Mapped[str] = mapped_column(String(64), nullable=False)
    actor_id: Mapped[str] = mapped_column(String(128), nullable=False)
    payload_snapshot: Mapped[Dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)

    consent: Mapped[Optional["DpdpConsent"]] = relationship("DpdpConsent", back_populates="audit_logs", lazy="selectin")

    async def to_dict(self) -> Dict[str, Any]:
        base_dict = await super().to_dict()
        return {
            **base_dict,
            "consent_id": str(self.consent_id) if self.consent_id else None,
            "tenant_id": self.tenant_id,
            "data_principal_id": self.data_principal_id,
            "action_taken": self.action_taken,
            "actor_id": self.actor_id,
            "payload_snapshot": self.payload_snapshot or {}
        }


# =============================================================================
# 🛡️ AUTOMATED WORM DATABASE TRIGGER (PostgreSQL DDL Event Listener)
# =============================================================================

# =============================================================================
# 🛡️ AUTOMATED WORM DATABASE TRIGGER (Split into single-command DDLs)
# =============================================================================

# 1. Create the PL/pgSQL function
worm_func_ddl = DDL("""
CREATE OR REPLACE FUNCTION enforce_audit_worm_immutability()
RETURNS TRIGGER AS $$
BEGIN
    IF (TG_OP = 'UPDATE') THEN
        RAISE EXCEPTION 'WORM Violation: DPDP compliance audit logs are strictly immutable. Updates are prohibited.';
    ELSIF (TG_OP = 'DELETE') THEN
        RAISE EXCEPTION 'WORM Violation: DPDP compliance audit logs are strictly immutable. Deletions are prohibited.';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;
""")

# 2. Drop the old trigger if it exists
worm_drop_trigger_ddl = DDL("""
DROP TRIGGER IF EXISTS trg_worm_enforcement_dpdp_audit_logs ON dpdp_consent_audit_logs;
""")

# 3. Create the trigger
worm_create_trigger_ddl = DDL("""
CREATE TRIGGER trg_worm_enforcement_dpdp_audit_logs
BEFORE UPDATE OR DELETE ON dpdp_consent_audit_logs
FOR EACH ROW
EXECUTE FUNCTION enforce_audit_worm_immutability();
""")

# Bind all three sequential DDL events to the table creation lifecycle
event.listen(
    DpdpConsentAuditLog.__table__,
    "after_create",
    worm_func_ddl.execute_if(dialect="postgresql")
)
event.listen(
    DpdpConsentAuditLog.__table__,
    "after_create",
    worm_drop_trigger_ddl.execute_if(dialect="postgresql")
)
event.listen(
    DpdpConsentAuditLog.__table__,
    "after_create",
    worm_create_trigger_ddl.execute_if(dialect="postgresql")
)


class DpdpGrievance(Base, BaseMixin):
    """
    DPDP Grievance Ledger: Tracks complaints filed by Data Principals
    with the organization or escalated to the Data Protection Board (DPBI).
    """
    __tablename__ = "dpdp_grievances"

    tenant_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    data_principal_id: Mapped[str] = mapped_column(
        String(128), ForeignKey("dpdp_data_principals.principal_identifier", ondelete="CASCADE"), nullable=False,
        index=True
    )
    subject: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Text] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="OPEN", index=True)
    resolution_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    principal: Mapped[Optional["DpdpDataPrincipal"]] = relationship("DpdpDataPrincipal", back_populates="grievances",
                                                                    lazy="selectin")

    async def to_dict(self) -> Dict[str, Any]:
        base_dict = await super().to_dict()
        return {
            **base_dict,
            "tenant_id": self.tenant_id,
            "data_principal_id": self.data_principal_id,
            "subject": self.subject,
            "description": self.description,
            "status": self.status,
            "resolution_notes": self.resolution_notes
        }


class DpdpPrincipalFile(Base, BaseMixin):
    """
    A file a Data Principal gave the firm (Form 16, the AIS, a notice), held for one purpose. The bytes are in object
    storage, encrypted before upload; this row says whose it is, why it is held, until when, and what the latest
    DPDP audit found in it. `name` is `file_<id>`.
    """
    __tablename__ = "dpdp_principal_files"

    tenant_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    data_principal_id: Mapped[str] = mapped_column(
        String(128), ForeignKey("dpdp_data_principals.principal_identifier", ondelete="CASCADE"), nullable=False,
        index=True
    )
    purpose_code: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    file_name: Mapped[str] = mapped_column(String(255), nullable=False, doc="The name it was uploaded with")
    content_type: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    sha256: Mapped[str] = mapped_column(String(64), nullable=False, index=True, doc="Of the file as uploaded")
    storage_key: Mapped[str] = mapped_column(String(512), nullable=False, unique=True,
                                             doc="Object key in the principal files bucket (encrypted bytes)")
    mission_request_id: Mapped[Optional[str]] = mapped_column(String(128), nullable=True, index=True)
    gate: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, doc="The gate form it came through")
    uploaded_by: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    retain_until: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True,
                                                             doc="From the purpose's retention period")
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="ACTIVE", index=True,
                                        doc="ACTIVE or PURGED (bytes deleted, row kept as evidence)")
    purged_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    audit: Mapped[Dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict,
                                                  doc="Latest DPDP audit: risk level, PII types and columns, when, by whom")

    async def to_dict(self) -> Dict[str, Any]:
        base_dict = await super().to_dict()
        return {
            **base_dict,
            "tenant_id": self.tenant_id,
            "data_principal_id": self.data_principal_id,
            "purpose_code": self.purpose_code,
            "file_name": self.file_name,
            "content_type": self.content_type,
            "size_bytes": self.size_bytes,
            "sha256": self.sha256,
            "mission_request_id": self.mission_request_id,
            "gate": self.gate,
            "uploaded_by": self.uploaded_by,
            "retain_until": self.retain_until.isoformat() if self.retain_until else None,
            "status": self.status,
            "purged_at": self.purged_at.isoformat() if self.purged_at else None,
            "audit": self.audit or {},
        }


# =====================================================================
# MISSION REQUEST MODEL
# =====================================================================

class MissionRequest(Base, BaseMixinNameOptional):
    """
    Mission Request Registry: Persists orchestrator execution states,
    macro plans, and execution metadata without bloating Temporal activity payloads.
    Inherits UUID 'id', 'created_at', 'updated_at', optional 'name' (synonym for session_id),
    'title', and 'description' from BaseMixinNameOptional.
    """
    __tablename__ = "mission_requests"

    # Core Identifiers
    session_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    session_key = synonym("session_id")  # Clean ORM attribute synonym

    trace_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    parent_session_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    # Who the mission is for (lower-case email): the person who asked, or the agent account an automated mission
    # runs as. Set once when the mission is first recorded and never changed by the agents that work on it; mission
    # lists and live updates are scoped to it (a user sees their own missions, a tenant admin can see all).
    requested_by: Mapped[Optional[str]] = mapped_column(String(320), nullable=True, index=True)

    # Context layer reference: the MissionLineage (graph DB) this run belongs to. The DNA is template_id.
    # Lineages/DNAs stay in the graph; execution state lives here.
    lineage_key: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)

    # Mission & Agent Configurations
    agent_name: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    # DNA ids are dna:<gana>:<root>:<action>:<n> — easily past 100 chars
    template_id: Mapped[str] = mapped_column(String(255), nullable=False)
    active_template_id: Mapped[str] = mapped_column(String(255), nullable=False)
    assigned_mission_intent: Mapped[str] = mapped_column(Text, nullable=False)
    sub_objective: Mapped[str] = mapped_column(Text, nullable=False)
    mission_dna: Mapped[str] = mapped_column(String(255), nullable=False)
    global_context_frame: Mapped[str] = mapped_column(String(100), default="GENERIC_AUDIT", nullable=False)
    dna_expectation_contract: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Execution Parameters & Callbacks
    intervention_workflow_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    callback_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    sutram_base_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    history_limit: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    min_success_score: Mapped[float] = mapped_column(Float, default=0.7, nullable=False)
    risk_threshold: Mapped[float] = mapped_column(Float, default=0.7, nullable=False)
    is_dry_run: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    debug_mode: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # Complex JSON Payload Structures
    macro_plan: Mapped[Dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    metadata_info: Mapped[Dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)

    # Execution progress (mission ledger): written by agents as the workflow runs
    status: Mapped[str] = mapped_column(String(30), default="PENDING", nullable=False, index=True)
    current_step: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    step_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    completed_step_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    started_at: Mapped[Optional[datetime]] = mapped_column(TIMESTAMP(timezone=True), nullable=True)
    finished_at: Mapped[Optional[datetime]] = mapped_column(TIMESTAMP(timezone=True), nullable=True)

    @validates('session_id')
    def sync_session_id_to_name(self, key, value):
        self.name = value
        return value

    async def to_dict(self) -> Dict[str, Any]:
        return {
            "id": str(self.id),
            "session_id": self.session_id,
            "trace_id": self.trace_id,
            "parent_session_id": self.parent_session_id,
            "lineage_key": self.lineage_key,
            "agent_name": self.agent_name,
            "template_id": self.template_id,
            "active_template_id": self.active_template_id,
            "assigned_mission_intent": self.assigned_mission_intent,
            "sub_objective": self.sub_objective,
            "mission_dna": self.mission_dna,
            "global_context_frame": self.global_context_frame,
            "dna_expectation_contract": self.dna_expectation_contract,
            "intervention_workflow_name": self.intervention_workflow_name,
            "callback_url": self.callback_url,
            "sutram_base_url": self.sutram_base_url,
            "history_limit": self.history_limit,
            "min_success_score": self.min_success_score,
            "risk_threshold": self.risk_threshold,
            "is_dry_run": self.is_dry_run,
            "debug_mode": self.debug_mode,
            "macro_plan": self.macro_plan or {},
            "metadata": self.metadata_info or {},
            "status": self.status,
            "current_step": self.current_step,
            "step_count": self.step_count,
            "completed_step_count": self.completed_step_count,
            "error": self.error,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "finished_at": self.finished_at.isoformat() if self.finished_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class MissionStepOutput(Base, BaseMixinNameOptional):
    """
    Mission ledger: one row per executed step of a mission (keyed by session_id + step_id).

    Activities write their full output here and hand the workflow only a small reference
    ({step_id, attained, status, summary}), so Temporal payloads stay small no matter how much
    data a step produces. Downstream steps read their inputs back from this table.
    Lives in the tenant DB next to mission_requests.
    """
    __tablename__ = "mission_step_outputs"
    __table_args__ = (UniqueConstraint("session_id", "step_id", name="uq_mission_step_output"),)

    session_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    step_id: Mapped[str] = mapped_column(String(255), nullable=False)
    step_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    agent_name: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    tool_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    status: Mapped[str] = mapped_column(String(30), default="RUNNING", nullable=False)
    attained: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    data: Mapped[Any] = mapped_column(JSONB, nullable=True)
    data_bytes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    started_at: Mapped[Optional[datetime]] = mapped_column(TIMESTAMP(timezone=True), nullable=True)
    finished_at: Mapped[Optional[datetime]] = mapped_column(TIMESTAMP(timezone=True), nullable=True)

    def to_dict(self, include_data: bool = False) -> Dict[str, Any]:
        out = {
            "session_id": self.session_id,
            "step_id": self.step_id,
            "step_name": self.step_name,
            "agent_name": self.agent_name,
            "tool_name": self.tool_name,
            "status": self.status,
            "attained": self.attained,
            "summary": self.summary,
            "error": self.error,
            "data_bytes": self.data_bytes,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "finished_at": self.finished_at.isoformat() if self.finished_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
        if include_data:
            out["data"] = self.data
        return out


class KnowledgeCorpus(Base, BaseMixin):
    """
    Centralized Knowledge Corpus configuration.
    Inherits id, created_at, updated_at, name (corpus slug), title, and description from BaseMixin.
    """
    __tablename__ = "knowledge_corpora"
    __table_args__ = (UniqueConstraint("tenant_id", "name", name="uq_knowledge_corpus_tenant_name"),)

    tenant_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True, doc="Tenant identifier")
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="ACTIVE", doc="Corpus lifecycle status")
    chunking: Mapped[Dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=lambda: {"target_tokens": 512, "overlap_tokens": 64},
        doc="Chunking strategy parameters"
    )
    embedding: Mapped[Dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=lambda: {"model": "bge-m3", "dimensions": 1024},
        doc="Embedding model configuration"
    )
    facets: Mapped[List[Dict[str, Any]]] = mapped_column(
        JSONB, nullable=False, default=list,
        doc="Metadata facet definitions for filtering"
    )

    sources: Mapped[List["KnowledgeCorpusSource"]] = relationship(
        "KnowledgeCorpusSource",
        back_populates="corpus",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    async def to_dict(self) -> Dict[str, Any]:
        base_dict = await super().to_dict()
        return {
            **base_dict,
            "tenant_id": self.tenant_id,
            "status": self.status,
            "chunking": self.chunking or {},
            "embedding": self.embedding or {},
            "facets": self.facets or [],
            "sources": [await s.to_dict() for s in (self.sources or [])],
        }


class KnowledgeCorpusSource(Base, BaseMixin):
    """
    Crawl / ingestion source attached to a KnowledgeCorpus.
    Inherits id, created_at, updated_at, name (source_id), title (display label), and description from BaseMixin.
    """
    __tablename__ = "knowledge_corpus_sources"
    __table_args__ = (UniqueConstraint("corpus_id", "name", name="uq_knowledge_corpus_source_name"),)

    corpus_id: Mapped[UUIDType] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("knowledge_corpora.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True, doc="Source ID unique per corpus")
    kind: Mapped[str] = mapped_column(String(32), nullable=False, default="website", doc="website | s3 | upload | api")
    schedule: Mapped[str] = mapped_column(String(32), nullable=False, default="weekly", doc="manual | daily | weekly")
    seed_urls: Mapped[List[str]] = mapped_column(JSONB, nullable=False, default=list)
    allowed_domains: Mapped[List[str]] = mapped_column(JSONB, nullable=False, default=list)
    exclude_patterns: Mapped[List[str]] = mapped_column(JSONB, nullable=False, default=list)
    max_pages: Mapped[int] = mapped_column(Integer, nullable=False, default=500)
    max_depth: Mapped[int] = mapped_column(Integer, nullable=False, default=5)
    req_per_sec: Mapped[float] = mapped_column(Float, nullable=False, default=2.0)
    authority: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    render_js: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    default_org_tag: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    metadata_filters: Mapped[List[Dict[str, Any]]] = mapped_column(JSONB, nullable=False, default=list)
    upload_prefix: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    corpus: Mapped["KnowledgeCorpus"] = relationship("KnowledgeCorpus", back_populates="sources")

    async def to_dict(self) -> Dict[str, Any]:
        base_dict = await super().to_dict()
        return {
            **base_dict,
            "corpus_id": str(self.corpus_id),
            "kind": self.kind,
            "schedule": self.schedule,
            "seed_urls": self.seed_urls or [],
            "allowed_domains": self.allowed_domains or [],
            "exclude_patterns": self.exclude_patterns or [],
            "max_pages": self.max_pages,
            "max_depth": self.max_depth,
            "req_per_sec": self.req_per_sec,
            "authority": self.authority,
            "render_js": self.render_js,
            "default_org_tag": self.default_org_tag,
            "metadata_filters": self.metadata_filters or [],
            "upload_prefix": self.upload_prefix,
        }
