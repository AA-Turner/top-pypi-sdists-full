"""
Pydantic models for the Company Brain REST API.

The shapes mirror what the brain's REST routes answer (`/v1/brain/*`), which
in turn follow the platform's brain contract (`BrainAskResult`, `Citation`,
`Passage`...). Every model tolerates fields it does not know, so a newer
backend never breaks an older SDK; unknown fields stay readable as extra
attributes.
"""

from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

#: Where an ask looks: documents stored in xpander, or connected systems read live.
BrainScope = Literal["onsite", "external"]

#: What an ask returns: ranked, cited passages, or a written, cited answer.
BrainAskMode = Literal["passages", "answer"]

#: How a brain reads its contents: as the person asking, or as the agent.
BrainReadsAs = Literal["user", "agent"]

#: A learned fact's review state, as `list_facts` filters it.
FactStatusFilter = Literal["proposed", "approved", "rejected", "all"]

#: The Company Brain's name in `ask(brain=...)`.
COMPANY_BRAIN = "company"


class BrainModel(BaseModel):
    """Base for every brain model: extra fields are kept, never refused."""

    model_config = ConfigDict(extra="allow")


# ---- ask and read ------------------------------------------------------------------------


class Citation(BrainModel):
    """Where a passage came from; `id` opens the full item with `Brain.read`."""

    id: str
    title: str = ""
    source_kind: str = ""
    source_label: str = ""
    url_or_ref: str = ""
    page: Optional[int] = None
    para: Optional[int] = None
    onsite: bool = False
    # when the item last changed, how far an admin trusts its source (official, normal, low), and an on-site owner
    modified: Optional[str] = None
    trust: Optional[str] = None
    owner: Optional[str] = None
    truth_topics: Optional[List[str]] = None


class Passage(BrainModel):
    """One ranked passage of an ask, with its citation."""

    id: str
    text: str
    citation: Citation


class SourceQueried(BrainModel):
    """One source an ask searched, how many hits it gave and how long it took."""

    source: str
    count: int = 0
    cached: bool = False
    ms: int = 0
    dropped_reason: Optional[str] = None
    # the exact queries each source sent, so the caller can see what was tried and ask in other words
    queries: List[str] = Field(default_factory=list)


class BrainTiming(BrainModel):
    """How long an ask took end to end, and until its first result."""

    total_ms: int = 0
    first_result_ms: Optional[int] = None


class BrainConflict(BrainModel):
    """Passages that disagree about one thing, and the one the answer follows."""

    about: str = ""
    # the citation id the answer follows, and the ones that say something else
    winner: str = ""
    others: List[str] = Field(default_factory=list)
    # why: topic (its source owns the topic), trust, newer, relevance, or resolved (an admin settled it)
    reason: str = ""
    topic: Optional[str] = None


class BrainAskResult(BrainModel):
    """
    What `Brain.ask` answers.

    `status` is `ok` when the brain answered and `partial` when some sources
    answered and others did not (`continuation` asks those again); anything
    else (for example `empty`, `needs_input`, `not_connected`, `unsupported`,
    `not_configured` or `offline`) explains an empty answer in `message`.
    `passages` is set in `passages` mode, `answer` in `answer` mode;
    `citations` lists every cited item either way.
    """

    status: str = "ok"
    passages: Optional[List[Passage]] = None
    answer: Optional[str] = None
    citations: List[Citation] = Field(default_factory=list)
    sources_queried: List[SourceQueried] = Field(default_factory=list)
    timing: BrainTiming = Field(default_factory=BrainTiming)
    message: Optional[str] = None
    # needs_input: the choices to offer the person
    options: Optional[List[str]] = None
    # partial: pass back to ask the sources that did not answer again
    continuation: Optional[str] = None
    # where the passages disagree and which one the answer follows
    conflicts: Optional[List[BrainConflict]] = None
    # not_connected: where the person signs in
    connect_url: Optional[str] = None

    @property
    def ok(self) -> bool:
        """True when the brain answered: `ok`, or `partial` (some sources answered; `continuation` asks the rest)."""
        return self.status in ("ok", "partial")


