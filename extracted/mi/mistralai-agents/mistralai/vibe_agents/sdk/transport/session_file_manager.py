"""Coordinate staged Session uploads and sandbox copies before message admission."""

import asyncio
import posixpath
import time
from collections.abc import AsyncGenerator, AsyncIterator, Callable, Sequence
from contextlib import aclosing, asynccontextmanager
from dataclasses import replace
from pathlib import Path
from urllib.parse import quote, unquote
from uuid import uuid4

from pydantic import BaseModel, JsonValue, ValidationError

from mistralai.vibe.harness.app_server.session import (
    SessionMessageRejectedError,
    SessionTerminatedError,
)
from mistralai.vibe.harness.app_server.session.file_metadata import (
    MAX_UPLOAD_BYTES,
    TextContentValidator,
    UploadRefusedError,
    accepted_upload_mime_type,
    guess_mime_type,
    is_text_mime_type,
    upload_source_name,
)
from mistralai.vibe.harness.app_server.session.file_sources import iter_file_source, sanitize_filename
from mistralai.vibe.harness.app_server.session.models.content import ResourceLinkContentBlock
from mistralai.vibe.harness.app_server.session.resource_links import (
    message_resource_link_blocks,
    require_link_matches,
)
from mistralai.vibe.harness.core import protocol as core_protocol
from mistralai.vibe.harness.runtime.sandbox import (
    FileSource,
    ResolvedFile,
    ResolvedFiles,
    SandboxResource,
    SandboxWriteFilesRequest,
    previous_sandbox_files_folder,
    previous_sandbox_files_path,
    register_file_resolver,
)
from mistralai.vibe_agents.sdk.sandbox.file_names import sandbox_file_name

from .session_files import (
    DEFAULT_SESSION_FILE_POLICY,
    InMemorySessionFileCatalog,
    JsonFileSessionFileCatalog,
    LocalSessionFileStore,
    SessionFileCatalog,
    SessionFilePolicy,
    SessionFileRecord,
    SessionFileStore,
)

SESSION_INPUTS_ROOT = "/session-inputs"
"""The logical sandbox root of uploaded Session Files; each driver declares where it lives."""

SESSION_FILE_RESOLVER = "agents-sdk-session-files"
_STORES: dict[str, SessionFileStore] = {}


class _SessionFileRefs(BaseModel):
    """The ``refs`` of a Session file source: which open store holds the file, and its sandbox path."""

    store: str
    file_id: str
    path: str


async def _resolve_session_file(refs: JsonValue) -> ResolvedFiles:
    if not isinstance(refs, dict):
        raise ValueError("Session file references must be an object")
    try:
        parsed = _SessionFileRefs.model_validate(refs)
    except ValidationError as error:
        raise ValueError("Session file references are incomplete") from error
    store = _STORES.get(parsed.store)
    if store is None:
        raise RuntimeError("The Session file store is not open in this process")
    content = await store.read(parsed.file_id)
    # Read-only, as a deployed agent's upload copy: the agent writes its results elsewhere, and an
    # edit would be lost anyway when a later message linking the file copies it again.
    return ResolvedFiles(files=(ResolvedFile(path=parsed.path, content=content, read_only=True),))


register_file_resolver(SESSION_FILE_RESOLVER, _resolve_session_file)


def _accepted_type(mime_type: str) -> str:
    """The normalized type a deployed agent's upload accepts; raise ``UploadRefusedError`` otherwise."""
    accepted = accepted_upload_mime_type(mime_type)
    if accepted is None:
        raise UploadRefusedError(
            f"Session uploads do not take files of type {mime_type!r}; pass another media_type= or convert the file"
        )
    return accepted


def session_file_uri(inputs_root: str, file_id: str, name: str) -> str:
    """The link of a new upload: the path of its sandbox copy, named as a deployed agent's upload copy."""
    return _file_uri(posixpath.join(inputs_root, file_id, sandbox_file_name(name)))


def _file_uri(path: str) -> str:
    return "file://" + quote(path)


# TODO(previous-files-root): remove with the previous files root. A saved local Session has no lifetime
# limit, so the release that removes it says that one saved before the move then reopens without its uploads.
def _previous_inputs_root(inputs_root: str) -> str | None:
    """The folder ``inputs_root`` was before the files root moved, or None if the move left it in place."""

    previous = previous_sandbox_files_path(inputs_root)
    if previous == inputs_root or previous_sandbox_files_folder(previous) != previous:
        return None
    return previous


