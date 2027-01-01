# @scry.entry
# id: code.question-importer~1b00011b
# kind: code
# status: active
# weight: 0.7
# tags: ["scope:lib", "lib", "topic:question-registry", "question-registry",
#        "topic:import", "import", "B4", "legacy-questions", "counter-seed"]
# summary: >
#   Unit B4 of the question registry: one-time, re-runnable import of the
#   open legacy questions (the voice ask Pinned list, from PENDING blocks
#   in ask-ledger.jsonl, and blocked followups' waiting_on_questions) into
#   agent/questions.jsonl. Merges one question posted many times, splits a
#   number that held two questions, re-keys letters that collided, seeds
#   the counter at highest seen plus 50 with a withdrawn placeholder, and
#   returns a report. --dry-run runs the same import on a copy. Also:
#   reflect question import, legacy question import, counter seed,
#   waiting_on_questions, (text not recovered), re-key collisions, 481
#   482 two meanings, question registry migration.
# rationale: >
#   Before the registry, questions were numbered by hand and collided; the
#   originator's "what's question 599?" needs old questions in the log.
# applies: >
#   running the legacy question import, changing how legacy numbers or
#   letters are merged or re-keyed, seeding the question counter
# seeded_questions:
#   - "How do legacy questions get into the registry?"
#   - "What happens to a number that held two questions?"
#   - "How is the question counter seeded?"
# implements:
#   - "design.question-registry~9b310be9"
# @scry.entry.end
"""Import the open legacy questions into the registry, once."""
from __future__ import annotations

import calendar
import shutil
import tempfile
import time
from pathlib import Path

from agent.lib import question_import_parse as P
from agent.lib import questions as Q

NOT_RECOVERED = "(text not recovered)"
SEED_GAP = 50
SEED_SOURCE = "counter seed"
MAX_AGE_HOURS = 24.0           # the Pinned list's window (PIN_MAX_AGE_S)


def _age_s(iso: str, now: float):
    try:
        return now - calendar.timegm(time.strptime(iso, "%Y-%m-%dT%H:%M:%SZ"))
    except (TypeError, ValueError):
        return None


def _followups(tracks_dir: Path | None, root) -> list[dict]:
    """Blocked followups that name questions: ``{name, track, numbers}``."""
    from agent.cli.ops import followup as F  # noqa: PLC0415
    td = tracks_dir if tracks_dir is not None else Q._tracks_dir(root)
    out = []
    for track, _inst, d in F._blocked_holders(td):
        for p in F._list_md(d):
            try:
                hdr, _ = F._parse_yaml_fm(p.read_text(errors="replace"))
            except OSError:
                continue
            nums = F.question_numbers(hdr.get(F.QUESTIONS_KEY))
            if nums:
                out.append({"name": p.name, "track": track, "numbers": nums})
    return sorted(out, key=lambda r: (r["name"], r["track"]))


def _poser(ask_id: str) -> dict:
    return {"kind": "ask", "ask_id": ask_id, "imported": "B4"}


def _item(n, seg, *, ask_id, at, refs, keys: bool, legacy_n) -> dict:
    opts = [{"label": o["label"], **({"key": o["key"]} if keys else {})}
            for o in seg["options"]]
    it = {"q": seg["q"], "context": seg.get("context") or "",
          "options": opts, "rec": seg.get("rec"), "refs": refs,
          "legacy": {"number": legacy_n,
                     "source": f"ask {ask_id} posed {at}"},
          "by": _poser(ask_id)}
    if n is not None:
        it["n"] = n
    return it


