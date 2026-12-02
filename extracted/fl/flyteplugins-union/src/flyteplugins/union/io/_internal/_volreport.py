"""In-task performance report for a mounted :class:`Volume`.

A volume's throughput is invisible from the outside: the interesting counters
live in the mount's ``.stats`` and disappear with the mount. This samples them
while the volume is mounted and renders a Flyte report tab at each seal point
(commit / fork / finalize), so a run carries its own I/O story.

Deliberately cheap and best-effort. Sampling is a small read of a virtual file
on a thread; rendering is inline SVG with no external assets. Nothing here may
fail a mount, a write, or a commit — every entry point swallows its errors and
degrades to "no report".
"""

from __future__ import annotations

import itertools
import logging
import os
import threading
import time
from typing import Callable, Dict, List, Optional, Tuple

_logger = logging.getLogger(__name__)

# Counters worth charting, mapped to (label, unit). JuiceFS exposes far more;
# these are the ones that answer "was my volume fast, and if not, where did the
# time go". Missing counters are skipped rather than erroring — the set varies
# by build, metadata engine, and whether passthrough/writeback are engaged.
_SERIES: Dict[str, Tuple[str, str]] = {
    "juicefs_fuse_written_size_bytes": ("FUSE writes", "B/s"),
    "juicefs_fuse_read_size_bytes": ("FUSE reads", "B/s"),
    "juicefs_object_request_data_bytes_PUT": ("Object PUT", "B/s"),
    "juicefs_object_request_data_bytes_GET": ("Object GET", "B/s"),
    "juicefs_blockcache_write_bytes": ("Cache writes", "B/s"),
    "juicefs_blockcache_read_bytes": ("Cache reads", "B/s"),
}

# Gauges are reported as-is rather than differenced.
_GAUGES: Dict[str, str] = {
    "juicefs_staging_blocks": "Writeback blocks staged",
    "juicefs_passthrough_staging_blocks": "Passthrough blocks pending reconcile",
}

_SAMPLE_INTERVAL = 2.0
# The broker samples channel health every 5s; asking more often just repeats
# the same answer. This probe never touches the mount, so it keeps running
# when the mount itself has stopped answering — which is the case it exists for.
_HEALTH_INTERVAL = 10.0
# A channel whose queued requests have not moved for this long is wedged, not
# slow (the broker logs at the same threshold). While that holds, the report
# re-publishes itself so the verdict is visible without waiting for a seal
# point the task may never reach.
_STUCK_AFTER = 60.0
_WEDGED_FLUSH_INTERVAL = 60.0
# Bound the retained series so a long-lived mount cannot grow without limit;
# at 2s cadence this is ~1 hour, after which we thin by dropping every other
# sample (halving resolution, keeping the full time span).
_MAX_SAMPLES = 1800


def _parse_stats(text: str) -> Dict[str, float]:
    """Parse ``.stats`` (whitespace-separated ``name value`` lines).

    Label sets are flattened into the name (``foo{method="PUT"}`` becomes
    ``foo_PUT``) so callers can use plain string keys.
    """
    out: Dict[str, float] = {}
    for line in text.splitlines():
        parts = line.split()
        if len(parts) < 2:
            continue
        name, raw = parts[0], parts[-1]
        if "{" in name:
            base, _, labels = name.partition("{")
            vals = [v.split('"')[1] for v in labels.rstrip("}").split(",") if '"' in v]
            name = "_".join([base, *vals])
        try:
            out[name] = float(raw)
        except ValueError:
            continue
    return out