class BrainReadResult(BrainModel):
    """What `Brain.read` answers: the cited item's full text and its citation."""

    status: str = "ok"
    citation: Optional[Citation] = None
    text: Optional[str] = None
    message: Optional[str] = None

    @property
    def ok(self) -> bool:
        """True when the item was opened (`status == "ok"`)."""
        return self.status == "ok"


# ---- the caller and the org --------------------------------------------------------------


class BrainVisibility(BrainModel):
    """Whether the brain is visible to the key's owner (`resolved` False: ask again soon)."""

    visible: bool
    resolved: bool = True


class BrainMe(BrainModel):
    """What the key's owner may do in the brain."""

    is_admin: bool = False
    can_create_collections: bool = False
    can_share_org_wide: bool = False


class BrainSettings(BrainModel):
    """The organization's knowledge settings."""

    members_can_create_collections: bool = False
    members_can_share_org_wide: bool = False
    agents_can_propose_facts: bool = False


# ---- collections and documents -----------------------------------------------------------


class Collection(BrainModel):
    """
    A collection of on-site documents.

    `audience` holds access tokens: `org:*`, `user:<id>`, `group:<id>` or
    `agent:<id>`. `brains` lists the ids of the brains that hold it.
    """

    id: str
    name: str
    description: Optional[str] = None
    owner_id: Optional[str] = None
    owner_name: Optional[str] = None
    project_id: Optional[str] = None
    audience: List[str] = Field(default_factory=list)
    documents: int = 0
    brains: List[str] = Field(default_factory=list)
    members_can_add_files: bool = False
    # how far it is trusted when documents disagree (official, normal, low) and the topics it is the source of truth for
    trust: Optional[str] = None
    truth_topics: List[str] = Field(default_factory=list)
    can_manage: bool = False
    can_add_files: bool = False
    version: int = 1


class DocumentAclEntry(BrainModel):
    """One entry of a document's own access list."""

    principal_type: str
    principal_id: str


class BrainDocument(BrainModel):
    """
    A document in a collection.

    `status` is `queued`, `parsing`, `ready` or `failed` and follows the
    newest version, so it shows a new version's progress while the current
    one keeps answering. `acl` is set only by `get_document`/`update_document`.
    """

    id: str
    collection_id: str
    title: str
    owner_id: Optional[str] = None
    owner_name: Optional[str] = None
    access: List[str] = Field(default_factory=list)
    version: int = 0
    current_version_id: Optional[str] = None
    status: str = "queued"
    error: Optional[str] = None
    progress: Optional[Any] = None
    step: Optional[str] = None
    pages: Optional[int] = None
    sections: Optional[int] = None
    review_by: Optional[str] = None
    cited_this_month: Optional[int] = None
    acl: Optional[List[DocumentAclEntry]] = None

    @property
    def is_ready(self) -> bool:
        """True when the document answers from its newest version."""
        return self.status == "ready"

    @property
    def is_failed(self) -> bool:
        """True when the newest version failed to ingest (see `error`)."""
        return self.status == "failed"


class DocumentIngestResult(BrainModel):
    """What adding a document or a version answers: ingestion runs in the background."""

    document_id: str
    version_id: str
    version: int = 1
    status: str = "queued"


class DocumentVersion(BrainModel):
    """One version of a document; `current` marks the one that answers."""

    id: str
    version: int
    status: str = "queued"
    pages: Optional[int] = None
    error: Optional[str] = None
    created_at: Optional[str] = None
    current: bool = False


class CurrentVersionResult(BrainModel):
    """What rolling a document to another version answers.

    `reindexing` is True when the chosen version is rebuilt first; the
    current version keeps answering until it is ready.
    """

    document_id: str
    current_version_id: Optional[str] = None
    reindexing: bool = False


class DocumentChunk(BrainModel):
    """How the parser split a document's current version."""

    id: str
    text: str
    heading_path: List[str] = Field(default_factory=list)
    page: Optional[int] = None


