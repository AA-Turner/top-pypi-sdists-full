"""SamplePartIn: one producer's delivery about one attempt, and the field-ownership table reads merge parts by."""

from __future__ import annotations

from collections.abc import Collection, Mapping
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field, PrivateAttr, model_validator

from ...compat import StrEnum
from .live.attempt import AttemptEnd, AttemptKind, AttemptOutcome, AttemptProgress, AttemptStart
from .outcome import SampleSplit
from .result import SampleErrorReason
from .samples import MAX_KEY_CHARS, MAX_TRIAL_FILES, MAX_TRIAL_PATH_CHARS, Sample
from .task import MAX_TASK_KEY_CHARS, Scenario


class PartRole(StrEnum):
    """What a part speaks for. One process may send several roles for one attempt, one part each."""

    GENERATOR = "generator"  # the rollout producer (or Harbor when it runs alone): content
    TRAINER = "trainer"  # consumption and the trainer-side per-token arrays
    SCORER = "scorer"  # a grade added later (a Harbor regrade, a judge)
    HARBOR = "harbor"  # the Harbor trial: environment, trace, sandbox
    ATTEMPT = "attempt"  # a live attempt's start, progress or end (`attempt_kind`), keyed by its attempt; never final
    #: Turns read again later from what Probe already stores (a repair, or a newer reader): the turn fields, and as the
    #: last owner the content (a row saved without saying its input from its output) and the task and episode label
    #: (harbor-turns-durable D14: a sample whose generator part was lost still shows). The newest delivery wins, and
    #: only where the generator and Harbor hold no conversation. Never final.
    REREAD = "reread"


class PartSelection(StrEnum):
    """Which delivery of a role a read takes, as a whole row (never field by field)."""

    FIRST = "first"  # argMin(row, ingest_seq): the first delivery; later different ones are conflicts
    LATEST = "latest"  # the newest delivery (heartbeats)
    LATEST_PER_SCORER = "latest_per_scorer"  # the newest per scorer name (a regrade replaces a grade)


ROLE_SELECTION = {
    PartRole.GENERATOR: PartSelection.FIRST,
    PartRole.TRAINER: PartSelection.FIRST,
    PartRole.HARBOR: PartSelection.FIRST,
    PartRole.ATTEMPT: PartSelection.LATEST,
    PartRole.REREAD: PartSelection.LATEST,
    PartRole.SCORER: PartSelection.LATEST_PER_SCORER,
}
#: The live read's pick per attempt kind, each as a whole row (fixing one newest row for every kind, which lost a
#: start's facts to the next sparse beat). The merged sample still reads its attempt fields from the newest part.
ATTEMPT_KIND_SELECTION = {
    AttemptKind.START: PartSelection.FIRST,
    AttemptKind.PROGRESS: PartSelection.LATEST,
    AttemptKind.END: PartSelection.FIRST,
}
#: An attempt part with no kind (an SDK from before rl-next W31) reads as progress: the newest row, as before.
LEGACY_ATTEMPT_KIND = AttemptKind.PROGRESS
#: The block each kind carries; a part may send only its own kind's.
ATTEMPT_KIND_FIELDS = {AttemptKind.START: "start", AttemptKind.PROGRESS: "progress", AttemptKind.END: "end"}

_GENERATOR, _TRAINER, _SCORER, _HARBOR, _ATTEMPT, _REREAD = (PartRole.GENERATOR, PartRole.TRAINER, PartRole.SCORER,
                                                             PartRole.HARBOR, PartRole.ATTEMPT, PartRole.REREAD)
_TASK = ("task_key", "scenario")
_CONTENT = ("group_key", "segment", "segment_count", "scheduled_step", "generated_by", "content", "response",
            "response_blob", "finish_reason", "prompt_tokens", "response_tokens", "timing", "engine_stats", "sampling",
            "tokens", "events", "evidence_ref")
