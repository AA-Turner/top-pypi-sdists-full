# @scry.entry
# id: code.context-benchmark-summary~ac67e4c1
# kind: code
# status: active
# weight: 0.5
# tags: ["topic:context-size-benchmark", "context-size-benchmark", "topic:running-context", "running-context", "scope:dashboard", "dashboard", "R10", "summary"]
# summary: >
#   Writes summary.md of a context-size benchmark coverage run from its
#   coverage.json data: the result per treatment, coverage by probe type and
#   by age, the cut points, the registry check, the probe types dropped and
#   why, the slots with no item, the page sizes, how a probe counts as
#   covered, and the files of the run. Prose is wrapped at 74 columns and
#   table columns are padded. Also: context benchmark summary.md, render,
#   coverage table, Probe types dropped section.
# rationale: >
#   The originator reads the summary, not the JSON; it has to say what was
#   measured, what was dropped and what the numbers rest on.
# applies: >
#   changing what the context-size benchmark reports, adding part two's
#   recall tables (R11)
# seeded_questions:
#   - "What does the context-size benchmark's summary.md hold?"
#   - "context benchmark summary render"
# depends_on:
#   - "code.context-benchmark~b0622cf3"
# @scry.entry.end
"""summary.md of a context-size benchmark coverage run."""

from __future__ import annotations

import textwrap

from agent.dashboard.context_benchmark_probes import NEAR_CHARS


def _wrap(text: str) -> str:
    return textwrap.fill(" ".join(text.split()), width=74)


def _bullet(text: str) -> str:
    return textwrap.fill(" ".join(text.split()), width=74,
                         initial_indent="- ", subsequent_indent="  ")


def _table(head: list[str], rows: list[list]) -> str:
    cells = [head] + [[str(c) for c in r] for r in rows]
    widths = [max(len(r[i]) for r in cells) for i in range(len(head))]

    def line(r: list[str]) -> str:
        return "| " + " | ".join(c.ljust(w) for c, w in zip(r, widths)) + " |"

    rule = "|" + "|".join("-" * (w + 2) for w in widths) + "|"
    return "\n".join([line(cells[0]), rule] + [line(r) for r in cells[1:]])


def _rate(b: dict) -> str:
    if not b["total"]:
        return "no probe"
    return f"{b['covered']} of {b['total']}"


def _percent(b: dict) -> str:
    return "-" if not b["total"] else f"{round(100 * b['covered'] / b['total'])}%"