# ---- brains and agents -------------------------------------------------------------------


class BrainContentItem(BrainModel):
    """One thing a brain holds: a collection, or a scoped slice of an external source."""

    id: str
    kind: str
    ref: str
    name: str = ""
    scope: Optional[str] = None
    documents: Optional[int] = None
    sensitive: Optional[bool] = None


class BrainItem(BrainModel):
    """
    A brain: the built-in Company Brain (`is_company`) or a specific brain.

    The Company Brain holds everything the person asking can read, keeps its
    name and cannot be deleted. A specific brain holds the `contents` listed.
    """

    id: str
    name: str
    description: Optional[str] = ""
    is_company: bool = False
    reads_as: str = "user"
    owner_id: Optional[str] = None
    owner_name: Optional[str] = None
    project_id: Optional[str] = None
    editors: List[Any] = Field(default_factory=list)
    attachable_by: List[Any] = Field(default_factory=list)
    contents: List[BrainContentItem] = Field(default_factory=list)
    agent_count: int = 0
    agents_off: Optional[int] = None
    version: int = 1
    can_edit: bool = False


class AgentBrains(BrainModel):
    """
    What an agent reads.

    `company` is the Company Brain toggle, `brains` the specific brains
    attached, `collections` the collections attached straight to the agent.
    """

    company: bool = True
    brains: List[str] = Field(default_factory=list)
    collections: List[str] = Field(default_factory=list)
    public_agent: bool = False


class SourceSlice(BrainModel):
    """A scoped slice of an external source, for `create_brain(sources=...)`."""

    source: str
    scope: Optional[str] = None


# ---- learned facts and sources -----------------------------------------------------------


class BrainFact(BrainModel):
    """A fact an agent learned and proposed, waiting for (or past) its owner's review."""

    id: str
    text: str
    previous_text: Optional[str] = None
    title: Optional[str] = None
    kind: str = "fact"
    status: str = "proposed"
    proposed_by_agent: Optional[str] = None
    proposed_by_agent_id: Optional[str] = None
    run_id: Optional[str] = None
    proposed_at: Optional[str] = None
    audience: List[str] = Field(default_factory=list)
    target_collection: Optional[str] = None
    conflicts_with: Optional[str] = None
    conflicts: List[Dict[str, Any]] = Field(default_factory=list)
    owner_id: Optional[str] = None
    decided_by: Optional[str] = None
    decided_at: Optional[str] = None


class BrainSource(BrainModel):
    """
    A source the brain reads: on-site knowledge, or a connected system read
    live as the person (Google Drive, SharePoint, Confluence...).

    `me_connected` tells whether the key's owner has connected their own
    account; `Brain.get_source_connection` gives the sign-in link when not.
    """

    id: str
    kind: str
    name: str
    mode: Optional[str] = None
    holds: Optional[str] = None
    audience: List[str] = Field(default_factory=list)
    enabled: Optional[bool] = None
    setup: Optional[bool] = None
    connector_id: Optional[str] = None
    me_connected: Optional[bool] = None
    auth: Optional[str] = None
    connected_users: Optional[int] = None
    total_users: Optional[int] = None
    timeout_s: Optional[float] = None
    sensitive: bool = False
    cache_ttl_s: Optional[int] = None
    keep_copy: bool = False
    routing_hints: List[Any] = Field(default_factory=list)
    # how far it is trusted when documents disagree (official, normal, low) and the topics it is the source of truth for
    trust: Optional[str] = None
    truth_topics: List[str] = Field(default_factory=list)
    asks_this_month: Optional[int] = None
    scope: Optional[Dict[str, Any]] = None
    speed: Optional[Dict[str, Any]] = None


class SourceConnection(BrainModel):
    """The key owner's own connection to a source, and a sign-in link when missing."""

    source_id: str
    connected: bool = False
    connect_url: Optional[str] = None
    reason: Optional[str] = None
    account: Optional[Dict[str, Any]] = None
    required_scopes: List[str] = Field(default_factory=list)
