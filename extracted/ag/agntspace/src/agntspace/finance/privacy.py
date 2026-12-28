"""Privacy for ledger rows and the files that identify them.

Only the linkage columns participate in classification. Never send this
index, the withheld ids, or an unfiltered count to a client. The normal
ledger still owns all mutations and the canonical tables are unchanged.
"""
from __future__ import annotations

import json
from collections import defaultdict
from dataclasses import dataclass, field

from agntspace.security.vault_privacy import PRIVATE_ROOT, canonical, match, reserved_private


def reference(txn_id: str) -> str:
    return f"finance/transactions/{txn_id}"


def _logical(path: str, root: str = "") -> str:
    # Keep logical paths intact. In particular, "Strictly Private/Finance/"
    # is not the ledger's public "finance/" directory.
    raw = str(path or "").replace("\\", "/")
    path = canonical(raw)
    if not (raw.startswith(("/", "../")) or raw[1:3] == ":/"):
        return path
    if root and path.startswith(root + "/"):
        return canonical(path[len(root) + 1:])
    # Historic absolute paths can predate a Vault relocation.
    for marker in ("/" + PRIVATE_ROOT.casefold() + "/", "/agntspace-", "/agntspace/", "/finance/"):
        if marker in path:
            return canonical(path[path.index(marker) + 1:])
    return path


def _paths(tid: str, date: str, source: str, root: str) -> set[str]:
    return {canonical(reference(tid)), canonical(f"finance/pending/{tid}.md"),
            canonical(f"finance/transactions/{date[:7]}/{tid}.md"),
            canonical(f"finance/rejected/{tid}.md"), canonical(f"finance/archived/{tid}.md"),
            _logical(source, root)} - {""}


@dataclass
class Visibility:
    hidden: set[str] = field(default_factory=set)
    mirror_names: set[str] = field(default_factory=set)
    paths: set[str] = field(default_factory=set)
    hashes: set[str] = field(default_factory=set)
    merchants: set[str] = field(default_factory=set)
    intake: set[str] = field(default_factory=set)

    def contains(self, path: str, tree: bool = False) -> bool:
        path = _logical(path)
        if path in self.paths:
            return True
        if path.startswith("finance/transactions/") and path.rsplit("/", 1)[-1] in self.mirror_names:
            # A correction to the posting date can leave a mirror in an earlier month.
            return True
        if tree and any(alias.startswith(path + "/") for alias in self.paths):
            return True
        if ".history" in path or ".archive" in path or "_archives" in path:
            return bool(match(path, list(self.paths), tree=tree))
        return False


def classify(rules, transactions, names, root: str = "") -> Visibility:
    """Group receipt names and hashes before applying policy, including renamed copies."""
    result = Visibility()
    linked = defaultdict(set)
    keys = defaultdict(set)
    vendors = {}
    statuses = {}
    status_dirs = {"draft": "pending", "archived": "archived", "rejected": "rejected"}  # arch:deterministic — mirror folder names
    for tid, date, src, digest, merchant, flags_json, status in transactions:
        statuses[tid] = status
        vendors[tid] = merchant
        linked[tid].update(_paths(tid, date, src, root))
        if digest:
            keys[tid].add(("hash", digest))
            keys[tid].add(("parent", digest[:12]))
        try:
            flags = json.loads(flags_json or "[]")
        except (ValueError, TypeError):
            flags = []
        for flag in flags if isinstance(flags, list) else ():
            if isinstance(flag, str) and flag.startswith("split_from_multi_receipt:"):
                parent = flag.split(":")[1]
                if parent:
                    keys[tid].add(("parent", parent))
    names = [(name, _logical(path, root), tid) for name, path, tid in names]
    aliases = defaultdict(set)
    for name, path, tid in names:
        inbox = canonical("finance/inbox/" + name)
        if tid:
            linked[tid].update({path, inbox} - {""})
        elif path:
            # A rerouted photo can be recorded before a transaction ID exists.
            aliases[inbox].add(path)
            aliases[path].add(inbox)

    groups = defaultdict(set)
    # A path or content digest can connect several records transitively.
    for tid, paths in linked.items():
        frontier = list(paths) if aliases else []
        while frontier:
            for alias in aliases.get(frontier.pop(), ()):
                if alias not in paths:
                    paths.add(alias)
                    frontier.append(alias)
        keys[tid].update(("file", path) for path in paths)
        for key in keys[tid]:
            groups[key].add(tid)
        # A folder-wide rule for pending/rejected/archived applies to
        # records actually in that state, not every possible future mirror.
        state_folder = status_dirs.get(statuses.get(tid))
        for path in paths:
            area = path.split("/")[1:2]
            if path.startswith("finance/") and area and area[0] in status_dirs.values() and area[0] != state_folder:
                if path not in rules:
                    continue
            if reserved_private(path) or match(path, rules):
                result.hidden.add(tid)
                break
        # A rule for an earlier month still names the same transaction.
        if any(rule.startswith("finance/transactions/") and rule.endswith("/" + tid.casefold() + ".md")
               for rule in rules):
            result.hidden.add(tid)
    pending = list(result.hidden)
    while pending:
        tid = pending.pop()
        result.paths.update(linked[tid])
        result.mirror_names.add(tid.casefold() + ".md")
        for key in keys[tid]:
            if key[0] == "hash":
                result.hashes.add(key[1])
            for other in groups.pop(key, ()):
                if other not in result.hidden:
                    result.hidden.add(other)
                    pending.append(other)
    for name, path, tid in names:
        if (tid in result.hidden or path in result.paths or reserved_private(path) or match(path, rules)
                or match("finance/inbox/" + name, rules)):
            result.intake.add(name)
            result.paths.update({path, canonical("finance/inbox/" + name)} - {""})
    visible_merchants = {m for tid, m in vendors.items() if tid not in result.hidden}
    result.merchants = {m for tid, m in vendors.items() if tid in result.hidden and m} - visible_merchants
    return result