def _plan(entries, views, followups, now, max_age_hours) -> dict:
    by_n = {v["n"]: v for v in views}
    legacy_idx: dict[int, list[dict]] = {}
    for v in views:
        ln = (v.get("legacy") or {}).get("number")
        if ln is not None:
            legacy_idx.setdefault(int(ln), []).append(v)
    live: dict[int, list[dict]] = {}
    skipped = {"resolved": 0, "stale": 0}
    for e in entries:
        age = _age_s(e["last_at"], now)
        if e["state"] != "open":
            skipped["resolved"] += 1
        elif max_age_hours is not None and (
                age is None or age > max_age_hours * 3600):
            skipped["stale"] += 1
        else:
            live.setdefault(e["n"], []).append(e)
    held = {o["key"] for v in views if v["state"] == "open"
            for o in v["options"]}
    kept, split, placeholders = [], [], []
    rekeyed, registered, merged = [], 0, 0
    for n in sorted(live):
        todo = []
        for e in sorted(live[n], key=lambda e: e["last_at"]):
            seg = e["seg"]
            doc = by_n.get(n)
            twins = [d for d in legacy_idx.get(n, []) if P.same(d["q"], seg["q"])]
            if (doc and P.same(doc["q"], seg["q"])) or twins:
                registered += 1
            else:
                todo.append(e)
        if not todo:
            continue
        merged += sum(len(e["posts"]) - 1 for e in todo)
        clash = n in by_n or bool(legacy_idx.get(n))
        (split if len(todo) > 1 or clash else kept).extend(
            (n, e, clash) for e in todo)
    # numbers that stay, claiming their letters first
    items_fixed, items_rekey = [], []
    for n, e, _ in sorted(kept, key=lambda t: t[0]):
        ask_id, at = e["posts"][-1]
        refs = [{"kind": "ask", "id": a} for a, _t in e["posts"]]
        seg = e["seg"]
        ks = [o["key"] for o in seg["options"]]
        ok = (all(Q.is_key(k) for k in ks) and len(set(ks)) == len(ks)
              and not (set(ks) & held))
        it = _item(n, seg, ask_id=ask_id, at=at, refs=refs, keys=ok, legacy_n=n)
        it["_e"] = e
        if ok:
            held |= set(ks)
            items_fixed.append(it)
        else:
            if ks:
                rekeyed.append({"legacy": n, "n": n, "old_keys": ks})
            items_rekey.append(it)
    # followups: attach to a kept question, list the ambiguous, import the rest
    kept_n = {it["n"]: it for it in items_fixed + items_rekey}
    split_n = {n for n, _e, _c in split}
    to_check, unrecovered = [], []
    wanted: dict[int, list[str]] = {}
    for f in followups:
        for q in f["numbers"]:
            if q in kept_n:
                kept_n[q]["refs"].append({"kind": "followup", "name": f["name"]})
            elif q in split_n or (q not in by_n and len(legacy_idx.get(q, [])) > 1):
                to_check.append({"followup": f["name"], "track": f["track"],
                                 "number": q, "candidates": []})
            elif q in by_n or q in legacy_idx:
                continue                       # a registry number, already there
            else:
                wanted.setdefault(q, []).append(f["name"])
    for q in sorted(wanted):
        placeholders.append({
            "q": NOT_RECOVERED, "context": "", "options": [], "rec": None,
            "n": q, "by": {"kind": "import", "source": "followup"},
            "legacy": {"number": q, "source": "followup " + wanted[q][0]},
            "refs": [{"kind": "followup", "name": nm} for nm in wanted[q]]})
        unrecovered.append({"number": q, "followups": wanted[q],
                            "why": "no live PENDING block names it"})
    return {"fixed": items_fixed, "rekey": items_rekey, "split": split,
            "placeholders": placeholders, "rekeyed": rekeyed,
            "to_check": to_check, "unrecovered": unrecovered,
            "registered": registered, "merged": merged, "skipped": skipped}