class VolumeReporter:
    """Samples a live mount's ``.stats`` and renders a Flyte report tab."""

    def __init__(
        self,
        mount_path: str,
        volume_name: str,
        tab: str = "Volume",
        health_probe: Optional[Callable[[], Optional[list]]] = None,
    ):
        self.mount_path = mount_path
        self.volume_name = volume_name
        self.tab = tab
        self._samples: List[Tuple[float, Dict[str, float]]] = []
        self._events: List[Tuple[float, str]] = []
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()
        self._t0 = time.monotonic()
        # Health, from the broker's point of view (see _HEALTH_INTERVAL).
        self._health_probe = health_probe
        self._health_thread: Optional[threading.Thread] = None
        self._health: Optional[list] = None  # latest reply, None = never answered
        self._health_at: Optional[float] = None  # when it last answered
        self._health_asked: bool = False  # probe has been tried at least once
        self._last_wedged_flush: Optional[float] = None  # None = a wedge has never been published

    # ---- lifecycle ---------------------------------------------------------

    def start(self) -> None:
        if self._thread is not None:
            return
        self._thread = threading.Thread(target=self._run, name="uvol-report", daemon=True)
        self._thread.start()
        if self._health_probe is not None:
            # Its own thread: the .stats sampler blocks forever on a wedged
            # mount, and that is precisely when the health probe must keep going.
            self._health_thread = threading.Thread(target=self._run_health, name="uvol-report-health", daemon=True)
            self._health_thread.start()

    def stop(self) -> None:
        self._stop.set()
        for t in (self._thread, self._health_thread):
            if t is not None:
                t.join(timeout=5)
        self._thread = None
        self._health_thread = None

    def mark(self, label: str) -> None:
        """Record a named moment (commit, fork, finalize) for the timeline."""
        with self._lock:
            self._events.append((time.monotonic() - self._t0, label))

    def _run(self) -> None:
        while not self._stop.wait(_SAMPLE_INTERVAL):
            self._sample()

    def _run_health(self) -> None:
        while not self._stop.wait(_HEALTH_INTERVAL):
            self._sample_health()

    def _sample_health(self) -> None:
        probe = self._health_probe
        if probe is None:
            return
        try:
            reply = probe()
        except Exception as e:
            _logger.debug("[Volume.report] health probe failed: %s", e)
            reply = None
        now = time.monotonic() - self._t0
        with self._lock:
            self._health_asked = True
            if reply is not None:
                self._health = reply
                self._health_at = now
            wedged = self._is_wedged_locked()
            due = wedged and (
                self._last_wedged_flush is None or (now - self._last_wedged_flush) >= _WEDGED_FLUSH_INTERVAL
            )
            if due:
                self._last_wedged_flush = now
        if due:
            self.flush()

    def _is_wedged_locked(self) -> bool:
        return any(
            c.get("known") and float(c.get("stuck_seconds", 0) or 0) >= _STUCK_AFTER
            for c in (self._health or [])
            if isinstance(c, dict)
        )

    def _sample(self) -> None:
        try:
            with open(os.path.join(self.mount_path, ".stats")) as f:
                stats = _parse_stats(f.read())
        except OSError:
            # Mount gone or wedged: stop sampling rather than spin on errors.
            self._stop.set()
            return
        with self._lock:
            self._samples.append((time.monotonic() - self._t0, stats))
            if len(self._samples) > _MAX_SAMPLES:
                # Thin rather than truncate: keep the whole time span at half
                # resolution, so a long run's early behaviour stays visible.
                self._samples = self._samples[::2]

    # ---- rendering ---------------------------------------------------------

    def _rates(self, key: str) -> List[Tuple[float, float]]:
        """Per-second rate series for a monotonic counter."""
        pts: List[Tuple[float, float]] = []
        with self._lock:
            samples = list(self._samples)
        for (t0, a), (t1, b) in itertools.pairwise(samples):
            dt = t1 - t0
            if dt <= 0 or key not in a or key not in b:
                continue
            delta = b[key] - a[key]
            if delta < 0:  # counter reset (remount): start a new segment
                continue
            pts.append((t1, delta / dt))
        return pts

    def render(self) -> str:
        """The report as one self-contained HTML fragment, styled for light and dark."""
        return f'{_STYLE}<div class="uvr">{self._render_body()}</div>'

    def _render_body(self) -> str:
        with self._lock:
            n = len(self._samples)
            events = list(self._events)
            latest = self._samples[-1][1] if self._samples else {}
        if n < 2:
            return (
                f"<p><b>Volume {_esc(self.volume_name)}</b>: not enough samples yet "
                f"({n} collected). The mount was short-lived or <code>.stats</code> was unreadable.</p>"
            )

        charts = []
        for key, (label, unit) in _SERIES.items():
            pts = self._rates(key)
            if any(v > 0 for _, v in pts):
                charts.append(_svg_chart(label, unit, pts, events))
        if not charts:
            charts.append("<p>No non-zero throughput counters were observed.</p>")

        gauges = [
            f"<tr><td>{_esc(label)}</td><td class='uvr-num'>{latest[key]:,.0f}</td></tr>"
            for key, label in _GAUGES.items()
            if key in latest
        ]
        gauge_html = f"<table>{''.join(gauges)}</table>" if gauges else ""

        return (
            f"<h3>Volume {_esc(self.volume_name)}</h3>"
            f"{self._render_health()}"
            f"<p class='uvr-muted'>{n} samples over {self._samples[-1][0]:.0f}s at {_SAMPLE_INTERVAL:g}s cadence.</p>"
            f"{gauge_html}{''.join(charts)}"
        )

    def verdict(self) -> Tuple[str, str]:
        """``(state, reason)`` for the health line: ``healthy`` / ``wedged`` /
        ``unknown``. Wedged means the broker sees queued requests that have not
        moved for ``_STUCK_AFTER`` seconds — nothing in the pod will recover
        that on its own."""
        with self._lock:
            health = list(self._health) if self._health is not None else None
            asked = self._health_asked
            stats_age = (time.monotonic() - self._t0) - self._samples[-1][0] if self._samples else None
        if health is None:
            if not asked:
                return "unknown", "no health probe yet"
            return "unknown", "the broker did not answer the health query (predates it, or unreachable)"
        known = [c for c in health if isinstance(c, dict) and c.get("known")]
        stuck = [c for c in known if float(c.get("stuck_seconds", 0) or 0) >= _STUCK_AFTER]
        if stuck:
            c = max(stuck, key=lambda c: float(c.get("stuck_seconds", 0) or 0))
            return "wedged", (
                f"{int(c.get('waiting', 0))} requests waiting on channel {c.get('channel')} unchanged for "
                f"{float(c.get('stuck_seconds', 0)):.0f}s, {int(c.get('sessions', 0))} client session(s); "
                "nothing in the pod will recover this, so abort the channel or delete the pod"
            )
        if not known:
            return "unknown", "the broker has no FUSE connection for this volume's channels"
        parts = [f"{c.get('channel')}: {int(c.get('waiting', 0))} waiting" for c in known]
        if stats_age is not None and stats_age > 3 * _SAMPLE_INTERVAL:
            parts.append(f".stats last answered {stats_age:.0f}s ago")
        return "healthy", "; ".join(parts)

    def _render_health(self) -> str:
        if self._health_probe is None:
            return ""
        state, reason = self.verdict()
        return (
            f'<p><b class="uvr-{_esc(state)}">{_esc(state.upper())}</b>: {_esc(reason)}'
            " <small class='uvr-muted'>(from the node's mount broker, not from the mount itself)</small></p>"
        )

    def flush(self) -> None:
        """Render into the report tab. Never raises."""
        try:
            from flyte import report

            tab = report.get_tab(self.tab)
            tab.replace(self.render())
            report.flush()
        except Exception as e:
            _logger.debug("[Volume.report] skipped: %s", e)


