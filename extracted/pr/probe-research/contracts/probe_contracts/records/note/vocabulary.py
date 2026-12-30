"""What a note is about."""

from __future__ import annotations

from ...compat import StrEnum


class NoteKind(StrEnum):
    """Every kind of note the Notes explorer can open: the team note, a project's,
    an experiment's or a run's note, or a titled sub-note. A sub-note lives
    under one of the others and shares its size limit. Sweep groups and files
    carry no notes, so a `parent_kind` of either is a 422.
    """

    # SUB_NOTE (0146) is a catalog row and a history target, NEVER a carrier:
    # it has no /v1/{plural} entity path, no `note_budget` (its cap is its
    # PARENT carrier's — a sub-note kind has no single cap), and no
    # entry in app/notes/service.py::CARRIERS. Code keyed exhaustively on the
    # carrier kinds must not learn it by accident, which is why the sub-note
    # paths derive from the parent instead.
    #
    # Sweep groups and files carry no notes (2026-10-16); their kinds left this
    # enum when 0374 dropped their storage (PLAN P3).

    TEAM_NOTE = "team_note"
    PROJECT = "project"
    EXPERIMENT = "experiment"
    RUN = "run"
    SUB_NOTE = "sub_note"