#: The turns: the generator's, else a Harbor trial's read from its folder after Harbor's secret scrub (T27), else a
#: later reread's. `turns`, `turns_blob` and `turns_source` merge as one conversation (`CONVERSATION_FIELDS`).
_TURNS = ("turns", "turns_blob", "turns_source", "turn_count", "tool_call_count", "tools")
_CONSUMPTION = ("consumed_step", "consumed_until_step", "consumed_version", "trainer_rank", "is_misaligned",
                "occurrence", "trainer_tokens")

#: Which roles may send each field, in the order a read prefers them: the first selected part (by role,
#: `ROLE_SELECTION`) that holds a value wins. A part sending a field its role does not own has it stripped (D20).
FIELD_OWNERS: dict[str, tuple[PartRole, ...]] = {
    #: A reread names the task last (D14), so it never overrides a producer's; a server before it refuses one that
    #: does, so the SDK sends it only to a server declaring `samples_reread_task`.
    **dict.fromkeys(_TASK, (_GENERATOR, _HARBOR, _ATTEMPT, _REREAD)),
    **dict.fromkeys(_CONTENT, (_GENERATOR,)),
    #: A reread says it last, for a sample whose generator named no input or output (`REREAD_LABEL_FIELDS`). A server
    #: before it strips it, so the SDK sends it only to a server declaring `samples_reread_content`.
    "content": (_GENERATOR, _REREAD),
    **dict.fromkeys(_TURNS, (_GENERATOR, _HARBOR, _REREAD)),
    **dict.fromkeys(_CONSUMPTION, (_TRAINER,)),
    #: `failure_reason` is read from the part whose reward is shown (`store/failure_reason/`), not field by field; the
    #: verdict `passed` from the part holding the grade (`store/result/`).
    **dict.fromkeys(("reward", "normalized_reward", "scored_by", "reward_parts", "failure_reason", "passed"),
                    (_SCORER, _GENERATOR)),
    **dict.fromkeys(("error_reason", "error_message", "log_tail", "log"), (_GENERATOR, _HARBOR, _ATTEMPT)),
    "drop_reason": (_TRAINER, _GENERATOR),
    "supersedes_key": (_GENERATOR, _HARBOR),
    "token_stats": (_TRAINER, _GENERATOR),
    **dict.fromkeys(("host", "worker", "engine"), (_GENERATOR, _ATTEMPT, _HARBOR)),
    **dict.fromkeys(("sandbox_id", "environment_type"), (_HARBOR, _GENERATOR, _ATTEMPT)),
    **dict.fromkeys(("environment", "timeline_event_id"), (_HARBOR, _GENERATOR)),
    **dict.fromkeys(("heartbeat_at", "last_command_at", "attempt_kind", *ATTEMPT_KIND_FIELDS.values()), (_ATTEMPT,)),
    "attempt_key": (_GENERATOR, _ATTEMPT),
    #: A live attempt names its split in its start part, so an eval try reads eval before its sample lands
    #: (`GENERATOR_DECIDES`).
    "split": (_GENERATOR, _ATTEMPT),
    #: The episode labels a live attempt can name before its sample lands; the rest are the generator's (D7). A Harbor
    #: trial names its dataset as the environment, also where a trainer's generator part holds the content. A reread
    #: names the episode last (D14), like the task.
    "episode_key": (_GENERATOR, _ATTEMPT, _REREAD),
    "agent": (_GENERATOR, _ATTEMPT),
    **dict.fromkeys(("environment_name", "environment_version"), (_GENERATOR, _HARBOR, _ATTEMPT)),
    **dict.fromkeys(("is_trained", "branch_started_by", "parent_branch", "parent_turn"), (_GENERATOR,)),
    "duration_s": (_GENERATOR,),
    #: The generator drew the task; the trainer says when it cannot; a reread labels it last (a backfill of a run
    #: whose trainer part is in: a second one is never read), never over a producer's. A server before them drops
    #: both, so the SDK sends them only to a server declaring `samples_data_epoch`.
    "data_epoch": (_GENERATOR, _TRAINER, _REREAD),
    "timestamp": (_GENERATOR, _TRAINER),
    #: The trainer's name for the set wins over the Harbor trial's (a person typed it for this run). A server that does
    #: not store it drops it, so the SDK sends it only to one declaring `samples_dataset_name`, and with it
    #: `sampling.max_context_tokens`.
    #: A reread labels it last, as it does the epoch: a finished run's trainer part is in, and a second is never read.
    #: Only a backfill sends one, never the SDK: a server from before this takes the name off and stores an empty reread.
    "dataset_name": (_GENERATOR, _TRAINER, _HARBOR, _ATTEMPT, _REREAD),
    **dict.fromkeys(("metrics", "extras"), (_GENERATOR, _TRAINER, _SCORER, _HARBOR, _ATTEMPT)),
}
#: The conversation: a read takes all three from the first owner whose part holds `turns` or `turns_blob`, never
#: one field from one part and another from the next (a generator's blob beside a Harbor list, with the wrong source).
CONVERSATION_FIELDS = ("turns", "turns_blob", "turns_source")
#: Fields a read unions over every selected part instead of picking one: by key (by `name` for scored_by),
#: the owner order above breaking a tie.
UNION_FIELDS = frozenset({"scored_by", "reward_parts", "metrics", "extras"})
#: Fields a read takes from the generator alone once its part is in, even naming none (an SDK leaves `train` out of
#: `split`): an attempt's holds only until then.
GENERATOR_DECIDES = frozenset({"split"})