class FinancePrivacy:
    """A per-ledger index of receipt lineage. Reclassify on every policy revision."""

    def __init__(self, ledger, contract):
        self.ledger = ledger
        self.contract = contract
        self.writer = ledger._db
        self.reader = ledger._db_read
        self._data = None
        self._revision = None
        self._classified = None
        self._rules = None
        self._root = canonical(str(getattr(getattr(contract, "_paths", None), "root_dir", "")))
        self.pending_probe = self.writer is not None
        if self.writer is None:
            for row in (*ledger._mem_txns.values(), *ledger._mem_intake_names.values()):
                if self._observe_source(row.get("source_file") or row.get("logical_path")):
                    break

    def _observe_source(self, source):
        if not reserved_private(_logical(source, self._root)):
            return False
        self.contract.observe_private_root()
        return True

    async def probe_history(self):
        """One startup check for receipt paths surviving a rename or removal.

        A ledger with neither a private source nor rules keeps its unfiltered
        fast path. New writes go through refuses() before touching the ledger.
        """
        if not self.pending_probe:
            return
        if not self.ledger._initialized:
            await self.ledger.initialize()
        if not getattr(getattr(self.contract, "rules", None), "private_root_present", False):
            term = PRIVATE_ROOT.casefold()
            async with self.writer.execute(
                "SELECT source_file FROM finance_transactions WHERE instr(lower(source_file), ?) "
                "UNION ALL SELECT logical_path FROM finance_intake_names WHERE instr(lower(logical_path), ?)",
                (term, term),
            ) as cursor:
                async for row in cursor:
                    if self._observe_source(row[0]):
                        break
        self.pending_probe = False

    def revision(self):
        """Synchronous cache token for model-facing source checks."""
        if not self.mixed:
            return False
        if self.writer is None:
            return None
        return (id(self), self._revision)

    @property
    def rules(self):
        rules = getattr(self.contract, "rules", None)
        paths = tuple(canonical(s) for s in getattr(rules, "strictly_private_dirs", ()))
        if getattr(rules, "private_root_present", False) is True:
            return (PRIVATE_ROOT.casefold(), *paths)
        return paths

    @property
    def mixed(self):
        # A receipt or intake target can live anywhere in the Vault.
        return any(s != "finance" for s in self.rules)

    def all_private(self):
        if self.contract.is_strictly_private("finance") is True:
            return True
        # Older contract adapters without enumerable rules cannot prove a subset.
        return not hasattr(self.contract, "rules") and self.contract.is_strictly_private("finance", tree=True) is True

    def current(self):
        rules = self.rules
        if self.writer is None:
            rows = [(tid, r["txn_date"], r.get("source_file", ""), r.get("content_hash", ""),
                     r.get("merchant_slug", ""), r.get("audit_flags_json", "[]"), r["status"])
                    for tid, r in self.ledger._mem_txns.items()]
            names = [(k, r["logical_path"], r["txn_id"]) for k, r in self.ledger._mem_intake_names.items()]
            return classify(rules, rows, names, self._root)
        if self._data is None:
            raise PermissionError("Finance privacy information unavailable")
        if self._classified is None or self._rules != rules:
            self._classified = classify(rules, *self._data, self._root)
            self._rules = rules
        return self._classified

    async def refresh(self):
        if self.writer is None:
            return
        await self.probe_history()
        async with self.writer.execute("PRAGMA data_version") as cursor:
            revision = ((await cursor.fetchone())[0], self.writer.total_changes)
        if revision != self._revision:
            async with self.writer.execute(
                "SELECT txn_id, txn_date, source_file, content_hash, merchant_slug, audit_flags_json, status FROM finance_transactions"
            ) as cursor:
                rows = [tuple(row) for row in await cursor.fetchall()]
            async with self.writer.execute(
                "SELECT intake_name, logical_path, txn_id FROM finance_intake_names"
            ) as cursor:
                names = [tuple(row) for row in await cursor.fetchall()]
            self._data = (rows, names)
            self._revision = revision
            self._classified = None

    async def visible(self):
        if self.all_private():
            raise PermissionError("Finance is strictly private")
        await self.refresh()
        return self.current()

    def linked(self, path, tree=False):
        if not self.mixed or (path == "finance" and not tree):
            return False
        if self.writer is not None and self._data is None:
            return path == "finance" or path.startswith("finance/")
        return self.current().contains(path, tree)

    async def refuses(self, tid="", source="", digest="", date=""):
        source = _logical(source, self._root)
        if reserved_private(source) or self.all_private():
            return True
        await self.probe_history()
        if not self.mixed:
            return False
        view = await self.visible()
        if tid in view.hidden or digest in view.hashes:
            return True
        paths = {source}
        if tid:
            paths.add(canonical(reference(tid)))
            if date:
                paths.add(canonical(f"finance/transactions/{date[:7]}/{tid}.md"))
        return any(p and (p in view.paths or match(p, self.rules)) for p in paths)