class LocalSessionFileManager:
    """Coordinate one root Session's file store, metadata catalog and sandbox copies.

    Uploads follow the rules of a deployed agent's uploads: an accepted type, 1 byte to
    ``MAX_UPLOAD_BYTES``, and UTF-8 text for a text type. They snapshot bytes in the store
    and register metadata in the catalog, returning links without creating sandbox files.
    Before message admission, referenced links are looked up in the catalog and their stored
    bytes are copied read-only into the sandbox, at the path of the link. Accepted messages
    retain the snapshots for reuse.

    The manager limits the number of uploads and removes expired staged snapshots.
    Children share the root's file state and sandbox. Files survive client detach
    and idle unload; Session disposal closes the store, which removes its snapshots
    unless the store is saved for a later process (see ``for_saved_sandbox``).
    """

    def __init__(
        self,
        sandbox: SandboxResource,
        inputs_root: str,
        *,
        policy: SessionFilePolicy = DEFAULT_SESSION_FILE_POLICY,
        store: SessionFileStore | None = None,
        catalog: SessionFileCatalog | None = None,
        clock: Callable[[], float] | None = None,
    ) -> None:
        self._inputs_root = inputs_root
        # Each folder whose links this manager serves, and the namespace the driver writes it at.
        self._roots = {inputs_root: SESSION_INPUTS_ROOT}
        self._policy = policy
        self._store = store if store is not None else LocalSessionFileStore()
        self._catalog = catalog if catalog is not None else InMemorySessionFileCatalog()
        self._clock = clock or (lambda: time.monotonic())
        self._sandbox = sandbox
        self._lock = asyncio.Lock()
        self._uploads: set[asyncio.Task[ResourceLinkContentBlock]] = set()
        self._reserved_files = 0
        self._prepared: dict[str, int] = {}
        self._closed = False
        _STORES[self._store.reference] = self._store

    @classmethod
    def for_sandbox(
        cls, sandbox: SandboxResource, policy: SessionFilePolicy = DEFAULT_SESSION_FILE_POLICY
    ) -> "LocalSessionFileManager | None":
        """Use disk staging when the driver declares a writable destination."""
        inputs_root = sandbox.resolve_files_root(SESSION_INPUTS_ROOT)
        if inputs_root is None:
            return None
        return cls(sandbox, inputs_root, policy=policy)

    @classmethod
    async def for_saved_sandbox(
        cls,
        sandbox: SandboxResource,
        directory: Path,
        policy: SessionFilePolicy = DEFAULT_SESSION_FILE_POLICY,
    ) -> "LocalSessionFileManager | None":
        """Keep the files that messages linked in ``directory``, so a later process can reopen them.

        A reopened Session runs in a new sandbox while its history still links the earlier
        paths, so each saved file is copied into ``sandbox`` again.
        """
        inputs_root = sandbox.resolve_files_root(SESSION_INPUTS_ROOT)
        if inputs_root is None:
            return None
        catalog = JsonFileSessionFileCatalog(directory / "catalog.json")
        store = LocalSessionFileStore(directory / "bytes")
        manager = cls(sandbox, inputs_root, policy=policy, store=store, catalog=catalog)
        # A link saved before the files root moved names the folder the inputs had then. The driver
        # writes a folder of the previous root as it is named, so the copy goes where the link points.
        # TODO(previous-files-root): remove with `_previous_inputs_root`.
        previous = _previous_inputs_root(inputs_root)
        if previous is not None:
            manager._roots[previous] = previous
        try:
            records = catalog.records()
            await store.retain({record.file_id for record in records})
            for record in records:
                # A sandbox that declares another root cannot serve the paths in the history.
                if manager._is_managed(record.uri):
                    await manager._materialize(record)
        except BaseException:
            await manager.close()
            raise
        return manager

    @property
    def inputs_root(self) -> str:
        return self._inputs_root

    async def upload(
        self,
        source: str | Path | bytes | AsyncIterator[bytes],
        *,
        name: str | None,
        media_type: str | None,
        validate_session: Callable[[], None],
    ) -> ResourceLinkContentBlock:
        filename = sanitize_filename(upload_source_name(source, name))
        # Refuse a type known before the read so one-shot streams stay unconsumed.
        declared_type = None
        known_type = media_type or guess_mime_type(filename)
        if known_type is not None:
            declared_type = _accepted_type(known_type)
        self._ensure_open()
        # The upload runs in a task this object owns, so close() cancels it and never the caller.
        task = asyncio.create_task(self._upload(source, filename, declared_type, validate_session))
        self._uploads.add(task)
        task.add_done_callback(self._uploads.discard)
        try:
            return await asyncio.shield(task)
        except asyncio.CancelledError:
            current = asyncio.current_task()
            if current is not None and current.cancelling():
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)
                raise
            raise SessionTerminatedError("The Session files were closed during the upload") from None

    async def _upload(
        self,
        source: str | Path | bytes | AsyncIterator[bytes],
        filename: str,
        declared_type: str | None,
        validate_session: Callable[[], None],
    ) -> ResourceLinkContentBlock:
        validate_session()
        async with self._lock:
            self._ensure_open()
            await self._expire_staged()
            records = self._catalog.records()
            if len(records) + self._reserved_files >= self._policy.max_files:
                raise UploadRefusedError(
                    f"A local session holds at most {self._policy.max_files} uploaded files, "
                    "counting those no message sent yet"
                )
            self._reserved_files += 1
        file_id = f"sf_{uuid4().hex}"
        uri = session_file_uri(self._inputs_root, file_id, filename)
        try:
            # A file of no known type must be UTF-8 text, so it is stored as text/plain.
            validator = None
            if declared_type is None or is_text_mime_type(declared_type):
                validator = TextContentValidator()
            async with asyncio.timeout(self._policy.read_timeout_seconds):
                async with aclosing(iter_file_source(source, MAX_UPLOAD_BYTES, allow_empty=False)) as chunks:

                    async def validated_chunks() -> AsyncGenerator[bytes, None]:
                        async for chunk in chunks:
                            if validator is not None:
                                validator.feed(chunk)
                            yield chunk
                        if validator is not None:
                            validator.feed(b"", final=True)

                    async with aclosing(validated_chunks()) as validated:
                        stored = await self._store.write(file_id, validated)
            mime = declared_type or "text/plain"
            record = SessionFileRecord(
                file_id=file_id,
                uri=uri,
                name=filename,
                media_type=mime,
                size=stored.size,
                sha256=stored.sha256,
                state="staged",
                expires_at=self._clock() + self._policy.staged_ttl_seconds,
            )
            validate_session()
            async with self._lock:
                self._ensure_open()
                self._catalog.add(record)
        except BaseException:
            await self._store.delete(file_id)
            raise
        finally:
            async with self._lock:
                self._reserved_files -= 1
        return ResourceLinkContentBlock(uri=uri, name=filename, media_type=mime, size=stored.size)

    @asynccontextmanager
    async def prepare(self, content: Sequence[core_protocol.ContentBlock]) -> AsyncIterator[Callable[[], None]]:
        """Restore managed files without promoting them; protect pending admission from expiry.

        Each link's supplied name, size and MIME type must match its stored file, as a deployed
        agent requires of an upload link.
        """
        links = [link for link in message_resource_link_blocks(content) if self._is_managed(link.uri)]
        managed = tuple(dict.fromkeys(link.uri for link in links))
        if not managed:
            yield lambda: None
            return
        records: dict[str, SessionFileRecord] = {}
        async with self._lock:
            self._ensure_open()
            await self._expire_staged()
            for uri in managed:
                record = self._catalog.get(uri)
                if record is None:
                    raise SessionMessageRejectedError(
                        f"Unknown or expired Session file: {uri}", code="session_file_not_found"
                    )
                records[uri] = record
            for link in links:
                record = records[link.uri]
                require_link_matches(link, name=record.name, size=record.size, media_type=record.media_type)
            for uri in managed:
                self._prepared[uri] = self._prepared.get(uri, 0) + 1
        try:
            # TODO: Remove newly projected staged files on materialization failure or
            # definitive rejected/busy admission, preserving accepted files and concurrent
            # preparations. Distinguish rejection from errors after acceptance.
            for record in records.values():
                await self._materialize(record)

            def promote() -> None:
                # No await separates accepted admission from reference retention.
                for record in records.values():
                    self._catalog.replace(replace(record, state="referenced", expires_at=None))

            yield promote
        finally:
            async with self._lock:
                for uri in managed:
                    self._prepared[uri] -= 1
                    if self._prepared[uri] == 0:
                        del self._prepared[uri]

    async def close(self) -> None:
        self._closed = True
        for task in tuple(self._uploads):
            task.cancel()
        await asyncio.gather(*self._uploads, return_exceptions=True)
        async with self._lock:
            try:
                await self._store.close()
            finally:
                _STORES.pop(self._store.reference, None)

    def _is_managed(self, uri: str) -> bool:
        return self._root_of(uri) is not None

    def _root_of(self, uri: str) -> str | None:
        return next((root for root in self._roots if uri.startswith(_file_uri(root) + "/")), None)

    async def _materialize(self, record: SessionFileRecord) -> None:
        root = self._root_of(record.uri)
        if root is None:
            raise ValueError(f"Not a Session file of this sandbox: {record.uri}")
        # The copy goes where the stored link points, so a link saved under an earlier naming rule
        # still finds its file.
        path = unquote(record.uri.removeprefix(_file_uri(root) + "/"))
        source = FileSource(
            resolver=SESSION_FILE_RESOLVER,
            refs=_SessionFileRefs(store=self._store.reference, file_id=record.file_id, path=path).model_dump(),
        )
        written = await self._sandbox.write_files(SandboxWriteFilesRequest(root=self._roots[root], source=source))
        if written.root != root:
            raise RuntimeError("The Session file could not be projected into the sandbox")

    async def _expire_staged(self) -> None:
        now = self._clock()
        for record in self._catalog.records():
            if (
                record.uri not in self._prepared
                and record.state == "staged"
                and record.expires_at is not None
                and record.expires_at <= now
            ):
                self._catalog.remove(record.uri)
                await self._store.delete(record.file_id)

    def _ensure_open(self) -> None:
        if self._closed:
            raise SessionTerminatedError("The Session files are closed")


__all__ = [
    "SESSION_FILE_RESOLVER",
    "SESSION_INPUTS_ROOT",
    "LocalSessionFileManager",
    "session_file_uri",
]