# Inline, because the console shows the report in an iframe that adds no
# styles of its own, and the report may load nothing external. Every report
# tab shares one document, and the Flyte report around this one hard-codes
# light colors, so nothing here touches :root or the page. The .uvr block sets
# its own background and text color, with a value for each of the light and
# dark themes, and the charts draw in currentColor so they follow the text.
_STYLE = """<style>
.uvr {
  --uvr-bg: #ffffff; --uvr-fg: #1f2328; --uvr-muted: #59636e; --uvr-border: #d1d9e0; --uvr-stripe: #f6f8fa;
  --uvr-ok: #1a7f37; --uvr-bad: #cf222e; --uvr-unknown: #59636e;
  color-scheme: light;
  background: var(--uvr-bg);
  color: var(--uvr-fg);
  padding: 12px;
  border-radius: 6px;
  font: 13px/1.5 system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
}
@media (prefers-color-scheme: dark) {
  .uvr {
    --uvr-bg: #0d1117; --uvr-fg: #e6edf3; --uvr-muted: #9198a1; --uvr-border: #3d444d; --uvr-stripe: #151b23;
    --uvr-ok: #3fb950; --uvr-bad: #f85149; --uvr-unknown: #9198a1;
    color-scheme: dark;
  }
}
.uvr h3 { margin: 0 0 8px; font-size: 15px; font-weight: 600; }
.uvr p { margin: 6px 0; }
.uvr code { font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size: 12px; }
.uvr table { border-collapse: collapse; margin: 8px 0; }
.uvr td, .uvr th { padding: 4px 12px 4px 0; border-bottom: 1px solid var(--uvr-border); text-align: left; }
.uvr tr:nth-child(even) td { background: var(--uvr-stripe); }
.uvr .uvr-num { text-align: right; font-variant-numeric: tabular-nums; font-weight: 600; }
.uvr .uvr-muted { color: var(--uvr-muted); }
.uvr .uvr-healthy { color: var(--uvr-ok); }
.uvr .uvr-wedged { color: var(--uvr-bad); }
.uvr .uvr-unknown { color: var(--uvr-unknown); }
.uvr figcaption { color: var(--uvr-muted); }
</style>"""


