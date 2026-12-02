"""Teach-by-watching — the pure recorder (bots B5 half 2, 2026-09-07).

The user drives a HEADED browser window the agent cannot reach; an init
script inside that window reports what the user does (a click, a changed
field, a form submit, a navigation) and this module turns each report into
ONE human-readable, replayable step. Stopping the recording hands the steps
to the A3 routine-draft path (``RoutineDraftStore.create(...,
proposed_by="recorder")``) — no new storage, no new card, no new approval
route (design note ``tasks/plan-b5-group-threads.md`` D10).

Two rules this module enforces at the source:

* **A secret never becomes a step.** Every changed field is classified with
  the same ``browser_fields.classify_field`` the act verb refuses on; a
  ``secret`` field (password, one-time code, card CSC — by type, autocomplete
  or the multilingual name patterns) is recorded as
  ``[typed into a secret field: <label>]`` with NO value, ever. The window's
  init script already blanks a password-typed value before it crosses into
  Python (defence in depth, same as ``FORM_PAYLOAD_JS``); this module drops
  the value for every other secret-classed field before it touches a step.
  ``financial`` / ``pii`` values are masked exactly as on the submit card.
* **Steps are strings the user can read and edit, and the engine can parse
  back.** The grammar is a technical format (like a cron expression), not
  prose: ``open <url>`` · ``click "<name>" (<role>)`` · ``type "<text>" into
  "<name>" (<role>)`` · ``select "<value>" in "<name>" (<role>)`` · ``press
  <Key>`` · ``submit "<name>" (<role>)`` · the secret marker above. Quoted
  parts are JSON strings (so a name with a quote survives); ``parse_step``
  is the inverse of ``format_step`` and a round-trip test pins it.

No Playwright here: the recorder is a pure function over event dicts + the
field rules, which is what makes "a password value never reaches a step"
a unit test rather than a promise.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any

from agntspace.integrations.browser_fields import FieldRules, classify_field, mask_value

__all__ = ["RecordedStep", "SessionRecorder", "format_step", "parse_step", "replay_plan", "STEP_KINDS", "SECRET_STEP_PREFIX"]

STEP_KINDS = ("open", "click", "type", "select", "press", "submit", "secret", "unknown")
SECRET_STEP_PREFIX = "[typed into a secret field: "
_MAX_NAME = 120
_MAX_TEXT = 500
_NAV_SKIP_PREFIXES = ("about:", "chrome:", "chrome-error:", "data:", "blob:", "javascript:")  # arch:deterministic — browser-internal URL schemes, not content
# Text fields a click merely focuses — the typing that follows is the step.
_FOCUS_ONLY_INPUT_TYPES = {"", "text", "search", "email", "url", "tel", "number", "password", "date", "time", "datetime-local", "month", "week"}  # arch:deterministic — the HTML input types whose click only places the caret
_RECORDED_KEYS = {"Enter", "Escape"}


@dataclass
class RecordedStep:
    kind: str
    name: str = ""
    role: str = ""
    text: str = ""
    url: str = ""
    raw: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {"kind": self.kind, "name": self.name, "role": self.role, "text": self.text, "url": self.url, "raw": self.raw}


def _q(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)


def format_step(step: RecordedStep) -> str:
    role = step.role or "element"
    if step.kind == "open":
        return f"open {step.url}"
    if step.kind == "click":
        return f"click {_q(step.name)} ({role})"
    if step.kind == "type":
        return f"type {_q(step.text)} into {_q(step.name)} ({role})"
    if step.kind == "select":
        return f"select {_q(step.text)} in {_q(step.name)} ({role})"
    if step.kind == "press":
        return f"press {step.text}"
    if step.kind == "submit":
        return f"submit {_q(step.name)} ({role})"
    if step.kind == "secret":
        return f"{SECRET_STEP_PREFIX}{step.name}]"
    return step.raw


_STR = r'("(?:[^"\\]|\\.)*")'
_ROLE = r"\(([^)]*)\)"
_RE_OPEN = re.compile(r"^open (\S+)$")
_RE_CLICK = re.compile(rf"^click {_STR} {_ROLE}$")
_RE_TYPE = re.compile(rf"^type {_STR} into {_STR} {_ROLE}$")
_RE_SELECT = re.compile(rf"^select {_STR} in {_STR} {_ROLE}$")
_RE_PRESS = re.compile(r"^press (\S{1,40})$")
_RE_SUBMIT = re.compile(rf"^submit {_STR} {_ROLE}$")
_RE_SECRET = re.compile(r"^\[typed into a secret field: (.*)\]$")


def parse_step(text: str) -> RecordedStep:
    """The inverse of ``format_step``. Anything the grammar does not cover
    comes back as ``kind="unknown"`` carrying the raw line — the dry run
    reports it as such instead of guessing."""
    s = (text or "").strip()
    if not s:
        return RecordedStep(kind="unknown", raw=s)
    m = _RE_OPEN.match(s)
    if m:
        return RecordedStep(kind="open", url=m.group(1))
    m = _RE_CLICK.match(s)
    if m:
        return RecordedStep(kind="click", name=json.loads(m.group(1)), role=m.group(2))
    m = _RE_TYPE.match(s)
    if m:
        return RecordedStep(kind="type", text=json.loads(m.group(1)), name=json.loads(m.group(2)), role=m.group(3))
    m = _RE_SELECT.match(s)
    if m:
        return RecordedStep(kind="select", text=json.loads(m.group(1)), name=json.loads(m.group(2)), role=m.group(3))
    m = _RE_PRESS.match(s)
    if m:
        return RecordedStep(kind="press", text=m.group(1))
    m = _RE_SUBMIT.match(s)
    if m:
        return RecordedStep(kind="submit", name=json.loads(m.group(1)), role=m.group(2))
    m = _RE_SECRET.match(s)
    if m:
        return RecordedStep(kind="secret", name=m.group(1))
    return RecordedStep(kind="unknown", raw=s)


def replay_plan(steps: list[str]) -> list[RecordedStep]:
    return [parse_step(str(s)) for s in (steps or [])]


def _clean(value: Any, limit: int = _MAX_NAME) -> str:
    return " ".join(str(value or "").split())[:limit]


class SessionRecorder:
    """Turns the init script's event reports into steps. One instance per
    recording; ``steps`` is the list of strings the draft receives."""

    def __init__(self, rules: FieldRules, *, max_steps: int = 200, max_text: int = _MAX_TEXT) -> None:
        self._rules = rules
        self._max_steps = max(1, int(max_steps))
        self._max_text = max(1, int(max_text))
        self._steps: list[RecordedStep] = []
        self.truncated = False
        self.ignored = 0

    # ── output ──────────────────────────────────────────────────────
    @property
    def steps(self) -> list[str]:
        return [format_step(s) for s in self._steps]

    @property
    def recorded(self) -> list[RecordedStep]:
        return list(self._steps)

    def __len__(self) -> int:
        return len(self._steps)

    # ── input ───────────────────────────────────────────────────────
    def on_event(self, evt: dict[str, Any]) -> RecordedStep | None:
        """One report from the window. Returns the step it became, or None
        when the event was noise (a focus click, a duplicate) or the
        recording is full."""
        if not isinstance(evt, dict):
            return None
        kind = str(evt.get("kind") or "").strip().lower()
        if kind == "navigate":
            return self._navigate(evt)
        if kind == "click":
            return self._click(evt)
        if kind == "change":
            return self._change(evt)
        if kind == "submit":
            return self._submit(evt)
        if kind == "key":
            return self._key(evt)
        self.ignored += 1
        return None

    # ── helpers ─────────────────────────────────────────────────────
    def _push(self, step: RecordedStep) -> RecordedStep | None:
        if len(self._steps) >= self._max_steps:
            self.truncated = True
            return None
        self._steps.append(step)
        return step

    @property
    def _last(self) -> RecordedStep | None:
        return self._steps[-1] if self._steps else None

    @staticmethod
    def _name_of(evt: dict[str, Any]) -> str:
        # The element as the user saw it: its label first, then the visible
        # text / aria-label / placeholder, then the technical name / id.
        for key in ("label", "text", "placeholder", "name", "id"):
            v = _clean(evt.get(key))
            if v:
                return v
        return ""

    @staticmethod
    def _role_of(evt: dict[str, Any]) -> str:
        return _clean(evt.get("role") or evt.get("tag") or "", 40).lower()

    def _navigate(self, evt: dict[str, Any]) -> RecordedStep | None:
        url = _clean(evt.get("url"), 2000)
        if not url or url.lower().startswith(_NAV_SKIP_PREFIXES):
            self.ignored += 1
            return None
        last = self._last
        # Same page as the open step already recorded (the browser may report the
        # start URL with a trailing slash the caller did not write).
        if last is not None and last.kind == "open" and last.url.rstrip("/") == url.rstrip("/"):
            self.ignored += 1
            return None
        # A navigation right after a click / submit / select is what that
        # step CAUSED — replaying the click reproduces it; re-opening the
        # landing URL would reload the page (and lose a POST result).
        if last is not None and last.kind in ("click", "submit", "select", "press"):
            self.ignored += 1
            return None
        return self._push(RecordedStep(kind="open", url=url))

    def _click(self, evt: dict[str, Any]) -> RecordedStep | None:
        tag = _clean(evt.get("tag"), 40).lower()
        typ = _clean(evt.get("type"), 40).lower()
        editable = bool(evt.get("editable"))
        if editable and tag in ("textarea", "input", "") and typ in _FOCUS_ONLY_INPUT_TYPES and tag != "":
            self.ignored += 1  # a click that only places the caret
            return None
        if tag == "input" and typ in ("checkbox", "radio"):
            # the change event carries the resulting state; one step per toggle
            self.ignored += 1
            return None
        name, role = self._name_of(evt), self._role_of(evt)
        if bool(evt.get("is_submit")):
            return self._submit_step(name, role)
        return self._push(RecordedStep(kind="click", name=name, role=role))

    def _submit_step(self, name: str, role: str) -> RecordedStep | None:
        last = self._last
        if last is not None and last.kind == "submit" and (last.name == name or not name):
            self.ignored += 1
            return None
        return self._push(RecordedStep(kind="submit", name=name, role=role or "button"))

    def _submit(self, evt: dict[str, Any]) -> RecordedStep | None:
        name = _clean(evt.get("text")) or _clean(evt.get("name")) or _clean(evt.get("id"))
        return self._submit_step(name, "form")

    def _change(self, evt: dict[str, Any]) -> RecordedStep | None:
        tag = _clean(evt.get("tag"), 40).lower()
        typ = _clean(evt.get("type"), 40).lower()
        name, role = self._name_of(evt), self._role_of(evt)
        if tag == "input" and typ in ("checkbox", "radio"):
            return self._push(RecordedStep(kind="click", name=name, role=role))
        if tag == "select":
            return self._push(RecordedStep(kind="select", text=_clean(evt.get("value"), self._max_text), name=name, role=role))
        if typ == "file":
            self.ignored += 1  # a file picker is the user's own dialog; never replayable
            return None
        cls = classify_field(
            self._rules,
            name=str(evt.get("name") or ""), type=typ, autocomplete=str(evt.get("autocomplete") or ""),
            placeholder=str(evt.get("placeholder") or ""), label=str(evt.get("label") or ""),
        )
        if typ == "password" or bool(evt.get("secret")) or cls == "secret":
            # The value is never read. Not masked, not hashed — absent.
            return self._replace_or_push(RecordedStep(kind="secret", name=name, role=role))
        value = str(evt.get("value") or "")[: self._max_text]
        if cls in ("financial", "pii"):
            value = mask_value(cls, value)
        return self._replace_or_push(RecordedStep(kind="type", text=value, name=name, role=role))

    def _replace_or_push(self, step: RecordedStep) -> RecordedStep | None:
        # A field's change event fires when the value is COMMITTED — on blur,
        # or on the Enter that commits it — so it arrives after the keydown
        # that caused it: a type step landing right behind `press` belongs
        # before it (measured in a real Chromium: keydown first, change second).
        trailing_press = self._steps.pop() if self._steps and self._steps[-1].kind == "press" else None
        try:
            # Re-typing into the same field replaces the earlier step: the last
            # value is the one the user meant.
            last = self._last
            if last is not None and last.kind in ("type", "secret") and last.name == step.name and last.role == step.role:
                self._steps[-1] = step
                return step
            return self._push(step)
        finally:
            if trailing_press is not None:
                self._steps.append(trailing_press)

    def _key(self, evt: dict[str, Any]) -> RecordedStep | None:
        key = _clean(evt.get("key"), 40)
        if key not in _RECORDED_KEYS or bool(evt.get("in_form")):
            self.ignored += 1  # Enter inside a form is the submit event's job
            return None
        return self._push(RecordedStep(kind="press", text=key))
