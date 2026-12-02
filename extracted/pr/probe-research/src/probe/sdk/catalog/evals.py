"""`probe.eval(name, version, ...)`: register an eval version (a harness + a prompt + a dataset, scored one way;
run-config-inputs D3) and record that the run uses it, role `eval`.

    ev = probe.eval("math500", "3", harness={"repo": REPO, "commit": SHA, "path": "math/run.py"},
                    prompt=PROMPT, dataset="dataset:math500@2", scorer="exact match")
    probe.log({"accuracy": 0.71}, dimensions=ev.get_metric_dimensions())   # the score names its eval

Idempotent per name@version (`POST /v1/evals`). A version IS its harness, prompt and dataset: registering the same
version with another one is refused (409; the warning names the field), so bump the version instead. NEVER RAISES
INTO A JOB.
"""

from __future__ import annotations

import hashlib
import time
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Mapping

from .environments import _get_active_run
from .refs import ref_of
from .vocab import Role

if TYPE_CHECKING:  # pragma: no cover
    from ..client.client import Client
    from ..run.run import Run

#: The ref prefix, and the metric dimension that names which eval a score is for.
EVAL_PREFIX = "eval"
_HARNESS_PARTS = ("repo", "commit", "path", "dirty")


@dataclass
class EvalRef:
    """What `probe.eval(...)` registered. ``ref`` is ``eval:<name>@<version>``, or None when it could not be
    registered (the warning said why)."""

    name: str
    version: str
    ref: str | None = None
    id: str | None = None
    is_created: bool | None = None

    def __str__(self) -> str:
        return self.ref or ""

    def get_metric_dimensions(self) -> dict[str, str]:
        """The metric dimensions that attribute a score to this eval version on its page, needed when a run
        uses more than one eval: `probe.log({...}, dimensions=ev.get_metric_dimensions())`."""
        return {EVAL_PREFIX: f"{EVAL_PREFIX}:{self.name}@{self.version}"}

    @classmethod
    def from_row(cls, row: Mapping[str, Any], *, name: str, version: str) -> "EvalRef":
        found = cls(name=str(row.get("name") or name), version=str(row.get("version") or version))
        found.ref = row.get("ref") or None
        found.id = str(row["id"]) if row.get("id") else None
        found.is_created = row.get("created")
        return found


def get_prompt_sha256(prompt: str | bytes) -> str:
    """The sha256 the server stores for a prompt (UTF-8 bytes of a str); the prompt itself is never sent."""
    data = prompt.encode("utf-8") if isinstance(prompt, str) else bytes(prompt)
    return hashlib.sha256(data).hexdigest()


def _build_harness(harness: Mapping[str, Any] | None) -> dict[str, Any] | None:
    if not harness:
        return None
    from .refs import CatalogRefused

    unknown = set(harness) - set(_HARNESS_PARTS)
    if unknown:
        raise CatalogRefused(f"a harness is {', '.join(_HARNESS_PARTS)}, not {', '.join(sorted(unknown))}")
    found = {part: harness[part] for part in _HARNESS_PARTS if harness.get(part) is not None}
    return found or None


def build_eval_body(
    name: str,
    version: str,
    *,
    harness: Mapping[str, Any] | None = None,
    prompt: str | bytes | None = None,
    prompt_sha256: str | None = None,
    dataset: Any = None,
    scorer: str | None = None,
    title: str | None = None,
    description: str | None = None,
    tags: list[str] | None = None,
    readme: str | None = None,
    homepage: str | None = None,
    license: str | None = None,  # noqa: A002 - the field's name
) -> dict:
    """The `POST /v1/evals` body (the server checks the name, version, commit, hash and dataset ref)."""
    from .refs import CatalogRefused

    if not isinstance(name, str) or not name.strip():
        raise CatalogRefused("an eval needs a name (`owner/name` or `name`)")
    if version is None or not str(version).strip():
        raise CatalogRefused("an eval needs a version: its identity is the harness, prompt and dataset of one version")
    if prompt is not None and prompt_sha256 is not None and get_prompt_sha256(prompt) != prompt_sha256.lower():
        raise CatalogRefused("prompt and prompt_sha256 disagree: pass one")
    fields = {
        "name": name.strip(),
        "version": str(version).strip(),
        "harness": _build_harness(harness),
        "prompt_sha256": get_prompt_sha256(prompt) if prompt is not None else prompt_sha256,
        "dataset": ref_of(dataset) if dataset is not None else None,
        "scorer": scorer,
        "title": title,
        "description": description,
        "tags": list(tags) if tags else None,
        "readme": readme,
        "homepage": homepage,
        "license": license,
    }
    if dataset is not None and not fields["dataset"]:
        raise CatalogRefused("the dataset has no ref (a dataset or source that was never registered?)")
    return {k: v for k, v in fields.items() if v is not None}


def eval(  # noqa: A001 - `probe.eval`, the verb this module is named for
    name: str,
    version: str,
    *,
    harness: Mapping[str, Any] | None = None,
    prompt: str | bytes | None = None,
    prompt_sha256: str | None = None,
    dataset: Any = None,
    scorer: str | None = None,
    title: str | None = None,
    description: str | None = None,
    tags: list[str] | None = None,
    readme: str | None = None,
    homepage: str | None = None,
    license: str | None = None,  # noqa: A002 - the field's name
    run: "Run | None" = None,
    client: "Client | None" = None,
) -> EvalRef:
    """Register an eval version (idempotent per name@version) and, with a run (the given one, else the active
    one), record that the run uses it (role ``eval``). ``harness`` is `{repo, commit, path, dirty}`; ``prompt`` is
    hashed here and never sent (or pass ``prompt_sha256``); ``dataset`` a `dataset:`/`source:` ref or what
    `log_dataset`/`probe.source` returned. Never raises: a failure warns once and returns an `EvalRef` with
    ``ref`` None."""
    from .catalog import REQUEST_SECONDS, _client_for, use
    from .server import _warn_failure

    unsent = EvalRef(name=str(name).strip() if isinstance(name, str) else "", version=str(version or "").strip())
    try:
        body = build_eval_body(
            name, version, harness=harness, prompt=prompt, prompt_sha256=prompt_sha256, dataset=dataset,
            scorer=scorer, title=title, description=description, tags=tags, readme=readme, homepage=homepage,
            license=license,
        )
        bound = run if run is not None else _get_active_run()
        owner = _client_for(client if client is not None else getattr(bound, "_client", None))
        if owner is None:
            return unsent
        from ..delivery.transport.deadlines import deadline_scope

        with deadline_scope(time.monotonic() + REQUEST_SECONDS):
            row = owner.create_eval(body)
        found = EvalRef.from_row(row or {}, name=body["name"], version=body["version"])
        if found.ref and bound is not None and not getattr(bound, "disabled", False):
            use(bound, found.ref, role=Role.EVAL.value, what="use_eval")
        return found
    except Exception as exc:  # noqa: BLE001 - never into the job
        _warn_failure(exc, f"probe.eval({name!r})")
        return unsent