def _esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _human(v: float) -> str:
    for unit in ("B", "KiB", "MiB", "GiB"):
        if abs(v) < 1024 or unit == "GiB":
            return f"{v:,.1f} {unit}"
        v /= 1024
    return f"{v:,.1f}"


def _svg_chart(label: str, unit: str, pts: List[Tuple[float, float]], events: List[Tuple[float, str]]) -> str:
    """A dependency-free inline SVG line chart.

    Inline rather than a JS charting library: report HTML is embedded in the
    Flyte UI, where external assets may be blocked and would be a needless
    dependency for a handful of series.
    """
    if not pts:
        return ""
    w, h, pad = 720, 180, 34
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    x0, x1 = min(xs), max(xs)
    peak = max(ys) or 1.0
    span = (x1 - x0) or 1.0

    def sx(x: float) -> float:
        return pad + (x - x0) / span * (w - 2 * pad)

    def sy(y: float) -> float:
        return h - pad - (y / peak) * (h - 2 * pad)

    poly = " ".join(f"{sx(x):.1f},{sy(y):.1f}" for x, y in pts)
    marks = "".join(
        f'<line x1="{sx(t):.1f}" y1="{pad}" x2="{sx(t):.1f}" y2="{h - pad}" '
        f'stroke="currentColor" stroke-dasharray="3 3" opacity="0.45"/>'
        f'<text x="{sx(t) + 3:.1f}" y="{pad + 10}" font-size="9" fill="currentColor" opacity="0.7">{_esc(name)}</text>'
        for t, name in events
        if x0 <= t <= x1
    )
    mean = sum(ys) / len(ys)
    return (
        f'<figure style="margin:12px 0">'
        f"<figcaption><b>{_esc(label)}</b>: peak {_human(peak)}/s, mean {_human(mean)}/s</figcaption>"
        f'<svg viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="{_esc(label)} over time">'
        f'<line x1="{pad}" y1="{h - pad}" x2="{w - pad}" y2="{h - pad}" stroke="currentColor" opacity="0.35"/>'
        f'<line x1="{pad}" y1="{pad}" x2="{pad}" y2="{h - pad}" stroke="currentColor" opacity="0.35"/>'
        f'<polyline fill="none" stroke="currentColor" stroke-width="1.6" points="{poly}"/>'
        f"{marks}"
        f'<text x="{pad}" y="{pad - 6}" font-size="10" fill="currentColor" opacity="0.7">{_human(peak)}/s</text>'
        f'<text x="{w - pad}" y="{h - pad + 14}" font-size="10" text-anchor="end" '
        f'fill="currentColor" opacity="0.7">{x1 - x0:.0f}s</text>'
        f"</svg></figure>"
    )
