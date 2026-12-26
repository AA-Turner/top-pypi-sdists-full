"""A run's `compare` view: what really differs between it and the runs `view_options.compare_to` names."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from ....sdk import errors
from ....shared.reads.run_comparison import MAX_RUNS, RunsNotComparable, compare_runs
from probe.mcp.tools.view import _Req, _ViewData

_RUN_PREFIX = "run:"
#: Changed files named per run here; `changed_file_count` says how many there are, `view="reproduce"` names them.
_MAX_FILES = 10


class CompareMixin:
    """Part of ResearchReadService: its methods run with `self` the ResearchReadService; compose() folds them into ResearchReadService."""

    def _view_run_compare(self, entity: dict, request: _Req) -> _ViewData:
        """The comparison `probe run compare` prints. The rows (changed settings, then numbers, then data) page by
        `cursor`; the code verdict, the counts and what is missing come on the first page only."""
        refs = [str(entity["id"]), *_list_other_runs(request.filters.get("compare_to"))]
        try:
            found = compare_runs(self.source.client, refs)
        except RunsNotComparable as error:
            raise errors.ValidationError(str(error), status=422) from error
        answer = found.to_dict()
        rows = [{"about": about, **asdict(row)} for about, part in
                (("setting", found.settings.different), ("number", found.numbers), ("data", found.data)) for row in part]
        payload = {"runs": answer["runs"]}
        if not request.offset:
            settings = found.settings
            payload |= {"settings": {"different_count": len(settings.different), "same_count": settings.same_count,
                                     "hidden": settings.hidden}, "code": answer["code"], "notes": answer["notes"]}
            for code in payload["code"]["runs"]:
                code["changed_files"] = code["changed_files"][:_MAX_FILES]
        return _ViewData(
            payload=payload,
            rows=rows,
            exact_fit=True,
            named_ids=frozenset(run.id.lower() for run in found.runs),
        )


def _list_other_runs(compare_to: Any) -> list[str]:
    """`run:<ref>` or a list of them, the prefix optional."""
    named = compare_to if isinstance(compare_to, list) else [compare_to]
    refs = [ref.strip().removeprefix(_RUN_PREFIX) if isinstance(ref, str) else "" for ref in named]
    if not refs or not all(refs):
        raise errors.ValidationError(
            f'view=\'compare\' needs view_options={{"compare_to": "run:<ref>"}}, or a list of up to {MAX_RUNS - 1} runs',
            status=422,
        )
    return refs