# The SQL is internal to FinanceLedger and MerchantResolver. Bind all ids,
# including values originating in the Contract. CTEs shadow only reads in
# the current statement. No temporary view or state leaks to other readers.
_TABLE_KEYS = {  # arch:deterministic — primary and foreign keys of the Finance schema
    "finance_transactions": "txn_id",
    "finance_line_items": "txn_id",
    "finance_budget_consumed": "txn_id",
    "finance_txn_evidence": "txn_id",
    "finance_merchants": "merchant_slug",
    "finance_intake_names": "intake_name",
}


class ScopedConnection:
    """Apply visibility before LIMIT, grouping, joins and bulk edits."""

    def __init__(self, db, privacy):
        self.raw = db
        self.privacy = privacy

    def __getattr__(self, name):
        return getattr(self.raw, name)

    def execute(self, sql, parameters=()):
        if sql.startswith(("PRAGMA", "CREATE ", "ALTER ")):
            return self.raw.execute(sql, parameters)
        if self.privacy.all_private():
            raise PermissionError("Finance is strictly private")
        if not self.privacy.pending_probe and not self.privacy.mixed:
            return self.raw.execute(sql, parameters)
        return self._execute(sql, parameters)

    async def _execute(self, sql, parameters):
        if self.privacy.pending_probe:
            await self.privacy.probe_history()
            if not self.privacy.mixed:
                return await self.raw.execute(sql, parameters)
        view = await self.privacy.visible()
        hidden = {"txn_id": view.hidden, "merchant_slug": view.merchants,
                  "intake_name": view.intake}
        args = tuple(parameters)
        normalized = sql.strip().lower()
        if normalized.startswith("select"):
            ctes, values = [], []
            for table, col in _TABLE_KEYS.items():
                if table in normalized and hidden[col]:
                    ctes.append(f"{table} AS (SELECT * FROM main.{table} "
                                f"WHERE {col} NOT IN (SELECT value FROM json_each(?)))")
                    values.append(json.dumps(sorted(hidden[col])))
            if ctes:
                sql = "WITH " + ", ".join(ctes) + " " + sql
                args = (*values, *args)
        elif normalized.startswith(("update ", "delete ")):
            table = normalized.split()[1 if normalized.startswith("update ") else 2]
            col = _TABLE_KEYS.get(table)
            if col and hidden[col]:
                if " where " not in normalized or " or " in normalized or ";" in sql:
                    raise PermissionError("Cannot safely limit this edit")
                sql += f" AND {col} NOT IN (SELECT value FROM json_each(?))"
                args = (*args, json.dumps(sorted(hidden[col])))
        elif not normalized.startswith(("insert ", "create ", "alter ")):
            raise PermissionError("Unexpected Finance query")
        return await self.raw.execute(sql, args)