def get_present_owners(name: str, roles: Collection[PartRole]) -> tuple[PartRole, ...]:
    """`name`'s owners among `roles`, in read order; the generator alone for `GENERATOR_DECIDES` once it is among
    them. A stored (SQL) merge passes every role: its facts keep no attempt `split`, so it reads the generator's."""
    if name in GENERATOR_DECIDES and PartRole.GENERATOR in roles:
        return (PartRole.GENERATOR,)
    return tuple(role for role in FIELD_OWNERS[name] if role in roles)
#: What an old sample is labelled with later: a backfill's epoch or dataset, or which content the model read and made
#: (`content`, for a row saved without it). A reread holding one of them and no turns, task or episode
#: (`is_label_reread`) is its own kind, which every read skips but that label's.
REREAD_LABEL_FIELDS = ("data_epoch", "dataset_name", "content")
#: What a reread may hold besides its labels.
REREAD_CONTENT_FIELDS = tuple(name for name, owners in FIELD_OWNERS.items() if _REREAD in owners and name not in REREAD_LABEL_FIELDS)


def holds_reread_content(fields: Mapping[str, Any]) -> bool:
    """Whether ``fields`` hold any of `REREAD_CONTENT_FIELDS` (an empty list or dict is no value, as
    `find_foreign_fields` reads)."""
    return any(fields.get(name) not in (None, [], {}) for name in REREAD_CONTENT_FIELDS)


def list_reread_labels(fields: Mapping[str, Any]) -> list[str]:
    """The `REREAD_LABEL_FIELDS` that ``fields`` hold a value for."""
    return [name for name in REREAD_LABEL_FIELDS if fields.get(name) is not None]


def is_label_reread(role: str, fields: Mapping[str, Any]) -> bool:
    """Whether a part of ``role`` sending ``fields`` is a reread holding a label and no content. It holds one label
    (`SamplePartIn` refuses two), so the newest part of each label's kind never hides the other label or a content."""
    return role == PartRole.REREAD and bool(list_reread_labels(fields)) and not holds_reread_content(fields)


def is_empty_reread(role: str, fields: Mapping[str, Any]) -> bool:
    """Whether a part of ``role`` sending ``fields`` is a reread holding no label and no content (a blank name, a null
    epoch, a field its receiver took off). Stored, it would be the newest reread and hide an earlier one's turns and
    task, so the SDK sends none and the server stores none."""
    return role == PartRole.REREAD and not list_reread_labels(fields) and not holds_reread_content(fields)


#: What a part carries besides its role: the producer-writable fields of `Sample`.
PART_FIELDS = tuple(name for name in Sample.model_fields if name in FIELD_OWNERS)
_SAMPLE_PART = Sample.project(
    "key", *PART_FIELDS,
    task_key=(str | None, Field(default=None, min_length=1, max_length=MAX_TASK_KEY_CHARS)),
    scenario=(Scenario | None, None),
    split=(SampleSplit | None, None),
)


