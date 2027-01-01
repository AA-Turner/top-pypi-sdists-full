"""
What a mission's work is called, where it belongs, and how its DNA came about. One implementation for every service and
every agent: the service that creates a mission (Dhruv) calls `place` once and stores the answer with the mission's DNA;
the screens read that. Names come from the mission's own keys and the tenant's purpose registry, never from a list of
agents or kinds, so a new agent needs no rule here: it declares its purpose and its DNA.

    place(...)       purpose > kind of work > DNA, in words
    evolution(...)   a DNA's birth: declared, first of its kind, or grown from the closest one
    changes(...)     what one version of a DNA changed against the version before it

    lin:purpose:ca_gst_reconciliation_filing.awaiting_consent   the purpose itself, at the stage "awaiting consent"
    lin:ca_gst:ca_gst_reconciliation_filing:execute_…           the same purpose, from before 14 Dec 2026
    lin:fam:canceling_statement_due                             a fault: named by its family
    lin:unresolved:…                                            nothing matched it: listed apart
"""
import json
import re
from typing import Any, Dict, Iterable, List, Optional

# lin:fam:<fault family> and lin:unresolved:<signal> carry no purpose code in the third part
NO_CODE = frozenset({"fam", "unresolved"})
CAPITALS = frozenset("AI API CA CPU DB DNS DPDP GST HR HTTP HTTPS ID IT ITR JSON KYC LLM MCA OCR PII ROC SQL SSL TDS "
                     "TLS URL".split())
SPELLED = {"aiops": "AIOps", "b2b": "B2B"}
_UNRESOLVED = re.compile(r"^(?:lin:|dna:)?(?:fam:)?unresolved:")
# The title Dhruv gave a DNA it drafted until 1 Jan 2027: its classifier's guess ("Timer Queue … Sūtra Operation" on a
# tax return), never what the DNA does
_GUESSED = re.compile(r"Sūtra(?: Operation)?\s*$")


def code_in_lineage(lineage_key: Optional[str]) -> Optional[str]:
    """The code a lineage was built from, in capitals; None when it carries none."""
    parts = str(lineage_key or "").strip().split(":")
    if len(parts) < 3 or parts[0].lower() != "lin" or parts[1].lower() in NO_CODE:
        return None
    return parts[2].split(".")[0].strip().upper() or None


def words(code: Any) -> str:
    """"ca_gst_filing" -> "CA GST filing"."""
    parts = [p for p in re.split(r"[_\s]+", str(code or "")) if p]
    out = [SPELLED.get(p.lower()) or (p.upper() if p.upper() in CAPITALS else p.lower()) for p in parts]
    text = " ".join(out)
    return text[:1].upper() + text[1:]


def recognised(lineage_key: Optional[str]) -> bool:
    return bool(lineage_key) and not _UNRESOLVED.match(str(lineage_key))


def stage(lineage_key: Optional[str]) -> Optional[str]:
    """"awaiting consent" for lin:purpose:x.awaiting_consent."""
    if not code_in_lineage(lineage_key):
        return None
    _, dot, name = str(lineage_key).split(":")[2].partition(".")
    return name.replace("_", " ").strip() or None if dot else None


def purpose_of(lineage_key: Optional[str], named: Optional[str], known: Iterable[str]) -> Optional[str]:
    """The purpose a lineage is under: the one its key carries when that is a purpose, else the one its missions name."""
    code = code_in_lineage(lineage_key)
    if code and (code in known or str(lineage_key).lower().startswith("lin:purpose:")):
        return code
    return (named or "").strip().upper() or None


def kind_name(lineage_key: Optional[str], title: Optional[str] = None) -> str:
    """A lineage that is not its purpose itself, by its key: the title a model gave a fault was another name for it, and
    not always a right one (size_overflow_reached was "Database Connection Pool Overflow")."""
    key = str(lineage_key or "")
    if not key:
        return "No lineage recorded"
    if _UNRESOLVED.match(key):
        hint, _, error = _UNRESOLVED.sub("", key).partition(".")
        hint = re.sub(r"^(intent_trigger|telemetry)_", "", hint)
        return words(error.replace(".", " ") or hint) or "Not recognised"
    if key.startswith("lin:fam:"):
        family, _, split = key[len("lin:fam:"):].partition(".")
        return words(family) + (f" ({words(split).lower()})" if split else "")
    known = " ".join(str(title or "").split())
    if known and " — " not in known and not _GUESSED.search(known):
        return known
    return words(key.split(":")[2]) if code_in_lineage(key) else known or key


