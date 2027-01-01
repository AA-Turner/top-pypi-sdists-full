"""Pydantic models for request/response validation."""

import json
import re
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional, Union

import structlog
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    RootModel,
    SecretStr,
    field_validator,
    model_validator,
)

from rasa.builder import config
from rasa.builder.copilot.mcp_server.tools.expected_tools import (
    ExpectedTool,
    ExpectedToolGroup,
)
from rasa.builder.copilot.mcp_server.tools.scenario import ScenarioType
from rasa.builder.copilot.modes.plan.models import NEW_AGENT_PLAN_KIND, PlanStatus
from rasa.builder.llm_call import DEFAULT_SCHEMA_NAME
from rasa.cli.scaffold import ProjectTemplateName
from rasa.shared.importers.importer import TrainingDataImporter

structlogger = structlog.get_logger()


class PromptRequest(BaseModel):
    """Request model for prompt-to-bot endpoint."""

    prompt: str = Field(
        ..., min_length=1, max_length=10000, description="The skill description prompt"
    )

    @field_validator("prompt")
    @classmethod
    def validate_prompt(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Prompt cannot be empty or whitespace only")
        return v.strip()


class TemplateRequest(BaseModel):
    """Request model for template-to-bot endpoint."""

    template_name: ProjectTemplateName = Field(
        ...,
        description=f"The template name to use ({ProjectTemplateName.MANTLE.value})",
    )

    @field_validator("template_name")
    @classmethod
    def validate_template_name(cls, v: Any) -> Any:
        # The builder always scaffolds the Mantle starter, so a CALM template
        # name would label Mantle files as a CALM project.
        if v is not ProjectTemplateName.MANTLE:
            raise ValueError(
                f"Template name must be {ProjectTemplateName.MANTLE.value}"
            )
        return v


class CreateBranchRequest(BaseModel):
    """Request model for creating a branch of an agent."""

    name: str = Field(..., description="Name of the new branch")
    from_ref: Optional[str] = Field(
        None,
        description=(
            "Branch name or commit SHA the new branch starts from. Defaults to "
            "the head of `main`."
        ),
    )


class PublishBranchRequest(BaseModel):
    """Request model for publishing a branch of an agent."""

    comment: Optional[str] = Field(
        None,
        max_length=1000,
        description="Comment stored on the new version. Blank means none.",
    )

    @field_validator("comment")
    @classmethod
    def blank_comment_is_none(cls, value: Optional[str]) -> Optional[str]:
        """Strip the comment and turn a blank one into `None`."""
        return (value or "").strip() or None


class BranchContributor(BaseModel):
    """A person whose commits are on a branch, as the commits name them."""

    name: str = Field(..., description="Author name of the commits")
    email: str = Field(..., description="Author email of the commits")


class BranchInfo(BaseModel):
    """One branch of an agent."""

    name: str = Field(..., description="Branch name")
    head_sha: str = Field(..., description="SHA of the branch's latest commit")
    ahead: int = Field(..., description="Commits on the branch that main lacks")
    behind: int = Field(..., description="Commits on main that the branch lacks")
    last_commit_author: str = Field(..., description="Author of the latest commit")
    last_commit_date: str = Field(
        ..., description="Committer date of the latest commit (ISO 8601)"
    )
    has_checkout: bool = Field(
        ..., description="Whether the branch currently has a checkout on disk"
    )
    authors: List[str] = Field(
        ...,
        description=(
            "User ids behind the branch's changes, newest first, from commits "
            "that name the user id as co-author; for main, whoever published "
            "the latest version"
        ),
    )
    contributors: List[BranchContributor] = Field(
        default_factory=list,
        description=(
            "People whose commits main lacks, newest first, without Rasa's own "
            "commits; empty for main"
        ),
    )


class BranchListResponse(BaseModel):
    """Response model for listing an agent's branches."""

    branches: List[BranchInfo] = Field(..., description="The agent's branches")


class VersionInfo(BaseModel):
    """One published version of an agent."""

    version: int = Field(..., description="Version number")
    name: str = Field(..., description="Name of the version's tag, e.g. `v3`")
    sha: str = Field(..., description="SHA of the commit the version tags")
    created_at: datetime = Field(..., description="When the version was tagged")
    comment: Optional[str] = Field(
        None, description="Comment given when the version was published"
    )
    restored_from: Optional[int] = Field(
        None, description="Version this one restored, if it was a restore"
    )
    published_by: Optional[str] = Field(
        None, description="User id of whoever published the version, if recorded"
    )


class PublishResult(BaseModel):
    """The version created by publishing a branch."""

    model_config = ConfigDict(frozen=True)

    version: int = Field(..., description="Number of the new version")
    sha: str = Field(..., description="SHA of the merge commit on main")


class RestoreResult(BaseModel):
    """The version created by restoring an earlier version."""

    model_config = ConfigDict(frozen=True)

    version: int = Field(..., description="Number of the new version")
    sha: str = Field(..., description="SHA of the restore commit on main")
    restored_from: int = Field(..., description="Number of the restored version")


class UpdateBranchResult(BaseModel):
    """The outcome of updating a branch from `main`."""

    model_config = ConfigDict(frozen=True)

    sha: str = Field(..., description="SHA of the branch head after the update")
    updated: bool = Field(..., description="Whether a merge commit was created")
    kept_from_branch: List[str] = Field(
        ...,
        description="Files both sides changed, where the branch's version was kept",
    )


class BranchChanges(BaseModel):
    """The files a branch adds, changes and removes compared to `main`."""

    model_config = ConfigDict(frozen=True)

    added: List[str] = Field(..., description="Files only the branch has")
    changed: List[str] = Field(..., description="Files whose content differs")
    removed: List[str] = Field(..., description="Files the branch deleted")


class VersionListResponse(BaseModel):
    """Response model for listing an agent's versions."""

    versions: List[VersionInfo] = Field(..., description="The agent's versions")


class GitPushStatus(str, Enum):
    """How the remote branch stands after a push."""

    PUSHED = "pushed"
    UP_TO_DATE = "up_to_date"
    BEHIND = "behind"


class GitLastPush(BaseModel):
    """The outcome of the checkout's last push, kept until the next one."""

    model_config = ConfigDict(frozen=True)

    pushed_at: datetime = Field(..., description="When the push finished (UTC).")
    status: Optional[GitPushStatus] = Field(
        default=None, description="How the remote branch stands. Unset when it failed."
    )
    branch: Optional[str] = Field(
        default=None, description="Remote branch that was pushed."
    )
    commit_sha: Optional[str] = Field(
        default=None, description="Head of the remote branch after the push."
    )
    error_code: Optional[str] = Field(
        default=None, description="Code of the failure, as `/git/push` answered it."
    )
    error: Optional[str] = Field(
        default=None, description="Message of the failure, as `/git/push` answered it."
    )


class GitStatusResponse(BaseModel):
    """Response model for Git status information."""

    current_branch: str = Field(..., description="Current Git branch")
    uncommitted_changes: bool = Field(
        ..., description="Whether there are uncommitted changes"
    )
    last_push: Optional[GitLastPush] = Field(
        default=None,
        description="The checkout's last push, or none if it was never pushed.",
    )
    unpushed_commits: Optional[int] = Field(
        default=None,
        description="Commits on the branch that the repository does not have, "
        "or none if git cannot count them.",
    )


class GitCommitInfo(BaseModel):
    """Author and message for a commit."""

    author: str = Field(..., description="Author of the commit")
    email: str = Field(..., description="Email of the author")
    message: Optional[str] = Field(None, description="Message of the commit")
    co_authored_by: Optional[str] = Field(
        default=None, description="Who the Co-authored-by trailer names"
    )


# Follows `git check-ref-format`: no option-like start, no `..`, empty or hidden
# component, and no component or name ending in `.lock`, `.` or `/`.
_GIT_PUSH_BRANCH_PATTERN = re.compile(
    r"(?![-/.])(?!.*(?:\.\.|//|/\.|\.lock/))(?!.*(?:[/.]|\.lock)$)[\w./-]+"
)
_GIT_PUSH_URL_PATTERN = re.compile(
    r"^https://(?P<host>[A-Za-z0-9.-]+)/[\w.-]+(?:/[\w.-]+)+\.git$"
)
_GIT_AUTHORIZATION_PATTERN = re.compile(r"^(Basic|Bearer) [A-Za-z0-9+/=._~-]+$")


class GitAccess(BaseModel):
    """Studio's answer to which repository the agent goes to, and as whom.

    Studio sends it to the builder only, never to a browser. The URL is still
    checked against the allowed hosts, so a wrong Studio answer cannot send the
    credential elsewhere. Git settings that could rewrite the URL are refused
    when the push runs (`rasa.builder.git_remote`).
    """

    # A validation error would otherwise quote the credential it was given.
    model_config = ConfigDict(
        frozen=True, hide_input_in_errors=True, str_strip_whitespace=True
    )

    url: str = Field(
        ..., description="HTTPS clone URL ending in `.git`, without credentials."
    )
    branch: str = Field(
        ..., description="Remote default branch, which the agent's `main` goes to."
    )
    authorization: SecretStr = Field(
        ..., description="`Authorization` header value for git over HTTPS."
    )
    author_name: str = Field(..., min_length=1, max_length=200)
    author_email: str = Field(..., min_length=3, max_length=320)

    @field_validator("url")
    @classmethod
    def validate_url(cls, value: str) -> str:
        """Accept only HTTPS URLs on an allowed host, without user info."""
        match = _GIT_PUSH_URL_PATTERN.fullmatch(value)
        if not match:
            raise ValueError(
                "Repository URL must look like https://host/owner/repo.git"
            )
        if match.group("host").lower() not in config.GIT_PUSH_ALLOWED_HOSTS:
            raise ValueError("Pushing to this host is not allowed")
        return value

    @field_validator("branch")
    @classmethod
    def validate_branch(cls, value: str) -> str:
        """Reject names git would read as an option or a revision range."""
        if not _GIT_PUSH_BRANCH_PATTERN.fullmatch(value):
            raise ValueError("Invalid branch name")
        return value

    @field_validator("authorization")
    @classmethod
    def validate_authorization(cls, value: SecretStr) -> SecretStr:
        """Accept one Basic or Bearer credential, which git sends as a header."""
        if not _GIT_AUTHORIZATION_PATTERN.fullmatch(value.get_secret_value()):
            raise ValueError("Must be a Basic or Bearer credential")
        return value

    @field_validator("author_name", "author_email")
    @classmethod
    def validate_identity(cls, value: str) -> str:
        """Reject characters that would break the commit header."""
        if any(char in value for char in "<>\n\r\0"):
            raise ValueError("Must not contain <, > or control characters")
        return value


class GitPushResponse(BaseModel):
    """Result of a push to a remote repository."""

    commit_sha: str = Field(..., description="Head of the checkout's remote branch.")
    branch: str = Field(..., description="Remote branch of the request's checkout.")
    pushed: bool = Field(..., description="Whether any branch was pushed.")
    status: GitPushStatus = Field(
        ...,
        description=(
            "`pushed` when commits were sent, `up_to_date` when the remote "
            "branch is at the agent's commit, `behind` when the remote branch "
            "has commits on top of the agent's, which the agent does not have."
        ),
    )


class GitPullStatus(str, Enum):
    """Outcome of a pull from a remote repository."""

    OK = "ok"
    CONFLICT = "conflict"
    BRANCH_DELETED = "branch_deleted"
    UNCOMMITTED_CHANGES = "uncommitted_changes"
    UNSAFE_CONTENT = "unsafe_content"
    UNREACHABLE = "unreachable"
    ACCESS_REFUSED = "access_refused"
    BUSY = "busy"
    AGENT_ID_MISMATCH = "agent_id_mismatch"


class GitPullRequest(BaseModel):
    """Request model for pulling an agent's branch from its repository."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    discard_local: bool = Field(
        False,
        description="Replace the branch with the repository's version.",
    )
    expected_head: Optional[str] = Field(
        None,
        pattern=r"^[0-9a-f]{40}$",
        description="The branch head the client saw; required to discard.",
    )

    @model_validator(mode="after")
    def _require_expected_head_to_discard(self) -> "GitPullRequest":
        if self.discard_local and self.expected_head is None:
            raise ValueError("expected_head is required when discard_local is true")
        return self


class GitPullResponse(BaseModel):
    """Result of a pull from a remote repository."""

    model_config = ConfigDict(frozen=True)

    status: GitPullStatus = Field(..., description="Outcome of the pull.")
    head: Optional[str] = Field(
        None, description="Head of the checkout's branch after the pull."
    )
    updated: bool = Field(
        False, description="True when this pull moved the checkout's branch."
    )
    conflict_authors: List[str] = Field(
        default_factory=list,
        description="Authors of the remote commits that conflict with the branch.",
    )


class GitHubToBotRequest(BaseModel):
    """Request model for github-to-bot endpoint.

    This endpoint is used to initialize the bot from a public GitHub repository.
    """

    repo_url: str = Field(
        ...,
        min_length=1,
        description="HTTPS URL of the public GitHub repository to clone.",
    )
    branch: Optional[str] = Field(
        None,
        description="Branch to checkout. Defaults to the repository's default branch.",
    )

    @field_validator("repo_url")
    @classmethod
    def validate_repo_url(cls, v: str) -> str:
        """Validate that the repository URL is a valid HTTPS GitHub URL.

        This prevents command injection and SSRF attacks by ensuring only
        valid GitHub.com URLs are accepted. URLs must match the exact pattern
        https://github.com/owner/repo[.git] - no other domains are allowed.
        """
        import re

        v = v.strip()
        # Remove trailing slash if present
        # (for convenience when copying URLs from browser)
        v = v.rstrip("/")

        # Must be HTTPS
        if not v.startswith("https://"):
            raise ValueError("Repository URL must be an HTTPS URL")

        # SECURITY: Only accept github.com URLs to prevent SSRF attacks
        # The pattern explicitly requires "github.com" (not subdomains or other domains)
        # Matches: https://github.com/owner/repo or https://github.com/owner/repo.git
        # Rejects: https://evil.com/*, https://internal-git/*, etc.
        github_pattern = r"^https://github\.com/[\w\-\.]+/[\w\-\.]+(?:\.git)?$"
        if not re.match(github_pattern, v):
            raise ValueError(
                "Repository URL must be a valid GitHub URL in the format: "
                "https://github.com/owner/repo or https://github.com/owner/repo.git"
            )

        return v

    @field_validator("branch")
    @classmethod
    def validate_branch(cls, v: Optional[str]) -> Optional[str]:
        """Validate branch name to prevent command injection.

        Git branch names have specific rules. This validator ensures the branch
        name doesn't contain shell metacharacters or other dangerous content.
        """
        import re

        if v is None:
            return v

        v = v.strip()

        # Empty branch name is not allowed
        if not v:
            return None

        # Branch names cannot contain: space, ~, ^, :, ?, *, [, \, .., @{
        # They cannot start with . or end with .lock or /
        # This pattern allows alphanumeric, dash, underscore, dot, and forward slash
        branch_pattern = r"^[a-zA-Z0-9][\w\-\./]*[a-zA-Z0-9]$|^[a-zA-Z0-9]$"
        if not re.match(branch_pattern, v):
            raise ValueError(
                "Branch name can only contain alphanumeric characters, "
                "hyphens, underscores, dots, and forward slashes"
            )

        # Additional checks for dangerous patterns
        dangerous_patterns = ["..", "@{", " ", "~", "^", ":", "?", "*", "[", "\\"]
        for pattern in dangerous_patterns:
            if pattern in v:
                raise ValueError(f"Branch name cannot contain '{pattern}'")

        if v.startswith(".") or v.endswith(".lock") or v.endswith("/"):
            raise ValueError("Invalid branch name format")

        return v


class CommitFileContents(BaseModel):
    """Original and modified contents of a file in a commit."""

    status: str = Field(..., description="Status of the file")
    content_original: str | None = Field(
        None, description="Original file content. None if file is binary."
    )
    content_modified: str | None = Field(
        None, description="Modified file content. None if file is binary."
    )
    path_original: str | None = Field(
        None, description="Original file path (Only for renamed files)"
    )
    path_modified: str | None = Field(
        None, description="Modified file path (Only for renamed files)"
    )

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: str) -> str:
        if v not in ["R", "A", "M", "D"]:
            raise ValueError(f"Invalid status: {v}, must be one of R, A, M, D")
        return v


class CommitDiffWithContentsResponse(BaseModel):
    """Response model for commit diff with file contents."""

    files: Dict[str, CommitFileContents] = Field(
        ...,
        description=(
            "Dictionary mapping file paths to their original and modified contents"
        ),
    )


class RestoreFromBackupRequest(BaseModel):
    """Request model for backup-to-bot endpoint."""

    presigned_url: str = Field(
        ...,
        min_length=1,
        description="Presigned URL to download tar.gz backup file.",
    )

    @field_validator("presigned_url")
    @classmethod
    def validate_presigned_url(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Presigned URL cannot be empty or whitespace only")

        # Basic URL validation
        url = v.strip()
        if not url.startswith(("http://", "https://")):
            raise ValueError("Presigned URL must be a valid HTTP/HTTPS URL")

        return url


class BotDataUpdateRequest(BaseModel):
    """Request model for bot data updates."""

    domain_yml: Optional[str] = Field(None, alias="domain.yml")
    flows_yml: Optional[str] = Field(None, alias="flows.yml")
    config_yml: Optional[str] = Field(None, alias="config.yml")

    # Allow using either field names or aliases when creating the model
    model_config = ConfigDict(populate_by_name=True)


class BotData(BaseModel):
    """Data of a running assistant."""

    domain: Dict[str, Any] = Field(..., description="The domain of the assistant.")
    flows: Dict[str, Any] = Field(..., description="The flows of the assistant.")


class AssistantInfo(BaseModel):
    """Basic information about the loaded assistant."""

    assistant_id: Optional[str] = Field(
        None,
        description=(
            "Assistant identifier coming from `assistant_id` in the model "
            "metadata (config.yml)."
        ),
    )


class ActiveJob(BaseModel):
    """The job that runs in an agent's workspace."""

    model_config = ConfigDict(frozen=True)

    id: str = Field(..., description="Job id, for `GET /job-events/<job_id>`.")
    kind: str = Field(..., description="Job kind, for example `build`.")
    branch: str = Field(..., description="Branch the job works on.")
    last_seq: int = Field(..., description="`seq` of the job's last event; 0 if none.")
    plan_id: Optional[str] = Field(
        None, description="Plan the job works on; only for the thread's owner."
    )
    thread_id: Optional[str] = Field(
        None, description="Thread the job reports to; only for its owner."
    )


class OpenPlan(BaseModel):
    """A `draft` or `failed` plan in one of the caller's threads."""

    model_config = ConfigDict(frozen=True)

    id: str = Field(..., description="Plan id.")
    kind: str = Field(
        default=NEW_AGENT_PLAN_KIND,
        description="Plan kind; always `new_agent` in v1.",
    )
    status: PlanStatus = Field(..., description="`draft` or `failed`.")
    thread_id: str = Field(..., description="Thread the plan belongs to.")


class AgentStateResponse(BaseModel):
    """What Studio needs on page load to pick the layout and the thread."""

    model_config = ConfigDict(frozen=True)

    empty: bool = Field(
        ..., description="Whether `main` holds nothing but the builder's template."
    )
    active_job: Optional[ActiveJob] = Field(
        ..., description="The running job, or null."
    )
    open_plans: List[OpenPlan] = Field(..., description="The caller's open plans.")
    plan_thread_id: Optional[str] = Field(
        ...,
        description="The caller's thread where plan mode last ran, or null.",
    )


class ApiErrorResponse(BaseModel):
    """API error response model."""

    status: Literal["error"] = "error"
    error: str = Field(...)
    details: Optional[Dict[str, Any]] = Field(None)


class ToolInfo(BaseModel):
    """A `@tool` function defined in the agent project."""

    name: str = Field(..., description="Tool name (the Python function name).")
    description: str = Field(..., description="Description passed to `@tool`.")
    path: str = Field(
        ...,
        description="File defining the tool, relative to the project root.",
    )
    skill_id: Optional[str] = Field(
        None,
        description="Skill owning the tool; null for shared `tools/*.py` tools.",
    )
    source: Optional[str] = Field(
        None,
        description=(
            "Source of the tool function, decorators included; null when it "
            "cannot be located (e.g. a callable object instead of a `def`)."
        ),
    )
    editable: bool = Field(
        False,
        description=(
            "Whether the tool can be edited by saving `defined_in` through "
            "`PUT /api/tool-files`: true when the function's code is in a "
            "project file. False for tools from outside the project and tools "
            "without `source`."
        ),
    )
    defined_in: Optional[str] = Field(
        None,
        description=(
            "File holding the function's code, relative to the project root. "
            "Usually the same as `path`. It differs when the file at `path` "
            "imports the tool from another tool file: if `tools/shared.py` "
            "does `from tools.common import lookup`, the `lookup` entry with "
            "`path` `tools/shared.py` has `defined_in` `tools/common.py`. "
            "Null when the code is outside the project or cannot be located."
        ),
    )
    start_line: Optional[int] = Field(
        None,
        description=(
            "First line (1-based) of the function in `defined_in`, decorators "
            "included; null unless `editable`."
        ),
    )
    end_line: Optional[int] = Field(
        None,
        description=(
            "Last line (1-based) of the function in `defined_in`; null unless "
            "`editable`."
        ),
    )
    used_by: List[str] = Field(
        default_factory=list,
        description=(
            "Ids of the skills that use the tool, sorted: the owning skill for a "
            "skill's own tool; for a shared tool, each skill listing it in "
            "`import_tools` without an own tool of that name (the `source: "
            '"shared"` rows of `GET /api/skills`). Empty when no skill imports '
            "a shared tool."
        ),
    )


class ToolLoadError(BaseModel):
    """A tool file that fails to load, which also fails `rasa train`."""

    path: str = Field(..., description="File path, relative to the project root.")
    message: str = Field(..., description="Why the file could not be loaded.")


class ToolsResponse(BaseModel):
    """Response model for the tools endpoint."""

    tools: List[ToolInfo] = Field(..., description="Tools, sorted by name.")
    errors: List[ToolLoadError] = Field(
        ..., description="Tool files that fail to load, one entry per file."
    )


class SkillToolRef(BaseModel):
    """A tool or MCP import pattern a skill declares, without importing code."""

    model_config = ConfigDict(frozen=True)

    name: str = Field(
        ...,
        description=(
            "Bare tool name, without any `mcp/` prefix, when `kind` is `tool`. "
            "The pattern itself, such as `card_*` or `*`, when `kind` is "
            "`pattern`."
        ),
    )
    kind: Literal["tool", "pattern"] = Field(
        "tool",
        description=(
            "`tool` for a named skill-local, shared, or MCP tool. `pattern` for "
            "an `mcp/<server-id>:*` or `mcp/<server-id>:<prefix>*` import; the "
            "matched tools are not known until the agent starts or reloads."
        ),
    )
    source: Literal["skill", "shared", "mcp"] = Field(
        ...,
        description=(
            "`skill` for a `@tool` in the skill's own tool files, `shared` for an "
            "agent-root tool listed in `import_tools`, `mcp` for an "
            "`mcp/<server-id>:<tool-name>` import or an "
            "`mcp/<server-id>:*` / `mcp/<server-id>:<prefix>*` pattern."
        ),
    )
    mcp_server: Optional[str] = Field(
        None, description="MCP server id; null unless `source` is `mcp`."
    )
    gated: bool = Field(
        False,
        description="Whether a `requires` condition gates the tool in this skill.",
    )
    requires_confirmation: bool = Field(
        False,
        description="Whether the tool asks the user to confirm before it runs.",
    )


class SkillResponseRef(BaseModel):
    """A response a skill defines in its `responses.yml` or references."""

    model_config = ConfigDict(frozen=True)

    name: str = Field(..., description="Response name (`utter_*`).")
    defined_in: Optional[str] = Field(
        None,
        description=(
            "`responses.yml` whose definition wins the merge, keyed like "
            "`GET /api/files`; null for a bundled default or an undefined response."
        ),
    )
    defined_in_skill: bool = Field(
        False, description="Whether the skill's own `responses.yml` defines it."
    )
    referenced: bool = Field(
        False, description="Whether the skill's steps, triggers, or tools use it."
    )
    overridden: bool = Field(
        False,
        description=(
            "Whether the skill defines it but another `responses.yml` wins "
            "(the top-level one, or a skill folder that sorts later)."
        ),
    )
    missing: bool = Field(
        False,
        description="Whether the skill references it but nothing defines it.",
    )


class SkillInfo(BaseModel):
    """A skill folder of the agent project, whether or not it loads."""

    id: str = Field(..., description="Skill id (the skill folder name).")
    name: Optional[str] = Field(
        None, description="`name` from skill.md; null if unset or the skill is broken."
    )
    description: Optional[str] = Field(
        None,
        description="`description` from skill.md; null if unset or broken.",
    )
    path: str = Field(
        ..., description="Skill folder path, relative to the project root."
    )
    error: Optional[str] = Field(
        None,
        description=(
            "Why the skill fails to load (which also fails `rasa train`); "
            "null when it loads."
        ),
    )
    files: Dict[str, Optional[str]] = Field(
        ...,
        description=(
            "Every file in the skill folder, keyed like `GET /api/files`; "
            "`null` for binary files."
        ),
    )
    tools: List[SkillToolRef] = Field(
        default_factory=list,
        description=(
            "Tools and MCP import patterns the skill declares, sorted by name; "
            "empty if broken."
        ),
    )
    responses: List[SkillResponseRef] = Field(
        default_factory=list,
        description=(
            "Responses the skill defines or references, sorted by name; "
            "empty if broken."
        ),
    )


class SkillsResponse(BaseModel):
    """Response model for the skills endpoint."""

    skills: List[SkillInfo] = Field(
        ..., description="One entry per skill folder, sorted by name or id."
    )


class EvalScenarioInfo(BaseModel):
    """A scenario file under `eval/scenarios/`, whether or not it is valid."""

    slug: str = Field(..., description="Scenario slug (the file name stem).")
    path: str = Field(
        ..., description="Scenario file path, keyed like `GET /api/files`."
    )
    name: Optional[str] = Field(
        default=None, description="`scenario.name`; null if the scenario is invalid."
    )
    description: Optional[str] = Field(
        default=None,
        description=(
            "`scenario.description`; null if the scenario is invalid or sets "
            "no description."
        ),
    )
    type: Optional[ScenarioType] = Field(
        default=None,
        description=(
            "`scenario.type`; null if the scenario is invalid or sets no type."
        ),
    )
    simulation_context: Optional[str] = Field(
        default=None,
        description="`scenario.simulation_context`; null if the scenario is invalid.",
    )
    criteria: Optional[List[str]] = Field(
        default=None,
        description="`scenario.goals.criteria`; null if the scenario is invalid.",
    )
    initial_slots: Optional[Dict[str, Any]] = Field(
        default=None,
        description=(
            "Starting values from `scenario.setup.initial_memory` (Mantle) or "
            "`scenario.setup.initial_slots` (CALM); null if the scenario is invalid."
        ),
    )
    assertions: Optional[List[Dict[str, Any]]] = Field(
        default=None,
        description="`scenario.goals.assertions`; null if the scenario is invalid.",
    )
    expected_tools: Optional[List[Union[ExpectedTool, ExpectedToolGroup]]] = Field(
        default=None,
        description=(
            "`scenario.goals.expected_tools`, normalised; null if the scenario "
            "is invalid."
        ),
    )
    error: Optional[str] = Field(
        default=None,
        description=(
            "Why the scenario fails validation (which also fails "
            "`evaluate_agent`); null when it is valid."
        ),
    )
    content: Optional[str] = Field(
        ..., description="Raw file contents; null if the file is not UTF-8."
    )


class EvalScenariosResponse(BaseModel):
    """Response model for the eval scenarios endpoint."""

    scenarios: List[EvalScenarioInfo] = Field(
        ..., description="One entry per scenario file, sorted by path."
    )


class EvalBatch(BaseModel):
    """One eval batch, a folder under `eval/results/`."""

    id: str = Field(..., description="Batch folder name, e.g. `2026-10-26_12-26-14`.")
    summary: Any = Field(
        ...,
        description=(
            "The batch's `summary.json`, unchanged; null if it is missing or "
            "not valid JSON."
        ),
    )
    start: Any = Field(
        ...,
        description=(
            "The batch's `start.json`, unchanged; null if it is missing or "
            "not valid JSON."
        ),
    )
    updated_at: str = Field(
        ...,
        description=(
            "When a file of the batch last changed, as an ISO 8601 UTC timestamp."
        ),
    )


class EvalBatchListResponse(RootModel[List[EvalBatch]]):
    """Response model for the eval batches endpoint: one entry per batch."""


class EvalBatchStartedRun(BaseModel):
    """A run that has started and has no result file yet."""

    scenario_slug: str = Field(..., description="Slug of the run's scenario.")
    run_index: int = Field(..., description="1-based index of the run.")
    started_at: str = Field(
        ...,
        description="When the run started, from its `run_<N>.started.json` marker.",
    )


class EvalBatchResponse(BaseModel):
    """Response model for the eval batch endpoint."""

    runs: List[Any] = Field(
        ...,
        description=(
            "Every `<scenario_slug>/run_<N>.json` of the batch, unchanged, sorted "
            "by scenario slug and run index. Files that are not valid JSON yet, "
            "such as one still being written, are left out."
        ),
    )
    started: List[EvalBatchStartedRun] = Field(
        ...,
        description=(
            "Runs in progress: those with a `run_<N>.started.json` marker and no "
            "`run_<N>.json`, sorted by scenario slug and run index. A run in "
            "neither list has not started; compare against the scenarios and "
            "`run_count` of the batch's `start.json`. Empty for a batch with no "
            "`start.json`."
        ),
    )


class VoiceInfo(BaseModel):
    """One voice offered by `GET /voices`."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    provider: str = Field(..., description="Speech provider, e.g. `deepgram`.")
    voice: str = Field(..., description="The provider's voice id.")
    name: str = Field(..., description="Display name of the voice.")
    language: str = Field(
        ..., description="Primary BCP 47 language subtag the voice speaks."
    )
    gender: str = Field(..., description="Gender label supplied by the provider.")
    accent: str = Field(..., description="Accent label supplied by the provider.")
    traits: str = Field(..., description="Provider-supplied description of the voice.")


class VoiceListResponse(BaseModel):
    """Response model for the voice menu endpoint."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    voices: List[VoiceInfo] = Field(..., description="Voices available to the agent.")


class VoiceChoice(BaseModel):
    """A voice the agent speaks with, from the menu of `GET /voices`."""

    model_config = ConfigDict(extra="forbid")

    provider: str = Field(..., description="Speech provider, e.g. `deepgram`.")
    voice: str = Field(..., description="The provider's voice id.")


class AgentBehavior(BaseModel):
    """The behavior settings of a valid `agent.yml`; unset text fields are ""."""

    language: str = Field(
        ..., description="`agent.language`; the effective value, `en` if unset."
    )
    persona: str = Field(..., description="`agent.persona`.")
    rules: List[str] = Field(..., description="Top-level `rules`.")
    text_rules: str = Field(..., description="`orchestrator.text_rules`.")
    voice_rules: str = Field(..., description="`orchestrator.voice_rules`.")
    routing_no_active_skill: str = Field(
        ..., description="`prompts.routing_no_active_skill`."
    )
    tts: Optional[VoiceChoice] = Field(
        default=None,
        description=(
            "The voice of the speech model group `voice.tts` names in "
            "`integrations.yml`, or the Inspector's own voice when `voice.tts` "
            "is unset; null when the group is not in a shape the builder reads."
        ),
    )


class BehaviorResponse(BaseModel):
    """Response model for the behavior endpoint."""

    behavior: Optional[AgentBehavior] = Field(
        ..., description="Parsed behavior settings; null when `error` is set."
    )
    error: Optional[str] = Field(
        ...,
        description=(
            "Why agent.yml fails to load (which also fails `rasa train`); "
            "null when it loads."
        ),
    )
    content: Optional[str] = Field(
        ...,
        description=(
            "Raw agent.yml text, whether or not it loads; null when the file "
            "is missing or not UTF-8 text."
        ),
    )


class BehaviorFields(BaseModel):
    """Behavior settings to change; a field left out stays as it is."""

    model_config = ConfigDict(extra="forbid")

    persona: Optional[str] = Field(default=None, description="`agent.persona`.")
    language: Optional[str] = Field(
        default=None, description="`agent.language`, a BCP 47 code."
    )
    rules: Optional[List[str]] = Field(default=None, description="Top-level `rules`.")
    text_rules: Optional[str] = Field(
        default=None, description="`orchestrator.text_rules`."
    )
    voice_rules: Optional[str] = Field(
        default=None, description="`orchestrator.voice_rules`."
    )
    routing_no_active_skill: Optional[str] = Field(
        default=None, description="`prompts.routing_no_active_skill`."
    )
    tts: Optional[VoiceChoice] = Field(
        default=None,
        description=(
            "A voice from `GET /voices`. Written as `voice.tts` and `voice.asr` "
            "in `agent.yml`, naming speech model groups in `integrations.yml` "
            "for `agent.language`. Its language must match `agent.language`."
        ),
    )

    @model_validator(mode="after")
    def _reject_explicit_nulls(self) -> "BehaviorFields":
        """Refuse `null` values: a field is either changed or left out."""
        nulls = sorted(
            name for name in self.model_fields_set if getattr(self, name) is None
        )
        if nulls:
            raise ValueError(f"Fields must not be null: {', '.join(nulls)}.")
        return self


class BehaviorUpdateRequest(BaseModel):
    """Request model for editing the behavior settings in agent.yml."""

    model_config = ConfigDict(extra="forbid")

    fields: BehaviorFields = Field(..., description="Settings to change.")


class BehaviorFinding(BaseModel):
    """One problem found while validating an edit of the behavior settings."""

    code: str = Field(..., description="Stable identifier of the problem.")
    message: str = Field(..., description="Human-readable description.")
    severity: Literal["error", "warning"] = Field(...)
    docs_url: Optional[str] = Field(default=None)


class BehaviorUpdateResponse(BaseModel):
    """Response model for a successful edit of the behavior settings."""

    branch: str = Field(..., description="Branch holding the edit.")
    base_branch: str = Field(..., description="Branch the request named.")
    commit_sha: str = Field(..., description="HEAD of `branch` after the edit.")
    branch_created: bool = Field(
        ..., description="Whether a draft branch was created off `main`."
    )
    behavior: Optional[AgentBehavior] = Field(
        ..., description="The behavior settings after the edit."
    )
    warnings: List[BehaviorFinding] = Field(default_factory=list)


class BehaviorValidationErrorResponse(BaseModel):
    """Response model for an edit refused because the result is invalid."""

    error: str = Field(...)
    errors: List[BehaviorFinding] = Field(...)
    warnings: List[BehaviorFinding] = Field(default_factory=list)


class ToolFileValidationErrorResponse(BehaviorValidationErrorResponse):
    """Response model for a tool file save refused because the result is invalid."""

    merged: bool = Field(
        False,
        description=(
            "Whether the request's text was merged with changes made to the file "
            "since `base_commit_sha` before it was validated. The findings are "
            "then about the merged text, not the request's text alone."
        ),
    )
    commit_sha: Optional[str] = Field(
        None,
        description=(
            "Branch HEAD holding the changes the text was merged with, when "
            "`merged` is true; null otherwise."
        ),
    )


class SkillUpdateRequest(BaseModel):
    """Request model for replacing files of one skill folder."""

    model_config = ConfigDict(extra="forbid")

    skill_md: Optional[str] = Field(
        default=None, description="New text of the skill's `skill.md`."
    )
    responses_yml: Optional[str] = Field(
        default=None,
        description=(
            "New text of the skill's `responses.yml`; the file is created if "
            "the skill has none."
        ),
    )

    @model_validator(mode="after")
    def _require_files_without_nulls(self) -> "SkillUpdateRequest":
        """Refuse `null` values and a request that sends no file."""
        if not self.model_fields_set:
            raise ValueError("Send at least one of: skill_md, responses_yml.")
        nulls = sorted(
            name for name in self.model_fields_set if getattr(self, name) is None
        )
        if nulls:
            raise ValueError(f"Fields must not be null: {', '.join(nulls)}.")
        return self


# Id of a new skill, which is also its folder name. Lowercase only, so two ids
# cannot name the same folder on a case-insensitive file system.
SKILL_ID_PATTERN = r"^[a-z0-9][a-z0-9_-]*$"


class SkillCreateRequest(BaseModel):
    """Request model for adding a skill folder."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(
        ...,
        pattern=SKILL_ID_PATTERN,
        description=(
            "Id of the new skill and name of its folder under `skills/`: "
            "lowercase letters, digits, `_` and `-`, starting with a letter "
            "or digit."
        ),
    )
    skill_md: str = Field(..., description="Text of the skill's `skill.md`.")
    responses_yml: Optional[str] = Field(
        default=None,
        description="Text of the skill's `responses.yml`; omit to create none.",
    )

    @model_validator(mode="after")
    def _reject_null_responses(self) -> "SkillCreateRequest":
        """Refuse an explicit `null` for `responses_yml`."""
        if "responses_yml" in self.model_fields_set and self.responses_yml is None:
            raise ValueError("Fields must not be null: responses_yml.")
        return self


LLM_CALL_SCHEMA_NAME_PATTERN = r"^[a-zA-Z0-9_-]{1,64}$"
# About 4 characters per token over the default model's 1M-token context, so only
# prompts the model could never accept are refused before the provider call.
LLM_CALL_PROMPT_MAX_CHARS = 4_000_000


class LLMCallRequest(BaseModel):
    """Request model for one LLM call through `POST /llm-call`."""

    model_config = ConfigDict(extra="forbid")

    prompt: str = Field(
        ...,
        max_length=LLM_CALL_PROMPT_MAX_CHARS,
        description="The prompt, sent as one user message.",
    )
    response_schema: Optional[Dict[str, Any]] = Field(
        default=None,
        description=(
            "A JSON schema the answer must follow, in the provider's strict mode. "
            "Omit it for a plain-text answer. A schema the provider rejects, for "
            "example one without `additionalProperties: false`, returns 200 with "
            "the INVALID_REQUEST error code, not 400."
        ),
    )
    schema_name: str = Field(
        default=DEFAULT_SCHEMA_NAME,
        pattern=LLM_CALL_SCHEMA_NAME_PATTERN,
        description="Name of the schema sent to the provider.",
    )

    @field_validator("prompt")
    @classmethod
    def _reject_blank_prompt(cls, prompt: str) -> str:
        """Refuse a prompt that is empty or only whitespace."""
        if not prompt.strip():
            raise ValueError("The prompt must not be blank.")
        return prompt


class SkillUpdateResponse(BaseModel):
    """Response model for a successful edit or creation of a skill's files."""

    branch: str = Field(..., description="Branch holding the edit.")
    base_branch: str = Field(..., description="Branch the request named.")
    commit_sha: str = Field(
        ..., description="HEAD of `branch` after the edit (unchanged if no commit)."
    )
    branch_created: bool = Field(
        ..., description="Whether a draft branch was created off `main`."
    )
    changed: bool = Field(
        ...,
        description=(
            "Whether the files differed from the branch and a commit was made."
        ),
    )
    skill: SkillInfo = Field(..., description="The skill after the edit.")
    warnings: List[BehaviorFinding] = Field(default_factory=list)


# A full or abbreviated commit SHA. Hex only, so it cannot be read as a git option.
COMMIT_SHA_PATTERN = r"^[0-9a-f]{7,64}$"


class ToolFileResponse(BaseModel):
    """A file holding tool code at the branch HEAD, and the tools it affects."""

    path: str = Field(..., description="File path, relative to the project root.")
    content: str = Field(..., description="Text of the file at `commit_sha`.")
    commit_sha: str = Field(
        ...,
        description=(
            "Branch HEAD the file was read at; send it back as `base_commit_sha` "
            "when saving."
        ),
    )
    tools: List[ToolInfo] = Field(
        ...,
        description=(
            "Tools a change of the file affects, as `GET /api/tools` lists them: "
            "those registered from the file (`path`) and those whose code is in "
            "it (`defined_in`)."
        ),
    )
    error: Optional[str] = Field(
        None,
        description="Why the file fails to load; null when it loads. `tools` is "
        "empty when set.",
    )


class ToolFileUpdateRequest(BaseModel):
    """Request model for replacing a tool file."""

    model_config = ConfigDict(extra="forbid")

    path: str = Field(
        ...,
        min_length=1,
        description=(
            "File to replace, as `defined_in` of a `GET /api/tools` entry or "
            "`path` of a tool file."
        ),
    )
    content: str = Field(..., min_length=1, description="New text of the file.")
    base_commit_sha: Optional[str] = Field(
        None,
        pattern=COMMIT_SHA_PATTERN,
        description=(
            "Commit the edit is based on (`commit_sha` of `GET /api/tool-files` "
            "or of the previous save). If the file changed since, the edit is "
            "merged with that change; it is refused with 409 when the two "
            "overlap or the commit is unknown. Omit it to skip the check and "
            "replace the file."
        ),
    )


class ToolFileUpdateResponse(BaseModel):
    """Response model for a successful save of a tool file."""

    branch: str = Field(..., description="Branch holding the edit.")
    base_branch: str = Field(..., description="Branch the request named.")
    commit_sha: str = Field(
        ..., description="HEAD of `branch` after the save (unchanged if no commit)."
    )
    branch_created: bool = Field(
        ..., description="Whether a draft branch was created off `main`."
    )
    changed: bool = Field(
        ...,
        description="Whether the file differed from the branch and a commit was made.",
    )
    merged: bool = Field(
        False,
        description=(
            "Whether the request's text was merged with changes made to the file "
            "since `base_commit_sha`. The saved text then differs from the "
            "request; replace the editor's text with `content`."
        ),
    )
    content: Optional[str] = Field(
        None,
        description=(
            "Text of the file at `commit_sha` when `merged` is true; null " "otherwise."
        ),
    )
    tools: List[ToolInfo] = Field(
        ...,
        description=(
            "Tools the file affects after the save: those registered from it "
            "(`path`) and those whose code is in it (`defined_in`)."
        ),
    )
    warnings: List[BehaviorFinding] = Field(default_factory=list)


class ToolFileCreateRequest(BaseModel):
    """Request model for adding a shared or skill tool file."""

    model_config = ConfigDict(extra="forbid")

    content: str = Field(
        ...,
        min_length=1,
        description=(
            "Text of the new file. It must define exactly one `@tool` function; "
            "the file is named after it: `tools/<function name>.py`, or "
            "`skills/<skill_id>/tools/<function name>.py` with `skill_id`."
        ),
    )
    skill_id: Optional[str] = Field(
        None,
        min_length=1,
        description=(
            "Skill to add the tool to, as the `id` of a `GET /api/skills` entry. "
            "Omit it to add a shared tool."
        ),
    )
    base_commit_sha: Optional[str] = Field(
        None,
        pattern=COMMIT_SHA_PATTERN,
        description=(
            "Commit the new file is based on, such as the branch HEAD from "
            "`GET /api/commits`. If the file's path changed since, the save is "
            "refused with 409. Omit it to skip the check."
        ),
    )


class ToolFileCreateResponse(ToolFileUpdateResponse):
    """Response model for a successful addition of a tool file."""

    path: str = Field(..., description="Path the file was added at.")


class ServerSentEventType(str, Enum):
    progress = "progress"
    error = "error"
    _EOF = "_EOF"


class ServerSentEvent(BaseModel):
    """Generic Server-Sent Event payload."""

    event: str = Field(..., description="SSE event name / type")
    data: Dict[str, Any] = Field(
        default_factory=dict,
        description="Arbitrary JSON-serializable payload",
    )

    @classmethod
    def build(cls, event: str, data: Any) -> "ServerSentEvent":
        """General-purpose constructor.

        Args:
            event: The event name (e.g. "progress", "error").
            data: Arbitrary key-value pairs to include in the payload.

        Returns:
            A ServerSentEvent instance with the specified event and data.
        """
        return cls(event=event, data=data)

    @classmethod
    def eof(cls) -> "ServerSentEvent":
        """Helper that returns the special end-of-stream marker."""
        return cls(event=ServerSentEventType._EOF.value, data={})

    def format(self) -> str:
        """Return the text representation used by SSE protocols."""
        return (
            f"event: {self.event}\n"
            f"data: {json.dumps(self.data, separators=(', ', ': '))}\n\n"
        )


class JobStatusEvent(ServerSentEvent):
    """Job status event with special handling for progress and error states."""

    @classmethod
    def from_status(
        cls,
        status: str,
        message: Optional[str] = None,
        payload: Optional[Dict[str, Any]] = None,
    ) -> "JobStatusEvent":
        """Factory for job-status events.

        Args:
            status: The job status (e.g. "training", "train_success").
            message: Optional error message for error events.
            payload: Optional additional payload data to include in the event.

        Returns:
            A JobStatusEvent instance with the appropriate event type and data.
        """
        event_type = (
            ServerSentEventType.error if message else ServerSentEventType.progress
        )

        event_payload: Dict[str, Any] = {"status": status}
        if message:
            event_payload["message"] = message
        if payload:
            event_payload.update(payload)

        return cls(event=event_type.value, data=event_payload)


class ValidationResult(BaseModel):
    """Result of validation operation."""

    is_valid: bool = Field(...)
    errors: Optional[List[str]] = Field(None)
    warnings: Optional[List[str]] = Field(None)


class TrainingResult(BaseModel):
    """Result of training operation."""

    success: bool = Field(...)
    model_path: Optional[str] = Field(None)
    error: Optional[str] = Field(None)


BotFiles = Dict[str, Optional[str]]


class JobStatus(str, Enum):
    received = "received"
    done = "done"
    error = "error"
    commit = "commit"

    heartbeat = "heartbeat"
    generating = "generating"
    generation_success = "generation_success"
    generation_error = "generation_error"

    training = "training"
    train_success = "train_success"
    train_success_message = "train_success_message"
    train_error = "train_error"

    validating = "validating"
    validation_success = "validation_success"
    validation_error = "validation_error"

    # Git-specific statuses
    cloning = "cloning"
    clone_success = "clone_success"
    clone_error = "clone_error"

    switching_branch = "switching_branch"
    branch_switch_success = "branch_switch_success"
    branch_switch_error = "branch_switch_error"

    rolling_back = "rolling_back"
    rollback_success = "rollback_success"
    rollback_message = "rollback_message"
    rollback_error = "rollback_error"

    copilot_analysis_start = "copilot_analysis_start"
    copilot_analyzing = "copilot_analyzing"
    copilot_analysis_success = "copilot_analysis_success"
    copilot_analysis_error = "copilot_analysis_error"

    copilot_template_prompt = "copilot_template_prompt"
    copilot_welcome_message = "copilot_welcome_message"


class JobCreateResponse(BaseModel):
    job_id: str = Field(...)
    status: JobStatus = JobStatus.received


class TrainingInput(BaseModel):
    """Input for training a model."""

    model_config = {"arbitrary_types_allowed": True}

    importer: TrainingDataImporter = Field(..., description="Training data importer")
    endpoints_file: Path = Field(..., description="Path to the endpoints file")
    config_file: Path = Field(..., description="Path to the config file")


class AgentStatus(str, Enum):
    """Status of the agent."""

    not_loaded = "not_loaded"
    ready = "ready"
    not_ready = "not_ready"