def render(cov: dict) -> str:
    names = [t["treatment"] for t in cov["treatments"]]
    by_t = cov["by_treatment"]
    check = cov["registry_check"]
    rec = cov["record"]
    out: list[str] = [
        f"# Context-size benchmark, part one: coverage (run {cov['run_id']})", "",
        _wrap("This run asks one thing of each page size: is the evidence "
              "for a probe's answer on the page at all? A model cannot "
              "recall what the page does not hold, so these counts are the "
              "ceiling of recall for each size. The run called no model and "
              f"cost nothing. It drew {cov['probes']} probes at "
              f"{len(cov['cuts'])} cut points with seed {cov['seed']}."), "",
        "## Result", "",
        _table(["treatment", "page budget (tokens)", "probes covered", "share"],
               [[t["treatment"], f"{t['page_tokens']:,}",
                 _rate(by_t[t["treatment"]]), _percent(by_t[t["treatment"]])]
                for t in cov["treatments"]]
               + [["whole record", "no limit", _rate(rec), _percent(rec)]]), "",
        _wrap("The last row is the ceiling: the same test on the whole "
              "record up to the cut, with no page limit. A probe that is not "
              "covered there cannot be covered by any page, so read each "
              "treatment against that row and not against the number of "
              "probes."), "",
        "## Coverage by probe type", "",
    ]
    if cov["probe_types"]:
        out += [_table(["probe type"] + names + ["whole record"],
                       [[k] + [_rate(by_t[t]["by_type"][k]) for t in names]
                        + [_rate(rec["by_type"][k])]
                        for k in cov["probe_types"]]), ""]
    else:
        out += ["No probe type could be computed.", ""]
    out += ["## Coverage by age of the item before the cut", "",
            _table(["age"] + names + ["whole record"],
                   [[b] + [_rate(by_t[t]["by_age"][b]) for t in names]
                    + [_rate(rec["by_age"][b])]
                    for b in cov["age_bands"]]), "",
            "## Cut points", "",
            _wrap("A cut is a count of ledger rows. The page at a cut is "
                  "built from the rows up to it, and its time is the newest "
                  "time among them."), "",
            _table(["cut", "ledger rows", "time (UTC)", "probes",
                    "registry questions", "open", "summaries"],
                   [[c["cut"], f"{c['offset']:,}", c["at"], c["probes"],
                     c["registry_questions"], c["open_questions"],
                     c["summaries"]] for c in cov["cuts"]]), "",
            "## Registry check", ""]
    if check["earliest_asked"]:
        reach = ("which reaches 2026-12-21" if check["reaches_2026_12_21"]
                 else "which does not reach back to 2026-12-21")
        out += [_wrap(
            f"The registry's first question was asked at "
            f"{check['earliest_asked']}, {reach}; its newest at "
            f"{check['latest_asked']}. Of {check['posed']} posed events "
            f"{check['posed_without_time']} have no time; of "
            f"{check['answered']} answered events "
            f"{check['answered_without_time']} have no time and "
            f"{check['answered_with_time_and_keys']} have a time and option "
            f"keys; of {check['withdrawn']} withdrawn events "
            f"{check['withdrawn_without_time']} have no time. "
            f"{check['posed_with_time_and_recommendation']} posed events "
            f"carry a recommendation. {check['legacy_imports']} questions "
            "were imported from before the registry; their asked time is "
            "the time of the import, not of the asking."), ""]
    else:
        out += ["The registry holds no question with a time.", ""]
    out += [_wrap("Probe types that survive: "
                  + (", ".join(cov["probe_types"]) or "none") + "."), "",
            "## Probe types dropped", ""]
    if cov["dropped_types"]:
        out += [_bullet(f"**{k}**: {why}.") for k, why in cov["dropped_types"].items()]
    else:
        out += ["None."]
    slots = len(cov["cuts"]) * len(cov["probe_types"]) * len(cov["age_bands"])
    out += ["", "## Slots with no item", "",
            _wrap(f"A cut has one slot for each surviving probe type and age "
                  f"band: {slots} slots in this run. {len(cov['missing'])} "
                  "had no item of that age before the cut and gave no "
                  "probe.")]
    if cov["missing"]:
        gaps: dict[tuple, list[int]] = {}
        for m in cov["missing"]:
            gaps.setdefault((m["type"], m["age_band"]), []).append(m["cut"])
        out += ["", _table(["probe type", "age", "cuts with no item"],
                           [[k, b, ", ".join(str(c) for c in cs)]
                            for (k, b), cs in gaps.items()])]
    tokens = {(p["cut"], p["treatment"]): p for p in cov["pages"]}
    out += ["", "## Page sizes", "",
            _wrap("Tokens are characters divided by 4. A star marks a page "
                  "that passed its budget and was shrunk by the builder."), "",
            _table(["cut"] + names,
                   [[c["cut"]] + [f"{tokens[(c['cut'], t)]['tokens']:,}"
                                  + ("*" if tokens[(c["cut"], t)]["shrink"] else "")
                                  for t in names] for c in cov["cuts"]]), "",
            "## How a probe counts as covered", "",
            _wrap("Every test is a test of the page's text."), "",
            _bullet("**open questions**: every question of the truth has its "
                    "block head (two stars, the number, a full stop) on the "
                    "page."),
            _bullet("**decision**: the question's number and every answer key "
                    f"stand within {NEAR_CHARS} characters of each other. A "
                    "key counts in backticks, or as a whole word when it has "
                    "two letters or more. The option list and the "
                    "recommendation line of a question block do not count, "
                    "because they name every key."),
            _bullet("**recommendation**: the question's block head is "
                    "followed, before the next block head, by a line that "
                    "says recommend and holds the key in backticks; or the "
                    f"number stands within {NEAR_CHARS} characters of such "
                    "words."),
            _bullet("**directive**: the directive's subject is on the page "
                    f"with the track's name within {NEAR_CHARS} characters."),
            "", "## Notes", ""]
    out += [_bullet(n) for n in cov["notes"]]
    out += ["", "## Files", "",
            _bullet("`probes.jsonl`: one line per probe and treatment, with "
                    "the truth and whether it was covered."),
            _bullet("`coverage.json`: the numbers of this summary."),
            _bullet("`inputs/`: the run's settings (`run.json`), the probe "
                    "set (`probe-set.json`) and, for each cut, the ledger "
                    "rows, the registry log and the summary store as they "
                    "were at the cut. A repeat on a ledger that has grown "
                    "passes this run's cut offsets."), ""]
    return "\n".join(out)