#: What every part carries whatever its role.
_ALWAYS_SENT = frozenset({"key", "role", "seal_step"})
#: The roles whose part may name files to link (`files_to_link`): those that own `environment`.
_LINKING_ROLES = (_HARBOR, _GENERATOR)


class FileToLink(BaseModel):
    """A file a part names by its stored name because its upload had not landed when the part went (EL N17): the
    server links it to the part's `environment` once stored, and answers 503 `files_pending` until then, for at most
    an hour after `named_at`. Never stored on the part itself."""

    #: The run file's name (`samples/e<epoch>/<attempt key>/<file>`).
    name: str = Field(min_length=1, max_length=MAX_TRIAL_PATH_CHARS)
    #: Its `TrialFile.path` and `role` once linked.
    path: str = Field(max_length=MAX_TRIAL_PATH_CHARS)
    role: str = Field(max_length=64)
    kind: str | None = Field(default=None, max_length=32)
    #: The bytes' digest when the SDK knows it: only that version links (another version is not this file).
    sha256: str | None = Field(default=None, max_length=128)
    #: When the part named it (unix seconds, the SDK's clock): bounds the wait, so a file never stored cannot hold
    #: its run's later writes forever.
    named_at: float = Field(ge=0)
    #: Linked as a log (`environment.logs`), else an output.
    is_log: bool = False


def find_foreign_fields(role: PartRole, fields: dict) -> list[str]:
    """Fields holding a value that `role` may not send (an empty list or dict is no value)."""
    return sorted(name for name, value in fields.items()
                  if value not in (None, [], {}) and role not in FIELD_OWNERS.get(name, (role,)))


def holds_dataset_fields(part: Mapping[str, Any]) -> bool:
    """Whether a part's JSON names its dataset or its context limit: the two a server takes, or drops, together."""
    sampling = part.get("sampling") or {}
    return part.get("dataset_name") is not None or sampling.get("max_context_tokens") is not None


def _get_fields(value: Any) -> Mapping[str, Any]:
    """A checked record or the unchecked fields of a dropped part."""
    return value if isinstance(value, Mapping) else getattr(value, "__dict__", None) or {}


def _has_output_files(content: Mapping, environment: Mapping, pending: list) -> bool:
    """An explicit output list wins. Otherwise ignore attached inputs and targets when counting legacy files."""
    if content.get("outputs") is not None:
        return bool(content["outputs"])
    files = environment.get("outputs") or []
    ids = environment.get("artifact_ids") or []
    if not content:
        return bool(pending or files or ids)
    claimed = {_get_fields(item).get("role") for name in ("inputs", "references")
               for item in content.get(name) or [] if _get_fields(item).get("kind") == "file"}
    if any(_get_fields(file).get("role") not in claimed for file in pending):
        return True
    sources = set()
    for file in files:
        link = _get_fields(file)
        if link.get("role") not in claimed:
            return True
        sources.add(str(link.get("artifact_id")))
    return any(str(file_id) not in sources for file_id in ids)


