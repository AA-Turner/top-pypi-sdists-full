"""Trainer metrics: each RL framework's raw-score key and its look-alikes, read and checked from
`trainer_metrics.json` (codegen draws the server's, CLI's and dashboard's copies from it). Stdlib only."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

TRAINER_METRICS_PATH = Path(__file__).with_name("trainer_metrics.json")
#: A title is a chart's name for people: plain words, this many at most.
MAX_TITLE_WORDS = 4


class TrainerMetricsError(ValueError):
    """The list breaks a rule; the message names the entry and the key."""


@dataclass(frozen=True)
class TrainerKey:
    """One metric key a trainer logs, its plain title, and what it measures."""

    key: str
    title: str
    doc: str


@dataclass(frozen=True)
class Trainer:
    """One framework's entry: the key to read as the reward, and the curves that look like it but are not."""

    name: str
    doc: str
    score: TrainerKey
    look_alikes: tuple[TrainerKey, ...]


@dataclass(frozen=True)
class TrainerMetrics:
    """The parsed, checked `trainer_metrics.json`."""

    doc: str
    trainers: tuple[Trainer, ...]

    @classmethod
    def load(cls, path: Path = TRAINER_METRICS_PATH) -> TrainerMetrics:
        raw = json.loads(path.read_text(encoding="utf-8"))

        def read_key(item: dict) -> TrainerKey:
            return TrainerKey(
                _read_text(item, "key"), _read_text(item, "title"), _read_text(item, "doc")
            )

        trainers = tuple(
            Trainer(
                name=_read_text(entry, "name"),
                doc=_read_text(entry, "doc"),
                score=read_key(entry.get("score") or {}),
                look_alikes=tuple(read_key(item) for item in entry.get("look_alikes", [])),
            )
            for entry in raw["trainers"]
        )
        metrics = cls(doc=raw["doc"], trainers=trainers)
        metrics.check()
        return metrics

    def check(self) -> None:
        """Refuse an empty entry, a title over MAX_TITLE_WORDS words, and a key with two roles or two titles.
        A score shared by two entries is fine (ART and TRL both log `train/reward`)."""
        names: set[str] = set()
        roles: dict[str, tuple[str, str, str]] = {}  # lowercased key -> (role, title, first entry)
        for trainer in self.trainers:
            if not trainer.name or not trainer.score.key:
                raise TrainerMetricsError(f"entry {trainer.name!r}: needs a name and a score key")
            if trainer.name in names:
                raise TrainerMetricsError(f"entry {trainer.name!r}: listed twice")
            names.add(trainer.name)
            seen_here: set[str] = set()
            for role, item in (
                ("score", trainer.score),
                *(("look-alike", k) for k in trainer.look_alikes),
            ):
                _check_title(trainer.name, item)
                folded = item.key.lower()
                if folded in seen_here:
                    raise TrainerMetricsError(
                        f"entry {trainer.name!r}: key {item.key!r} is listed twice"
                    )
                seen_here.add(folded)
                held = roles.setdefault(folded, (role, item.title, trainer.name))
                if held[0] != role:
                    raise TrainerMetricsError(
                        f"key {item.key!r} is a {held[0]} in {held[2]!r} and a {role} in {trainer.name!r}"
                    )
                if held[1] != item.title:
                    raise TrainerMetricsError(
                        f"key {item.key!r} is titled {held[1]!r} in {held[2]!r} and {item.title!r} in {trainer.name!r}"
                    )


def _read_text(item: dict, field: str) -> str:
    """A text field, or "" when missing or not a string (a JSON `null` must not load as "None")."""
    value = item.get(field)
    return value if isinstance(value, str) else ""


def _check_title(trainer: str, item: TrainerKey) -> None:
    if not item.key:
        raise TrainerMetricsError(f"entry {trainer!r}: a key is empty")
    words = item.title.split()
    if not words or len(words) > MAX_TITLE_WORDS:
        raise TrainerMetricsError(
            f"entry {trainer!r}: title {item.title!r} of {item.key!r} needs 1-{MAX_TITLE_WORDS} words"
        )
