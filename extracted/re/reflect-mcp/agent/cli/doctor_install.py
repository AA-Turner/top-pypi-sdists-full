# @scry.entry
# id: code.doctor-install~a9164943
# kind: code
# status: active
# weight: 0.5
# tags: ["scope:cli", "cli", "topic:doctor", "doctor", "topic:install-id",
#        "install-id"]
# summary: >
#   The `install-id` row of `reflect doctor`: PASS with the id, WARN when
#   there is none or the hostname changed, FAIL on a machine mismatch or a
#   file that cannot be read. Also: doctor install, machine id mismatch.
# rationale: >
#   A held instance starts no wake, so doctor has to say why.
# applies: >
#   reading or changing the install-id doctor row
# seeded_questions:
#   - "What does the install-id doctor row mean?"
# @scry.entry.end
"""The `install-id` row of `reflect doctor` (code.install-id~15d352f6)."""
from __future__ import annotations

from pathlib import Path

from agent.lib import install_id as iid
from agent.runtime.lib import install_hold


def _row(status: str, message: str) -> dict:
    return {"check": "install-id", "status": status, "message": message}


def check_install(instance: Path) -> dict:
    st = iid.state(instance)
    if st.status == iid.NONE:
        return _row("WARN", "no install id; run `reflect install init`")
    if st.status == iid.UNKNOWN:
        return _row("FAIL", f"cannot compare machine ids (no wake is held): {st.detail}")
    if st.status == iid.MISMATCH:
        n = (install_hold.read_hold(instance) or {}).get("question")
        asked = f", question {n} asks which" if n else ""
        return _row(
            "FAIL",
            f"{st.install_id} was claimed by machine {st.claimed_by}, this is "
            f"{st.machine}: no wake starts{asked}; run `reflect install claim "
            "--move` or `--fork`",
        )
    was = iid.renamed_from()
    if was:
        return _row("WARN", f"{st.install_id}: the hostname was {was} when this machine "
                            "got its id; if this is a copy of that machine, run "
                            "`reflect install claim --fork`, else `claim --move`")
    return _row("PASS", f"{st.install_id}, claimed by this machine ({st.machine})")
