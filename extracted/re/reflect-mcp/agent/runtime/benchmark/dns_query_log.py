# <!-- @scry.entry
# id: code.benchmark-dns-query-log~22797df4
# kind: code
# status: active
# weight: 0.7
# tags:
#   - "scope:substrate"
#   - "substrate"
#   - "topic:benchmarks"
#   - "benchmarks"
#   - "topic:advanced-benchmarks"
#   - "advanced-benchmarks"
#   - "topic:dns"
#   - "dns"
#   - "dnsmasq"
#   - "benchmark-box"
# summary: >
#   Record-only DNS query log for a benchmark box (advanced benchmark
#   unit U2). setup_dns_query_log(ip) runs a script over SSH that starts
#   dnsmasq on 127.0.0.1:53 with log-queries and no cache, points
#   /etc/resolv.conf at it, and self-tests. It forwards every lookup to
#   the box's own upstream servers and blocks nothing: no proxy, no
#   iptables or nft rule. The log is /var/log/bench-dns/queries.log in
#   dnsmasq's line format; parse_query_log() turns it into DnsQuery rows
#   for gate G4. Also: DNS query log, DNS audit, dnsmasq log-queries,
#   gate G4 DNS, bench-dns-log.service, queries.log, record only DNS,
#   benchmark-web, rebuild-quillmere, lookup list.
# rationale: >
#   The originator chose a product rename over an egress allowlist as
#   the leak guard (design.advanced-benchmark-suite~c41949b3 1.2), so a
#   lookup of the real product can only be caught after the fact. Gate
#   G4 (unit U3) reads this log to find such lookups.
# applies: >
#   setting up a benchmark box for a rebuild item, reading the DNS log
#   in gate G4, copying back benchmark run files, checking whether the
#   builder looked up a real domain
# seeded_questions:
#   - "Where is the benchmark box DNS query log?"
#   - "What is the DNS query log line format?"
#   - "How does gate G4 read DNS lookups?"
#   - "dnsmasq query log benchmark box"
#   - "Does the DNS log block anything?"
# depends_on:
#   - "design.advanced-benchmark-suite~c41949b3"
# @scry.entry.end -->
"""Record-only DNS query log for a benchmark box.

Why dnsmasq: Ubuntu 22.04's systemd-resolved (systemd 249) has no query
log short of debug logging into the journal, and `resolvectl monitor`
arrived in systemd 252. dnsmasq's ``log-queries`` writes one line per
lookup to a file, which copy-back can fetch with rsync.

How: dnsmasq (package dnsmasq-base, in the benchmark-web image; installed
here if missing) listens on 127.0.0.1:53 only, forwards everything to the
upstream servers systemd-resolved was using (captured once into
/etc/bench-dns/upstream.conf), keeps no cache so every lookup is
forwarded, and logs each query. /etc/resolv.conf is pointed at it.
systemd-resolved is left running and unchanged, so nothing that talks to
127.0.0.53 directly is broken; such lookups are not logged (see GAPS).

Log file: ``LOG_PATH`` = /var/log/bench-dns/queries.log. Each lookup is
one line in dnsmasq's format (box clock, UTC on DigitalOcean; no year):

    Dec 19 01:02:03 dnsmasq[1234]: query[A] example.com from 127.0.0.1

The same file also holds ``forwarded ...`` and ``reply ...`` lines;
only ``query[...]`` lines are lookups. ``parse_query_log`` returns them
as ``DnsQuery(ts, qtype, name, client)`` with the year filled in.

Blocks nothing: no forward proxy, no iptables or nftables rule, no
filter option in the dnsmasq config (design 1.2, 9).

GAPS (check on the first real box): a program that queries
127.0.0.53 or resolved over D-Bus (nss-resolve) bypasses the log; the
setup script prints a warning when /etc/nsswitch.conf routes hosts
through ``resolve``.
"""

from __future__ import annotations

import re
import shlex
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Callable

LOG_DIR = "/var/log/bench-dns"
LOG_PATH = f"{LOG_DIR}/queries.log"
CONF_DIR = "/etc/bench-dns"
CONF_PATH = f"{CONF_DIR}/dnsmasq.conf"
UPSTREAM_PATH = f"{CONF_DIR}/upstream.conf"
UNIT_NAME = "bench-dns-log.service"
SELFTEST_NAME = "bench-dns-selftest.invalid"
SETUP_TIMEOUT_S = 300