class SamplePartIn(_SAMPLE_PART):
    """One part on the wire. The server derives the sample id from `key` and the batch's write epoch."""

    role: PartRole
    #: The step this part counts toward in that step's seal; stamped once by the producer.
    seal_step: int | None = Field(default=None, ge=0)
    #: An attempt part's beat.
    heartbeat_at: datetime | None = None
    #: An attempt part's kind (`AttemptKind`); none reads as progress (`LEGACY_ATTEMPT_KIND`).
    attempt_kind: AttemptKind | None = None
    start: AttemptStart | None = None
    progress: AttemptProgress | None = None
    end: AttemptEnd | None = None
    #: The producer key of the attempt this one replaces (Harbor `retry_of`): that one reads superseded.
    supersedes_key: str | None = Field(default=None, max_length=MAX_KEY_CHARS)
    #: Files whose upload had not landed when this part went (EL N17): linked into `environment` by the server.
    files_to_link: list[FileToLink] = Field(default_factory=list, max_length=2 * MAX_TRIAL_FILES)
    #: Fields it sent that its role does not own (`FIELD_OWNERS`), taken off it: the writer counts them.
    _stripped_fields: tuple[str, ...] = PrivateAttr(default=())

    @property
    def stripped_fields(self) -> tuple[str, ...]:
        return self._stripped_fields

    @model_validator(mode="after")
    def _owned(self) -> SamplePartIn:
        fields = {name: getattr(self, name) for name in type(self).model_fields if name not in _ALWAYS_SENT}
        # Stripped, never refused (D20): a 422 would cost every other part, seal and task of the batch.
        self._stripped_fields = tuple(find_foreign_fields(self.role, fields))
        if self.files_to_link and self.role not in _LINKING_ROLES:
            self._stripped_fields += ("files_to_link",)
        for name in self._stripped_fields:
            object.__setattr__(self, name, type(self).model_fields[name].get_default(call_default_factory=True))
            self.__pydantic_fields_set__.discard(name)
        if self.role is PartRole.GENERATOR and self.task_key is None:
            raise ValueError("a generator part names its task_key")
        if self.role is PartRole.ATTEMPT:
            self._check_attempt()
        if is_label_reread(self.role, fields) and len(list_reread_labels(fields)) > 1:
            raise ValueError(f"a reread that only labels its sample sends one of {', '.join(REREAD_LABEL_FIELDS)}")
        return self

    def _check_attempt(self) -> None:
        """An attempt part is keyed by its attempt, and sends only its own kind's block (an end always has one)."""
        if self.attempt_key is not None and self.attempt_key != self.key:
            raise ValueError("an attempt part is keyed by its attempt: attempt_key must equal key")
        for kind, name in ATTEMPT_KIND_FIELDS.items():
            if getattr(self, name) is not None and self.attempt_kind is not kind:
                raise ValueError(f"only an attempt_kind={kind} part sends `{name}`")
        if self.split is not None and self.attempt_kind is not AttemptKind.START:
            raise ValueError("only an attempt_kind=start part names its `split`")
        if self.attempt_kind is AttemptKind.END and self.end is None:
            raise ValueError("an end part says how it ended (`end.outcome`)")
        is_canceled = self.end is not None and self.end.outcome is AttemptOutcome.CANCELED
        if is_canceled and self.error_reason not in (None, SampleErrorReason.CANCELED):
            raise ValueError("a canceled attempt's error_reason is `canceled`")

    @property
    def is_final(self) -> bool:
        """The sample is finished, and this part counts toward its seal: a generator part with content, a grade
        (reward or verdict), an error, a drop or an eval row's results; a trainer part that consumed or dropped the
        sample. Attempt beats, scorer, harbor and reread parts never do."""
        has_drop = self.drop_reason is not None
        if self.role is PartRole.GENERATOR:
            outputs = _get_fields(self.content).get("outputs")
            has_content = bool(outputs) if outputs is not None else bool(
                self.response or self.response_blob or self.turns or self.turns_blob
            )
            has_grade = self.reward is not None or self.passed is not None
            return has_content or has_grade or self.error_reason is not None or has_drop or self.has_eval_results
        return self.role is PartRole.TRAINER and (self.consumed_step is not None or has_drop)

    @property
    def has_eval_results(self) -> bool:
        """An eval (or SFT) row delivered whole: a generator part naming a split other than train that holds its
        scores, files or notes (`metrics`, `environment` outputs, `extras`; EL P5b: a TTS clip with its WER, an image
        with its CLIP score, no response and no grade). Such a row has no rollout still running: a live eval try
        speaks through its attempt parts until this part lands. A train rollout with none of the finished fields
        stays in flight. Reads unchecked fields too (a dropped part's, `model_construct`), as `is_final` does."""
        if self.split not in (SampleSplit.EVAL, SampleSplit.SFT):  # an unchecked part's junk split names neither
            return False
        if self.metrics or self.extras:
            return True
        return _has_output_files(_get_fields(self.content), _get_fields(self.environment), self.files_to_link or [])
