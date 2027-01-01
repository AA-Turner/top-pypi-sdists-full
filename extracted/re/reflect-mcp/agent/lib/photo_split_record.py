# <!-- @scry.entry
# id: code.photo-split-record~594148a6
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:photo-split", "photo-split", "topic:event-log", "event-log",
#        "drop-0269", "scope:agent-lib", "agent-lib", "kind:code", "code",
#        "events-jsonl", "state-yaml", "naming", "idempotency"]
# summary: >
#   Naming, record and run loop of the drop-0269 photo splitter (design
#   sections 6-7, unit U1). Flat output names: source path relative to
#   the drop without extension, runs of spaces/-/:/slash collapsed to
#   one _, then _<n>.jpg in reading order; collisions append _2, _3
#   after the n suffix and log a collision event; PNG flattened onto
#   white, JPEG q92, atomic tmp+rename writes. events.jsonl is the
#   append-only record (run_started, image_seen, vision_called,
#   split_decided, crop_written, orientation_decided, flagged,
#   crop_removed, skipped_non_image, collision, run_finished);
#   state.yaml is rebuilt by folding the log; a sha256 whose crop set
#   is covered by a later run_finished is skipped on rerun, a partial
#   image is reprocessed, and with the vision model on, so is one whose
#   call was skipped or failed. Orientation and the model are passed in
#   (U2). The drop is opened read-only. Also: flat
#   naming, collision suffix, events.jsonl fold, state.yaml projection,
#   rerun skip, resumable batch, non-image skip, drop untouched.
# rationale: >
#   The originator asked for a yaml that tracks what was processed, or
#   an events.jsonl with the yaml as projection; the event-log pattern
#   makes the log the record and the yaml a fold of it.
# applies: >
#   running the drop-0269 splitter, naming split outputs, recording a
#   batch image job, resuming a crashed split run, folding state.yaml
#   from events.jsonl
# seeded_questions:
#   - "How are drop-0269 split photos named?"
#   - "How does the splitter skip already-processed images on rerun?"
#   - "events.jsonl state.yaml fold photo split"
#   - "what happens when two sources normalize to the same name"
# implements:
#   - "design.drop-0269-photo-split~1f470546#6"
#   - "design.drop-0269-photo-split~1f470546#7"
# depends_on:
#   - "code.photo-split-core~4e383660"
#   - "design.event-log-in-scry~171ba0ab"
# @scry.entry.end -->
"""Naming, events.jsonl record, state.yaml fold and the run loop.

Usage: run(drop_dir, out_dir, records_dir, decide=..., client=...).
The drop is read-only; every write goes to out_dir or records_dir.
"""
import hashlib
import json
import os
import re
import time
from collections import Counter
from pathlib import Path

import yaml
from PIL import Image

from agent.lib import photo_split_bed as bed
from agent.lib import photo_split_core as core
from agent.lib import photo_split_orient as orientation
from agent.lib import photo_split_vision as vision_mod
from agent.lib import spend_guard

ODD_SHAPE = 2.2  # no print is this long for its width
RETRY_FLAGS = {"vision_skipped", "vision_failed"}
IMAGE_EXTS = {".jpg", ".jpeg", ".png"}
_COLLAPSE = re.compile(r"[ \-:/\\]+")


def normalize_stem(relpath):
    """Source path without extension, runs of spaces/-/:/slash -> _."""
    return _COLLAPSE.sub("_", os.path.splitext(relpath)[0])


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


class EventLog:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.events = []
        if self.path.exists():
            with open(self.path) as f:
                self.events = [json.loads(line) for line in f if line.strip()]

    def append(self, type, **fields):
        ev = {"type": type, "at": time.time(), **fields}
        with open(self.path, "a") as f:
            f.write(json.dumps(ev) + "\n")
        self.events.append(ev)
        return ev


def completed_shas(events, retry_vision=False):
    """shas whose crop_written set is covered by a later run_finished.
    With retry_vision, a sha whose vision call was skipped or failed is
    not done."""
    n_by_sha, crops_by_sha = {}, {}
    unsent = set()
    last_finished = 0.0
    for ev in events:
        t = ev["type"]
        if t == "image_seen" and not ev.get("skipped"):
            unsent.discard(ev["sha256"])
        if t == "flagged" and ev["reason"] in RETRY_FLAGS:
            unsent.add(ev.get("sha256"))
        if t == "image_seen":
            n_by_sha.setdefault(ev["sha256"], 0)
            crops_by_sha.setdefault(ev["sha256"], [0, 0.0])
        elif t == "split_decided":
            n_by_sha[ev["sha256"]] = ev["n"]
            crops_by_sha[ev["sha256"]] = [0, 0.0]
        elif t == "crop_written":
            c = crops_by_sha.setdefault(ev["sha256"], [0, 0.0])
            c[0] += 1
            c[1] = max(c[1], ev["at"])
        elif t == "run_finished":
            last_finished = max(last_finished, ev["at"])
    done = set()
    for sha, (count, last_at) in crops_by_sha.items():
        n = n_by_sha.get(sha, 0)
        if n > 0 and count >= n and last_finished >= last_at:
            done.add(sha)
    return done - unsent if retry_vision else done