def dnsmasq_conf(*, log_path: str = LOG_PATH, upstream_file: str = UPSTREAM_PATH,
                 listen: str = "127.0.0.1", port: int = 53) -> str:
    """The dnsmasq config: forward everything, cache nothing, log every query."""
    return (
        f"listen-address={listen}\n"
        "bind-interfaces\n"
        f"port={port}\n"
        f"resolv-file={upstream_file}\n"
        "cache-size=0\n"
        "log-queries\n"
        f"log-facility={log_path}\n"
        "user=root\n"
        "group=root\n"
    )


def unit_text() -> str:
    return (
        "[Unit]\n"
        "Description=Benchmark DNS query log (dnsmasq, record only)\n"
        "After=network-online.target\n"
        "[Service]\n"
        f"ExecStart=/usr/sbin/dnsmasq --keep-in-foreground --conf-file={CONF_PATH}\n"
        "Restart=always\n"
        "[Install]\n"
        "WantedBy=multi-user.target\n"
    )


def setup_script() -> str:
    """Shell script run as root on the box. Idempotent; exits non-zero if
    the self-test lookup is not logged."""
    return f"""set -eu
mkdir -p {LOG_DIR} {CONF_DIR}
if ! command -v dnsmasq >/dev/null 2>&1; then
  apt-get update -q && apt-get install -y --no-install-recommends dnsmasq-base
fi
if [ ! -s {UPSTREAM_PATH} ]; then
  grep -E '^nameserver ' /run/systemd/resolve/resolv.conf | grep -v -E ' 127[.]' > {UPSTREAM_PATH} || true
fi
if [ ! -s {UPSTREAM_PATH} ]; then
  echo 'bench-dns-log: no upstream nameserver found' >&2; exit 1
fi
cat > {CONF_PATH} <<'BENCH_CONF'
{dnsmasq_conf()}BENCH_CONF
cat > /etc/systemd/system/{UNIT_NAME} <<'BENCH_UNIT'
{unit_text()}BENCH_UNIT
systemctl daemon-reload
systemctl enable {UNIT_NAME}
systemctl restart {UNIT_NAME}
sleep 1
printf 'nameserver 127.0.0.1\\noptions edns0 trust-ad\\n' > {CONF_DIR}/resolv.conf
ln -sf {CONF_DIR}/resolv.conf /etc/resolv.conf
if grep -E '^hosts:.*resolve' /etc/nsswitch.conf >/dev/null 2>&1; then
  echo 'bench-dns-log: warning: nsswitch routes hosts through resolve; those lookups bypass the log' >&2
fi
getent hosts {SELFTEST_NAME} >/dev/null 2>&1 || true
sleep 1
grep -q 'query\\[[^]]*\\] {SELFTEST_NAME} ' {LOG_PATH} || {{ echo 'bench-dns-log: self-test lookup not logged' >&2; exit 1; }}
echo 'bench-dns-log: ok'
"""


def setup_dns_query_log(ip: str, *, _ssh_fn: "Callable[[str, str, int], str] | None" = None) -> str:
    """Start the DNS query log on the box at ip. Call during setup, before
    the builder's directive is dispatched. Returns the script's stdout."""
    if _ssh_fn is None:
        from agent.runtime.benchmark.bmk6_provisioner import _ssh_run as _ssh_fn
    return _ssh_fn(ip, "bash -c " + shlex.quote(setup_script()), SETUP_TIMEOUT_S)


@dataclass(frozen=True)
class DnsQuery:
    ts: datetime      # UTC
    qtype: str        # A, AAAA, HTTPS, type=65, ...
    name: str
    client: str


_MONTHS = {m: i for i, m in enumerate(
    ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"], 1)}
_QUERY_RE = re.compile(
    r"^(?P<mon>[A-Z][a-z]{2}) +(?P<day>\d{1,2}) (?P<hms>\d\d:\d\d:\d\d) dnsmasq\[\d+\]: "
    r"query\[(?P<qtype>[^\]]+)\] (?P<name>\S+) from (?P<client>\S+)\s*$")


def parse_query_log(text: str, start: datetime) -> list[DnsQuery]:
    """The lookups in a queries.log. ``start`` is the run's start (UTC); it
    gives the year, and a month before start's month is taken as next year."""
    out: list[DnsQuery] = []
    for line in text.splitlines():
        m = _QUERY_RE.match(line)
        if not m:
            continue
        mon = _MONTHS[m["mon"]]
        year = start.year + (1 if mon < start.month else 0)
        h, mi, s = (int(x) for x in m["hms"].split(":"))
        ts = datetime(year, mon, int(m["day"]), h, mi, s, tzinfo=timezone.utc)
        out.append(DnsQuery(ts, m["qtype"], m["name"].rstrip(".").lower(), m["client"]))
    return out
