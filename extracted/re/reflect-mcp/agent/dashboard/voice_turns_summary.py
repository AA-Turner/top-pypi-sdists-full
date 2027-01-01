# @scry.entry
# id: code.voice-turns-summary~2b8c2d00
# kind: code
# status: active
# weight: 0.6
# tags:
#   - "topic:voice"
#   - "voice"
#   - "topic:turn-taking"
#   - "turn-taking"
#   - "topic:instrumentation"
#   - "instrumentation"
#   - "scope:dashboard"
#   - "dashboard"
# summary: >
#   Summary script for the /voice turn-signal log (unit U0 of
#   design.voice-turn-queue~dda47cfd). Reads voice-turns*.jsonl and
#   prints, per run: sessions seen; whether vad_score arrives over WebRTC
#   (vad windows per session); reply latency percentiles from a final
#   user transcript, injection or tool return to the first mode=speaking
#   and to the first audible agent volume window; inter-sentence gap
#   percentiles inside one Overseer reply, from mode flicker and from
#   output volume; and input/output volume and VAD levels. Run:
#   uv run python -m agent.dashboard.voice_turns_summary [files...].
#   Also: voice_turns_summary, turn log summary, reply latency p50 p90
#   p99, inter-sentence gap percentile, vad_score over WebRTC, FloorTracker
#   threshold tuning, U4 numbers.
# rationale: >
#   U4 sets the FloorTracker constants (2.0 s shared silence, 6 s reply
#   pending, volume and VAD levels) from these numbers instead of guesses.
# applies: >
#   tuning FloorTracker thresholds, checking whether vad_score reaches
#   the page, reading voice-turns.jsonl, running the U0 summary
# seeded_questions:
#   - "How do I summarise the /voice turn log?"
#   - "voice reply latency inter-sentence gap percentiles"
#   - "Does vad_score arrive over WebRTC?"
# @scry.entry.end
"""Summarise /voice turn signals: gaps, reply latency, VAD and volume levels.

Usage: python -m agent.dashboard.voice_turns_summary [FILE ...]
With no FILE, reads agent/runtime/state/voice-turns*.jsonl.
"""
from __future__ import annotations

import json
import math
import sys
from collections import defaultdict
from pathlib import Path

# Levels used to call a 500 ms volume window audible. They mirror the
# FloorTracker first guesses in the design (Who is speaking).
OUT_AUDIBLE = 0.02
IN_AUDIBLE = 0.06
WINDOW_S = 0.5
MAX_GAP_S = 10.0      # longer silences inside a reply are not sentence gaps
MAX_LATENCY_S = 30.0  # no reply within this is counted as "no reply"

TRIGGERS = ("user_transcript", "inject", "tool_return")
TURN_BREAKS = ("user_transcript", "inject", "interruption", "session_end",
               "session_start")


def load(paths) -> list[dict]:
    events = []
    for p in paths:
        try:
            lines = Path(p).read_text(encoding="utf-8").splitlines()
        except OSError:
            continue
        for raw in lines:
            try:
                e = json.loads(raw)
            except ValueError:
                continue
            if isinstance(e, dict) and isinstance(e.get("t"), (int, float)):
                events.append(e)
    return events


def by_session(events) -> dict:
    out = defaultdict(list)
    for e in events:
        out[e.get("conv") or "?"].append(e)
    for evs in out.values():
        evs.sort(key=lambda e: e["t"])
    return dict(out)


def pct(values, p) -> float | None:
    """Nearest-rank percentile."""
    if not values:
        return None
    s = sorted(values)
    k = max(1, math.ceil(p / 100 * len(s)))
    return s[k - 1]


def _out_audible(e) -> bool:
    return e.get("kind") == "vol" and (e.get("out_max") or 0) >= OUT_AUDIBLE


def reply_latencies(evs) -> dict:
    """Seconds from each trigger to the first agent speech after it."""
    to_mode, to_audio, to_text = [], [], []
    no_reply = 0
    for i, e in enumerate(evs):
        if e.get("kind") not in TRIGGERS:
            continue
        if e.get("kind") == "user_transcript" and e.get("injected"):
            continue  # the inject event already counted this turn
        t0 = e["t"]
        got_mode = got_audio = got_text = None
        for f in evs[i + 1:]:
            dt = (f["t"] - t0) / 1000
            if dt > MAX_LATENCY_S:
                break
            k = f.get("kind")
            if k in ("user_transcript", "inject") and not f.get("injected") \
                    and got_mode is None and got_audio is None:
                break  # another turn started before any reply
            if got_mode is None and k == "mode" and f.get("mode") == "speaking":
                got_mode = dt
            if got_audio is None and _out_audible(f):
                got_audio = max(0.0, dt - WINDOW_S)  # window start
            if got_text is None and k == "agent_response":
                got_text = dt
            if None not in (got_mode, got_audio, got_text):
                break
        if got_mode is None and got_audio is None:
            no_reply += 1
        if got_mode is not None:
            to_mode.append(got_mode)
        if got_audio is not None:
            to_audio.append(got_audio)
        if got_text is not None:
            to_text.append(got_text)
    return {"to_mode": to_mode, "to_audio": to_audio, "to_text": to_text,
            "no_reply": no_reply}


