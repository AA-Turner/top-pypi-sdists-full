"""How a family of resource URIs is materialized into a Session's sandbox."""

from abc import ABC, abstractmethod

from mistralai.vibe.harness.runtime.sandbox import (
    FileSource,
    SandboxWriteFilesResult,
    WorkflowSandboxLostError,
)
from mistralai.vibe.harness.runtime.sandbox_loss import sandbox_lost_message
from mistralai.vibe_agents.sdk.authoring.contracts import ToolCallbackContext, bound_sandbox_port
from mistralai.vibe_agents.sdk.resources.models import ResourceError, ResourceMaterializeResult
from mistralai.vibe_agents.sdk.sandbox.file_materialization import MaterializationSandbox, SandboxFileMaterializer

RETRY_LATER = "Call materialize_resource again in a little while."


class ResourceHandler(ABC):
    """Decides what ``materialize_resource`` does for the URIs it ``match``es.

    Each kind of resource has one handler, and a URI matches at most one. A handler keeps no
    per-Session state: each call gets the Session and its sandbox from ``ctx``, so a call works the
    same in any activity attempt, on any worker.

    Internal for now: the SDK registers its own handlers, and authors cannot add one yet.
    """

    name: str = "resource"

    @property
    @abstractmethod
    def resource(self) -> str:
        """What the handler copies, as the tool's text names it for the model."""

    @property
    @abstractmethod
    def example_uri(self) -> str:
        """The URI form of what it copies, as the tool's text shows it to the model."""

    @property
    @abstractmethod
    def item(self) -> str:
        """What one copy holds, as the handler's errors name it for the model, such as ``file``."""

    usage_hint: str = ""
    """What the model does with a copy of this kind, which the tool's text adds when the handler serves it."""

    @abstractmethod
    def match(self, uri: str) -> bool:
        """Whether ``uri`` links a resource of this kind, a malformed link of its own forms included."""

    @abstractmethod
    async def materialize_resource(self, uri: str, ctx: ToolCallbackContext) -> ResourceMaterializeResult:
        """Copy ``uri`` into ``ctx.sandbox`` and say where it is; raise ``ResourceError`` to tell the model why not."""

    @abstractmethod
    def register_file_resolver(self) -> None:
        """Let every sandbox driver in this worker resolve this kind's copies; registering again does nothing."""

    def _sandbox(self, ctx: ToolCallbackContext) -> MaterializationSandbox:
        """The sandbox ``ctx`` copies into; raise ``ResourceError`` when the Session has none."""

        try:
            return bound_sandbox_port(ctx.sandbox)
        except RuntimeError:
            raise ResourceError(f"This session has no sandbox to copy the {self.item} into.") from None

    async def _copy(
        self, sandbox: MaterializationSandbox, source: FileSource, *, root: str, cache_key: str
    ) -> SandboxWriteFilesResult:
        """Copy ``source`` under ``root`` at ``cache_key``, or reuse the copy already there, and return where it is.

        A lost sandbox raises ``WorkflowSandboxLostError``, and a copy that did not complete ``ResourceError``.
        """

        resolve_root = getattr(sandbox, "resolve_files_root", None)
        actual_root = resolve_root(root) if callable(resolve_root) else None
        materializer = SandboxFileMaterializer(
            sandbox, roots={root: actual_root} if isinstance(actual_root, str) else None
        )
        outcome = await materializer.materialize(source, root=root, cache_key=cache_key)
        if outcome.status == "sandbox_lost":
            # Not a ResourceError: a loss leaves the tool as a loss, so the activity fails for a Session that
            # replaces its sandbox, which then marks it lost and reaches the replacement on the next call. For
            # a subagent, which borrows its sandbox, the capability adapter reports the shared borrowed-loss text.
            raise WorkflowSandboxLostError(
                sandbox_lost_message(
                    replaces_on_loss=True,
                    replacement_instruction=(
                        f"Call materialize_resource again: it copies the {self.item} into the new sandbox."
                    ),
                )
            )
        if outcome.result is None:
            raise ResourceError(f"The {self.item} could not be copied into the sandbox. {RETRY_LATER}")
        return outcome.result


__all__ = ["RETRY_LATER", "ResourceHandler"]
