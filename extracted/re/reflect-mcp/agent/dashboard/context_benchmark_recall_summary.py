# @scry.entry
# id: code.context-benchmark-recall-summary~4eee054d
# kind: code
# status: active
# weight: 0.5
# extras:
#   lifecycle: implemented
# tags: ["topic:context-benchmark", "context-benchmark", "topic:running-context", "running-context", "scope:dashboard", "dashboard", "R11", "topic:summary", "summary"]
# summary: >
#   Writes the part-two section of a context-size benchmark run's summary.md from its recall.json
#   and coverage.json: where the run stands (finished, stopped by the spend guard, calls that
#   failed), recall per treatment twice (over all probes, and over the probes part one found on
#   that treatment's page), recall by probe type and by age, recall per cut with a star on each
#   page that was over its budget and shrunk, tokens read and seconds per probe (median and 90th
#   percentile), the cost at the run's prices, how an answer is scored, and the files. Also:
#   context benchmark recall summary, part two summary, recall tables, shrunk page star, render
#   recall.
# rationale: >
#   Kept apart from part one's renderer so a coverage-only run's summary is unchanged and the
#   recall section can be read and tested by itself.
# applies: >
#   changing what the benchmark's summary says about recall, tokens, latency or cost
# seeded_questions:
#   - "Where is the recall part of the context benchmark's summary written?"
#   - "context benchmark summary recall tables"
# @scry.entry.end
"""summary.md, part two: recall by a model (unit R11)."""
from __future__ import annotations

from agent.dashboard.context_benchmark_summary import _bullet, _table, _wrap


def _rate(b: dict) -> str:
    return f"{b['correct']} of {b['total']}"


def _percent(b: dict) -> str:
    return "-" if not b["total"] else f"{round(100 * b['correct'] / b['total'])}%"


def _num(value, unit: str = "") -> str:
    return "-" if value is None else f"{value:,}{unit}"


def _standing(rec: dict) -> list[str]:
    out = [_wrap(
        f"This part asked a model the probes of part one, from the page "
        f"alone, with tools switched off: one fresh session for each cut "
        f"and treatment, {rec['repeats']} "
        f"{'repeat' if rec['repeats'] == 1 else 'repeats'} of each probe. "
        f"It made {rec['calls']:,} of {rec['expected_calls']:,} calls and "
        f"cost {rec['cost_usd']:.2f} US dollars at the prices below."), ""]
    if rec["stopped"]:
        b = rec["stopped"]["before"]
        out += [_wrap(
            f"**The run stopped before a call.** The spend guard refused "
            f"the call for probe {b['probe_id']} (cut {b['cut']}, treatment "
            f"{b['treatment']}, repeat {b['repeat']}), which it estimated "
            f"at {rec['stopped']['estimate_usd']:.4f} US dollars. Reason: "
            f"{rec['stopped']['reason']}. The guard said: "
            f"{rec['stopped']['message']}"), "",
            _wrap("No call was made after the refusal. The answers already "
                  "given are kept, and `reflect bench context-size --resume "
                  f"{rec['run_id']}` asks the rest."), ""]
    if rec["errors"]:
        out += [_wrap(f"{len(rec['errors'])} "
                      f"{'session' if len(rec['errors']) == 1 else 'sessions'} "
                      "ended on a call that failed. Their probes have no "
                      "answer and are asked again by `--resume`."), ""]
        out += [_bullet(f"cut {e['cut']}, {e['treatment']}, probe "
                        f"{e['probe_id']}: {e['error']}") for e in rec["errors"]]
        out += [""]
    if not rec["finished"] and not rec["stopped"] and not rec["errors"]:
        out += [_wrap("**The run is not finished.** It was interrupted; the "
                      "answers given so far are kept and `--resume` asks "
                      "the rest."), ""]
    return out