def _execute(plan, views, seen_max, root) -> dict:
    """Mint the plan in one lock hold, then withdraw the counter seed."""
    last_n = max((v["n"] for v in views), default=0)
    seeds = [v for v in views if (v.get("legacy") or {}).get("source") == SEED_SOURCE]
    fixed_n = [it["n"] for it in plan["fixed"] + plan["rekey"]
               + plan["placeholders"]]
    highest = max([seen_max, last_n, *fixed_n])
    seed_n = None if seeds or highest + SEED_GAP <= last_n else highest + SEED_GAP
    nxt = max(last_n, seed_n or 0, *fixed_n) + 1
    split_items, renumbered = [], []
    for n, e, _clash in plan["split"]:
        ask_id, at = e["posts"][-1]
        refs = [{"kind": "ask", "id": a} for a, _t in e["posts"]]
        it = _item(nxt, e["seg"], ask_id=ask_id, at=at, refs=refs,
                   keys=False, legacy_n=n)
        split_items.append(it)
        renumbered.append({"legacy": n, "n": nxt, "q": e["seg"]["q"]})
        nxt += 1
    batch = plan["fixed"] + plan["rekey"] + plan["placeholders"]
    if seed_n is not None:
        batch.append({"q": "(counter seed)", "n": seed_n,
                      "legacy": {"number": None, "source": SEED_SOURCE},
                      "by": {"kind": "import", "source": "B4"}})
    batch += split_items
    for it in batch:
        it.pop("_e", None)
    res = Q.mint(batch, importing=True, root=root) if batch else []
    if seed_n is not None:
        Q.withdraw(seed_n, reason="moot", why=SEED_SOURCE, root=root)
    new_keys = {r["n"]: r["keys"] for r in res}
    for r in plan["rekeyed"]:
        r["new_keys"] = new_keys.get(r["n"], [])
    return {"highest": highest, "seed_n": seed_n, "renumbered": renumbered,
            "minted": len(res), "ask_minted": len(plan["fixed"] + plan["rekey"])
            + len(split_items), "new_keys": new_keys}


def _notice(renumbered: list[dict], rekeyed: list[dict]) -> str:
    parts = []
    groups: dict[int, list[int]] = {}
    for r in renumbered:
        groups.setdefault(r["legacy"], []).append(r["n"])
    by_count: dict[int, list[int]] = {}
    for legacy, ns in sorted(groups.items()):
        by_count.setdefault(len(ns), []).append(legacy)
    words = {1: "one question", 2: "two questions", 3: "three questions"}
    for count, legacy in sorted(by_count.items()):
        news = sorted(n for lg in legacy for n in groups[lg])
        ls = (", ".join(map(str, legacy[:-1])) + " and " + str(legacy[-1])
              if len(legacy) > 1 else str(legacy[0]))
        verb = "each held" if len(legacy) > 1 else "held"
        what = words.get(count, f"{count} questions")
        span = (f"{news[0]} to {news[-1]}" if len(news) > 1 else str(news[0]))
        parts.append(f"{ls} {verb} {what}; they are now {span} with new "
                     "letters; re-post.")
    if rekeyed:
        ns = ", ".join(str(r["n"]) for r in rekeyed)
        parts.append(f"The letters of {ns} collided with another question's; "
                     "they have new letters; re-post.")
    return " ".join(parts)