def variant(template_id: Optional[str]) -> Optional[str]:
    """The name a DNA was declared with ("client-gst", "company-research" for company-research.w2-gcc-a); None for one
    Dhruv drafted (numbered)."""
    parts = str(template_id or "").split(":")
    last = parts[-1].split(".")[0] if len(parts) >= 4 or (len(parts) == 3 and parts[1] not in ("fam", "unresolved")) else ""
    return last if last and not last.isdigit() else None


def dna_name(template_id: Optional[str], title: Optional[str], work: str, lineage_title: Optional[str] = None) -> str:
    """A declared DNA by its title. A drafted one (numbered) has a title of its own only if somebody gave it one."""
    if not template_id:
        return "No DNA recorded"
    title = " ".join(str(title or "").split())
    number = re.search(r":(\d+)$", template_id)
    if title and not (number and (_GUESSED.search(title) or title.startswith("Unclassified")
                                     or title == " ".join(str(lineage_title or "").split()))):
        return title
    return f"{work}, draft {number.group(1)}" if number else words((variant(template_id) or template_id).replace("-", "_"))


def place(lineage_key: Optional[str], template_id: Optional[str], dna_title: Optional[str], named: Optional[str],
          purposes: Dict[str, Dict[str, Any]], lineage_title: Optional[str] = None) -> Dict[str, Any]:
    """Where one mission belongs, in words. `purposes`: code -> its registry entry (title, …)."""
    code = purpose_of(lineage_key, named, purposes)
    title = (purposes.get(code) or {}).get("title") or words(code) if code else None
    itself = bool(code) and code_in_lineage(lineage_key) == code
    kind = title if itself else kind_name(lineage_key, lineage_title)
    return {"purpose": {"code": code, "title": title} if code else None,
            "kind": {"key": lineage_key, "name": kind, "is_purpose": itself, "recognised": recognised(lineage_key),
                     "stage": stage(lineage_key)} if lineage_key else None,
            "dna": {"key": template_id, "name": dna_name(template_id, dna_title, kind, lineage_title)} if template_id else None}


def evolution(closest: Optional[str] = None, similarity: Optional[float] = None, needed: Optional[float] = None,
              declared_by: Optional[str] = None, failed: bool = False) -> Dict[str, Any]:
    """How a DNA came about, kept with it for good: `how` is
        declared   an agent, a sentinel spec or the tenant wrote it (`by`)
        evolved    the request was too far from every DNA of its kind: a new one, grown from the closest (`from`)
        first      the first of its kind of work
        unknown    its relatives could not be read at the time"""
    if declared_by:
        return {"how": "declared", "by": declared_by}
    if failed:
        return {"how": "unknown"}
    if not closest:
        return {"how": "first"}
    return {"how": "evolved", "from": closest, "similarity": similarity, "needed": needed}


# The rules that make a DNA behave differently, in the words a reader knows. Its title and summary are not among them:
# one lead DNA had 18 "versions" in 18 runs (testing3, Dec 2026) because each company's name is written into them
_PARTS = {"success_criteria": "Success criteria", "required_gates": "Gates",
          "safety_constraints": "Constraints", "required_context_domains": "Context it reads",
          "governance": "Governance", "escalation_policy": "Escalation", "target_persona": "Done as",
          "archetype": "Kind of action", "ui_config": "Screens"}


def _items(value: Any) -> List[str]:
    if value in (None, "", [], {}):
        return []
    values = value if isinstance(value, list) else [value]
    return [v if isinstance(v, str) else str(v.get("criterion") or v.get("name") or json.dumps(v, sort_keys=True, default=str))
            if isinstance(v, dict) else str(v) for v in values]


def changes(before: Any, after: Any) -> List[Dict[str, Any]]:
    """[{part, added, removed}] between the rules of two blueprints of one DNA, [] when only its wording differs; a rule reworded in place is one removed, one added.
    A list whose entries read the same but differ inside (a criterion's check) is `reworked`."""
    a, b = (x if isinstance(x, dict) else {} for x in (before, after))
    out = []
    for key, part in _PARTS.items():
        old, new = _items(a.get(key)), _items(b.get(key))
        added, removed = [x for x in new if x not in old], [x for x in old if x not in new]
        if added or removed:
            out.append({"part": part, "added": added, "removed": removed})
        elif (a.get(key) or None) != (b.get(key) or None) and sorted(old) == sorted(new) and old != new:
            continue                                                       # the same rules in another order
        elif (a.get(key) or None) != (b.get(key) or None):
            out.append({"part": part, "added": [], "removed": [], "reworked": True})
    return out