def render(rec: dict, cov: dict) -> str:
    names = rec["treatments"]
    by_t = rec["by_treatment"]
    budget = {t["treatment"]: t["page_tokens"] for t in cov["treatments"]}
    star = {t: ("*" if by_t[t]["shrunk_cuts"] else "") for t in names}
    out: list[str] = [f"# Part two: recall by a model (run {rec['run_id']})", ""]
    out += _standing(rec)
    out += [
        "## Recall", "",
        _wrap("Each treatment has two rates. The first is over all probes. "
              "The second is over the probes on the page: the probes whose "
              "evidence part one found on that treatment's page at that "
              "cut. A model cannot recall what the page does not hold, so "
              "the second rate is the model's own share."), "",
        _table(["treatment", "page budget (tokens)", "over all probes", "share",
                "over the probes on the page", "share"],
               [[t + star[t], f"{budget.get(t, 0):,}", _rate(by_t[t]["all"]),
                 _percent(by_t[t]["all"]), _rate(by_t[t]["on_page"]),
                 _percent(by_t[t]["on_page"])] for t in names]), "",
        _wrap("A star marks a page that was over its budget and was shrunk "
              "by the builder. On a treatment's name it means at least one "
              "of its pages was; the table by cut shows which."), "",
        "## Recall by probe type", "",
        _wrap("Each cell: over all probes, then over the probes on the page."), "",
        _table(["probe type"] + [t + star[t] for t in names],
               [[k] + [f"{_rate(by_t[t]['all']['by_type'][k])}; "
                       f"{_rate(by_t[t]['on_page']['by_type'][k])}" for t in names]
                for k in rec["probe_types"]]), "",
        "## Recall by age of the item before the cut", "",
        _table(["age"] + [t + star[t] for t in names],
               [[b] + [f"{_rate(by_t[t]['all']['by_age'][b])}; "
                       f"{_rate(by_t[t]['on_page']['by_age'][b])}" for t in names]
                for b in rec["age_bands"]]), "",
        "## Recall by cut", "",
        _wrap("Over all probes of the cut. A star marks a page that was "
              "over its budget and shrunk."), "",
        _table(["cut"] + names,
               [[c] + [f"{cell['correct']} of {cell['total']}"
                       + ("*" if cell["shrunk"] else "")
                       for cell in (rec["by_cut"][c][t] for t in names)]
                for c in sorted(rec["by_cut"], key=int)]), "",
        "## Tokens and seconds per probe", "",
        _wrap("Tokens read are the input a call read: full-price input "
              "plus the cached input it read and wrote. Seconds are to the "
              "full answer. These calls use no tools, so the seconds "
              "compare the treatments with each other and not with the "
              "chat's turns."), "",
        _table(["treatment", "calls", "tokens read per probe (mean)",
                "output tokens (mean)", "seconds (median)",
                "seconds (90th percentile)", "cost (US dollars)"],
               [[t, by_t[t]["calls"], _num(by_t[t]["tokens_read_mean"]),
                 _num(by_t[t]["output_tokens_mean"]), _num(by_t[t]["seconds_median"]),
                 _num(by_t[t]["seconds_p90"]), f"{by_t[t]['cost_usd']:.2f}"]
                for t in names]), "",
        "## Pages that kept their open questions and newest answers", "",
        _wrap("Of the pages a session was started on: how many held every "
              "open question whole, and how many held each of the newest "
              "chat exchanges."), "",
        _table(["treatment", "pages", "open questions whole", "newest exchanges whole"],
               [[t, by_t[t]["invariants"]["pages"],
                 by_t[t]["invariants"]["open_questions_whole"],
                 by_t[t]["invariants"]["newest_whole"]] for t in names]), "",
        "## Model, prices and the spend guard", "",
        _bullet("Model: " + (", ".join(rec["models"]) or "no answer yet") + "."),
        _bullet(f"Prices used: {rec['prices']['input']:g} US dollars per "
                f"million input tokens and {rec['prices']['output']:g} per "
                "million output tokens. Source: "
                f"{rec['prices'].get('source') or 'not given'}."),
        _bullet("Cached input is counted at "
                f"{rec['prices'].get('cache_read', rec['prices']['input'] * 0.1):g} "
                "US dollars per million tokens when read and "
                f"{rec['prices'].get('cache_write', rec['prices']['input'] * 1.25):g} "
                "when written. The cost is this list price; what the box's "
                "login is billed may differ."),
        _bullet(f"Every call passed the spend guard first, as provider "
                f"`{rec['provider']}`, with the run counted as one wake. "
                "The estimate of a call is its context at the input price "
                "times 1.25, plus 1,000 tokens at the output price for the "
                "answer."), "",
        "## How an answer is scored", "",
        _wrap("By exact match, by code. The answer's items must be the "
              "truth's items and nothing else, in any order: question "
              "numbers for open questions, option keys for a decision or a "
              "recommendation, the track's name and the day for a "
              "directive. Spaces, backticks, capital letters and one final "
              "full stop are ignored. An answer with any other word is "
              "wrong, as is \"unknown\"."), ""]
    if rec["repeats"] > 1:
        a = rec["agreement"]
        out += [_wrap(f"Repeats: for {a['same']} of {a['probes']} probe and "
                      "treatment pairs every repeat got the same verdict. "
                      "Model answers are not deterministic; the repeats of "
                      "a probe are asked in the same session, one after "
                      "another."), ""]
    out += ["## Files of part two", "",
            _bullet("`probes.jsonl`: the lines with `\"part\": \"recall\"`, "
                    "one per probe, treatment and repeat, with the answer, "
                    "the verdict, tokens, seconds and cost."),
            _bullet("`recall.json`: the numbers of this part."),
            _bullet("`inputs/recall.json`: the repeats, the prices and the "
                    "model the run was started with."), ""]
    return "\n".join(out)