def fold_state(events):
    """state.yaml projection: per source path status, n, crops, flags."""
    sources = {}
    runs = 0
    for ev in events:
        t = ev["type"]
        if t == "run_finished":
            runs += 1
        elif t == "image_seen":
            s = sources.setdefault(ev["path"], {})
            s.update(sha256=ev["sha256"], size=ev.get("size"))
            if not ev.get("skipped"):
                s["seen_at"] = ev.get("at", 0)
            s.setdefault("status", "seen")
            s.setdefault("crops", [])
            s.setdefault("flags", [])
        elif t == "split_decided":
            s = sources.setdefault(ev["path"], {})
            early = [f for f in s.get("flags", [])
                     if f["crop"] is None and f.get("at", 0) >= s.get("seen_at", 0)]
            s.update(n=ev["n"], status="split", method=ev.get("method"),
                     crops=[], flags=early, orientation={})
        elif t == "crop_written":
            s = sources.setdefault(ev["path"], {})
            crops = s.setdefault("crops", [])
            if ev["out_name"] not in crops:
                crops.append(ev["out_name"])
            s["status"] = "done"
        elif t == "skipped_non_image":
            sources[ev["path"]] = {"status": "skipped_non_image",
                                   "kind": ev.get("kind")}
        elif t == "orientation_decided":
            s = sources.setdefault(ev["path"], {})
            s.setdefault("orientation", {})[ev["out_name"]] = {
                "degrees": ev["degrees"], "method": ev["method"]}
        elif t == "flagged":
            s = sources.setdefault(ev["path"], {})
            s.setdefault("flags", []).append(
                {"reason": ev["reason"], "crop": ev.get("out_name"),
                 "at": ev.get("at", 0)})
    return {"runs": runs, "sources": sources}


def render_summary(events):
    """Marked summary report text, rendered from the log (decomp)."""
    state = fold_state(events)
    src = state["sources"]
    done = [s for s in src.values() if s.get("status") == "done"]
    crops = sum(len(s.get("crops", [])) for s in done)
    non_image = sum(1 for s in src.values()
                    if s.get("status") == "skipped_non_image")
    last = next((e for e in reversed(events) if e["type"] == "run_finished"), {})
    flags = [(p, f) for p, s in src.items() for f in s.get("flags", [])]
    methods = Counter(o["method"] or "none" for s in done
                      for o in s.get("orientation", {}).values())
    turned = sum(1 for s in done for o in s.get("orientation", {}).values()
                 if o["degrees"])
    calls = [e for e in events if e["type"] == "vision_called"]
    cost = sum(e.get("cost") or 0 for e in calls)
    lines = ["# Drop 0269 photo split — summary", "",
             f"- runs recorded: {state['runs']}",
             f"- sources split: {len(done)}",
             f"- crops written: {crops}",
             f"- non-images skipped: {non_image}",
             f"- already-done skips in the last run: {last.get('skipped_done', 0)}",
             f"- vision calls: {len(calls)} (${cost:.4f})",
             f"- crops turned: {turned}",
             "- orientation decided by: "
             + (", ".join(f"{k} {v}" for k, v in sorted(methods.items())) or "nothing"),
             f"- flags: {len(flags)}"]
    lines += [f"  - {k}: {v}" for k, v in
              sorted(Counter(f["reason"] for _, f in flags).items())]
    lines.append("")
    for p, f in flags:
        lines.append(f"- flag `{f['reason']}`: {f['crop'] or p}")
    return "\n".join(lines) + "\n"


def _save_jpeg(crop, dest):
    """PNG flattened onto white; atomic tmp file + rename."""
    if crop.mode in ("RGBA", "LA", "P"):
        crop = crop.convert("RGBA")
        bg = Image.new("RGB", crop.size, (255, 255, 255))
        bg.paste(crop, mask=crop.split()[-1])
        crop = bg
    else:
        crop = crop.convert("RGB")
    tmp = str(dest) + ".tmp"
    crop.save(tmp, format="JPEG", quality=92)
    os.replace(tmp, dest)