def mode_gaps(evs) -> list[float]:
    """Listening spells between two speaking spells with no turn break."""
    gaps = []
    left_speaking = None
    for e in evs:
        k = e.get("kind")
        if k in TURN_BREAKS:
            left_speaking = None
        elif k == "mode":
            if e.get("mode") == "speaking":
                if left_speaking is not None:
                    g = (e["t"] - left_speaking) / 1000
                    if g <= MAX_GAP_S:
                        gaps.append(g)
                left_speaking = None
            elif e.get("mode") == "listening":
                left_speaking = e["t"]
    return gaps


def volume_gaps(evs) -> list[float]:
    """Runs of silent output windows between audible ones, inside a reply."""
    gaps = []
    run = None  # silent windows since the last audible one, None = no reply yet
    for e in evs:
        k = e.get("kind")
        if k in TURN_BREAKS:
            run = None
        elif k == "vol":
            if _out_audible(e):
                if run:
                    g = run * WINDOW_S
                    if g <= MAX_GAP_S:
                        gaps.append(g)
                run = 0
            elif run is not None:
                run += 1
    return gaps


def _fmt(values, unit="s") -> str:
    if not values:
        return "no data"
    parts = [f"p{p}={pct(values, p):.2f}{unit}" for p in (50, 90, 95, 99)]
    return f"n={len(values)} " + " ".join(parts) + f" max={max(values):.2f}{unit}"


def _levels(values) -> str:
    if not values:
        return "no data"
    parts = [f"p{p}={pct(values, p):.3f}" for p in (10, 50, 90, 99)]
    return f"n={len(values)} " + " ".join(parts)


def summarise(events) -> str:
    sessions = by_session(events)
    lines = [f"turn log: {len(events)} events, {len(sessions)} session(s)"]
    if not events:
        return lines[0]
    to_mode, to_audio, to_text, mgaps, vgaps = [], [], [], [], []
    no_reply = 0
    vad_sessions = 0
    vad_windows = 0
    vad_max, in_max, out_max, in_max_music = [], [], [], []
    for evs in sessions.values():
        r = reply_latencies(evs)
        to_mode += r["to_mode"]
        to_audio += r["to_audio"]
        to_text += r["to_text"]
        no_reply += r["no_reply"]
        mgaps += mode_gaps(evs)
        vgaps += volume_gaps(evs)
        vads = [e for e in evs if e.get("kind") == "vad"]
        if vads:
            vad_sessions += 1
            vad_windows += len(vads)
        vad_max += [e["max"] for e in vads if isinstance(e.get("max"), (int, float))]
        for e in evs:
            if e.get("kind") != "vol":
                continue
            if isinstance(e.get("out_max"), (int, float)):
                out_max.append(e["out_max"])
            if isinstance(e.get("in_max"), (int, float)):
                (in_max_music if e.get("music") else in_max).append(e["in_max"])
    lines.append(
        f"vad_score over WebRTC: {'yes' if vad_sessions else 'no'} "
        f"({vad_sessions}/{len(sessions)} sessions, {vad_windows} windows of 500 ms)")
    lines.append("reply latency (trigger -> mode speaking):  " + _fmt(to_mode))
    lines.append("reply latency (trigger -> agent audio):    " + _fmt(to_audio))
    lines.append("reply latency (trigger -> agent_response): " + _fmt(to_text))
    lines.append(f"triggers with no reply within {MAX_LATENCY_S:.0f} s: {no_reply}")
    lines.append("inter-sentence gap (mode flicker):  " + _fmt(mgaps))
    lines.append("inter-sentence gap (output volume): " + _fmt(vgaps)
                 + f"  [500 ms resolution, audible >= {OUT_AUDIBLE}]")
    lines.append("output volume, window max:          " + _levels(out_max))
    lines.append("input volume, window max (no music): " + _levels(in_max))
    lines.append("input volume, window max (music):    " + _levels(in_max_music))
    lines.append("vad_score, window max:              " + _levels(vad_max))
    return "\n".join(lines)


def default_paths(state_dir: Path | None = None) -> list[Path]:
    if state_dir is None:
        from agent.dashboard.voice_turn_log import STATE_DIR  # noqa: PLC0415
        state_dir = STATE_DIR
    return sorted(state_dir.glob("voice-turns*.jsonl"))


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] in ("-h", "--help"):
        print(__doc__.strip())
        return 0
    paths = [Path(a) for a in argv] or default_paths()
    print(summarise(load(paths)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