def run(*, root=None, ledger: Path | str | None = None,
        tracks_dir: Path | str | None = None, dry_run: bool = False,
        now: float | None = None,
        max_age_hours: float | None = MAX_AGE_HOURS) -> dict:
    """Import the open legacy questions. ``dry_run`` runs the same import
    on a copy of the registry and writes nothing. Safe to run again: what
    is in the registry is not imported twice."""
    now = time.time() if now is None else now
    main = Q.main_root(root)
    ledger = Path(ledger) if ledger else main / "agent/runtime/state/ask-ledger.jsonl"
    td = Path(tracks_dir) if tracks_dir else Q._tracks_dir(root)
    tmp = None
    reg_root = root
    if dry_run:
        tmp = Path(tempfile.mkdtemp(prefix="question-import-dry-"))
        (tmp / "agent").mkdir(parents=True)
        if Q.log_path(root).exists():
            shutil.copy(Q.log_path(root), tmp / "agent" / "questions.jsonl")
        if (main / "agent" / "secrets").is_dir():
            (tmp / "agent" / "secrets").symlink_to(main / "agent" / "secrets")
        reg_root = tmp
    try:
        folded = P.fold(P.read_rows(ledger))
        views = Q.list_questions("all", root=reg_root)["questions"]
        fups = _followups(td, root)
        seen = set(folded["seen"]) | {n for f in fups for n in f["numbers"]}
        plan = _plan(folded["entries"], views, fups, now, max_age_hours)
        out = _execute(plan, views, max(seen, default=0), reg_root)
        final = Q.list_questions("all", root=reg_root)["questions"]
    finally:
        if tmp is not None:
            shutil.rmtree(tmp, ignore_errors=True)
    for c in plan["to_check"]:
        c["candidates"] = sorted(v["n"] for v in final
                                 if (v.get("legacy") or {}).get("number")
                                 == c["number"])
    for u in plan["unrecovered"]:
        u["candidates"] = [e["seg"]["q"] for e in folded["entries"]
                           if e["n"] == u["number"]][-3:]
    ph = len(plan["placeholders"])
    return {
        "dry_run": dry_run,
        "imported": {"ask": out["ask_minted"], "followup": ph,
                     "total": out["ask_minted"] + ph},
        "merged_posts": plan["merged"],
        "already_registered": plan["registered"],
        "renumbered": out["renumbered"],
        "rekeyed": plan["rekeyed"],
        "unrecovered": plan["unrecovered"],
        "followups_to_check": plan["to_check"],
        "skipped": {**plan["skipped"], "read_backs": folded["read_backs"]},
        "highest_seen": out["highest"],
        "seed": {"n": out["seed_n"], "withdrawn": out["seed_n"] is not None},
        "notice": _notice(out["renumbered"], plan["rekeyed"]),
        "max_age_hours": max_age_hours,
    }


def render_report(rep: dict) -> str:
    """The report as plain text."""
    imp = rep["imported"]
    lines = [("DRY RUN: nothing was written." if rep["dry_run"]
              else "Imported into agent/questions.jsonl."),
             f"imported: {imp['total']} ({imp['ask']} from the ask ledger, "
             f"{imp['followup']} from blocked followups)",
             f"merged repeat posts: {rep['merged_posts']}",
             f"already in the registry: {rep['already_registered']}",
             f"renumbered (number held more than one question): "
             f"{len(rep['renumbered'])}",
             f"re-keyed (letters collided): {len(rep['rekeyed'])}",
             f"not recovered (text unknown): {len(rep['unrecovered'])}",
             "skipped: " + ", ".join(f"{k} {v}" for k, v in
                                     sorted(rep["skipped"].items())),
             f"highest number seen: {rep['highest_seen']}",
             "counter seed: " + (f"{rep['seed']['n']} (minted, withdrawn as moot)"
                                 if rep["seed"]["n"] else "none needed")]
    for r in rep["renumbered"]:
        lines.append(f"  {r['legacy']} -> {r['n']}: {r['q'][:70]}")
    for r in rep["rekeyed"]:
        lines.append(f"  {r['n']} letters {','.join(r['old_keys'])} -> "
                     f"{','.join(r.get('new_keys') or [])}")
    for u in rep["unrecovered"]:
        cand = "; ".join(c[:60] for c in u.get("candidates") or [])
        lines.append(f"  not recovered: {u['number']} ({u['why']}); "
                     f"followups {', '.join(f[:50] for f in u['followups'])}"
                     + (f"; ledger has: {cand}" if cand else ""))
    for c in rep["followups_to_check"]:
        lines.append(f"  check followup {c['followup']} ({c['track']}): waits "
                     f"on {c['number']}, now {c['candidates']}")
    if rep["notice"]:
        lines += ["", "Notice for the next session: " + rep["notice"]]
    return "\n".join(lines)