def _detect(log, path, rel, sha, client, state):
    """Procedural split (by the scanner lid where it shows, by grey level
    otherwise), then the vision model for an uncertain scan.
    The model's boxes are used only when it sees more prints than the
    procedural pass did (a merge). `state["off"]` turns vision off once
    the spend guard refuses."""
    scan = core.analyze(path)
    found = len(scan["boxes"])
    # where the scanner lid shows, it says where the prints are; the grey
    # threshold passes are for the pages where it does not
    lid = bed.apply(scan, path)
    if lid:
        cuts = max(0, len(scan["boxes"]) - found)
    else:
        cuts = core.cut_pass(scan) + core.seam_pass(scan)
        core.trim(scan)
    reasons = vision_mod.triggers(scan)
    procedural = [[round(v) for v in b] for b in scan["boxes"]]
    photos, flags = None, []
    if reasons and client is not None:
        if state.get("off"):
            flags.append("vision_skipped")
        else:
            try:
                photos, usage = client(path, scan["size"])
                log.append("vision_called", path=rel, sha256=sha,
                           model=client.model, cost=usage.get("cost"),
                           photos=len(photos))
            except spend_guard.SpendRefused as e:
                state["off"] = True
                log.append("vision_refused", path=rel, detail=str(e))
                flags.append("vision_skipped")
            except (OSError, ValueError) as e:
                log.append("vision_error", path=rel, detail=str(e)[:300])
                flags.append("vision_failed")
    method = "procedural"
    if photos is not None and len(photos) > len(procedural):
        method = "vision"
        scan["boxes"] = [p["box"] for p in photos]
        if not lid:
            core.trim(scan)  # trim takes a pale sky for margin
    elif photos is not None and len(photos) < len(procedural):
        flags.append("vision_fewer_boxes")
    boxes = [[round(v) for v in b] for b in scan["boxes"]]
    extra = {"procedural_boxes": procedural} if method == "vision" else {}
    for reason in flags:
        log.append("flagged", path=rel, sha256=sha, reason=reason)
    log.append("split_decided", path=rel, sha256=sha, n=len(boxes),
               boxes=boxes, method=method, cuts=cuts, triggers=reasons,
               confidence=None, **extra)
    return scan


def run(drop_dir, out_dir, records_dir, limit=None, decide=None, client=None):
    """Walk the drop, split each image, record events, fold state.yaml.
    decide turns crops upright (photo_split_orient.decide); client sends
    uncertain scans to the vision model (photo_split_vision.VisionClient).
    Both are off by default. Returns the run_finished counts."""
    drop, out, records = Path(drop_dir), Path(out_dir), Path(records_dir)
    out.mkdir(parents=True, exist_ok=True)
    records.mkdir(parents=True, exist_ok=True)
    log = EventLog(records / "events.jsonl")
    done = completed_shas(log.events, retry_vision=client is not None)
    state_vision = {}
    # out_name -> source path; a reprocessed image reuses its own names
    used = {ev["out_name"]: ev["path"] for ev in log.events
            if ev["type"] == "crop_written"}
    counts = {"images": 0, "crops": 0, "skipped_done": 0,
              "skipped_non_image": 0, "collisions": 0}
    log.append("run_started", drop=str(drop))
    paths = sorted(p for p in drop.rglob("*") if p.is_file())
    if limit is not None:
        paths = paths[:limit]
    for path in paths:
        rel = path.relative_to(drop).as_posix()
        ext = path.suffix.lower()
        if ext not in IMAGE_EXTS:
            log.append("skipped_non_image", path=rel, kind=ext or "none")
            counts["skipped_non_image"] += 1
            continue
        sha = sha256_of(path)
        size = path.stat().st_size
        if sha in done:
            log.append("image_seen", path=rel, sha256=sha, size=size,
                       skipped="done")
            counts["skipped_done"] += 1
            continue
        log.append("image_seen", path=rel, sha256=sha, size=size)
        counts["images"] += 1
        previous = [n for n, src in used.items() if src == rel]
        try:
            scan = _detect(log, path, rel, sha, client, state_vision)
            exif = orientation.exif_orientation(path) if decide else 1
        except (OSError, SyntaxError) as e:  # truncated or broken image
            log.append("flagged", path=rel, sha256=sha, reason="unreadable",
                       detail=str(e)[:200])
            counts["unreadable"] = counts.get("unreadable", 0) + 1
            continue
        stem = normalize_stem(rel)
        written = set()
        for n, crop in enumerate(core.crops(path, scan), 1):
            base = f"{stem}_{n}"
            name, suffix = f"{base}.jpg", 1
            while name in used and used[name] != rel:
                suffix += 1
                name = f"{base}_{suffix}.jpg"
            if suffix > 1:
                log.append("collision", path=rel, out_name=name,
                           base_name=f"{base}.jpg")
                counts["collisions"] += 1
            used[name] = rel
            written.add(name)
            d = None
            if decide:
                d = decide(crop, exif=exif)
                crop = orientation.apply(crop, d)
            _save_jpeg(crop, out / name)
            log.append("crop_written", path=rel, sha256=sha, n=n,
                       out_name=name)
            counts["crops"] += 1
            if max(crop.size) > ODD_SHAPE * min(crop.size):
                log.append("flagged", path=rel, sha256=sha, out_name=name,
                           reason="odd_shape")  # likely a bad box
            if d is None:
                continue
            log.append("orientation_decided", path=rel, out_name=name,
                       degrees=d["degrees"], confidence=d["confidence"],
                       method=d["method"], cues=d.get("cues", {}))
            if d["flag"]:
                log.append("flagged", path=rel, sha256=sha, out_name=name,
                           reason=d["flag"])
        for name in previous:
            if name not in written:
                (out / name).unlink(missing_ok=True)
                del used[name]
                log.append("crop_removed", path=rel, out_name=name)
    log.append("run_finished", **counts)
    state = fold_state(log.events)
    with open(records / "state.yaml", "w") as f:
        yaml.safe_dump(state, f, sort_keys=True, allow_unicode=True)
    with open(records / "summary.md", "w") as f:
        f.write(render_summary(log.events))
    return counts
