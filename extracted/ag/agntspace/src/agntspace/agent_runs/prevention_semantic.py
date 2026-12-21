"""Repository-local semantic triage. Similarity is a retrieval signal, never proof of equivalence."""

from __future__ import annotations

import json
import re
import sqlite3

from .prevention_runtime import digest, relevance


def semantic_text(rule: dict) -> str:
    instruction = rule["instruction"].removeprefix(
        "Review the source and document the preventive action. "
    )
    return (
        rule["title"]
        + "\n"
        + (rule.get("class") or "").replace("-", " ")
        + "\n"
        + instruction[:580]
    ).strip()


def embed(texts: list[str]) -> list[list[float]]:
    """Only the fixed local embedding endpoint. No proxy, redirects or cloud fallback."""
    import http.client

    conn = http.client.HTTPConnection("127.0.0.1", 11434, timeout=180)
    try:
        conn.request(
            "POST",
            "/api/embed",
            json.dumps({"model": "bge-m3:latest", "input": texts}),
            {"Content-Type": "application/json"},
        )
        response = conn.getresponse()
        if response.status != 200:
            raise ValueError(f"Local embedding unavailable ({response.status})")
        vectors = json.loads(response.read())["embeddings"]
        if len(vectors) != len(texts):
            raise ValueError("Incomplete embedding batch")
        return vectors
    finally:
        conn.close()


def neighbors(rules: list[dict], target_ids: set[str], vectors: list[list[float]]) -> dict:
    import math

    import sqlite_vec

    if not rules:
        return {}
    if (
        len(rules) != len(vectors)
        or len({len(v) for v in vectors}) != 1
        or not all(v and all(math.isfinite(x) for x in v) and any(v) for v in vectors)
    ):
        raise ValueError("Invalid semantic vectors")
    if len({r["source"]["repo"].casefold() for r in rules}) != 1:
        raise ValueError("Compare only within a repository")
    db = sqlite3.connect(":memory:")
    try:
        db.enable_load_extension(True)
        sqlite_vec.load(db)
        db.enable_load_extension(False)
        db.execute("create table corpus (id text primary key, v blob)")
        data = {
            r["id"]: sqlite_vec.serialize_float32(v) for r, v in zip(rules, vectors, strict=True)
        }
        db.executemany("insert into corpus values(?,?)", data.items())
        return {
            uid: db.execute(
                """select id,1-vec_distance_cosine(v,?) as score from corpus
            where id<>? order by score desc,id limit 5""",
                (data[uid], uid),
            ).fetchall()
            for uid in sorted(target_ids)
        }
    finally:
        db.close()


def contradictory(left: str, right: str) -> list[str]:
    """Flag opposing explicit assignments. This does not decide which is correct."""

    def settings(text):
        found = {}
        for key, value in re.findall(r"\b([a-z][\w.-]{2,})\s*[:=]\s*(true|false)\b", text, re.I):
            found.setdefault(key.casefold(), set()).add(value.casefold())
        return found

    a, b = settings(left), settings(right)
    return sorted(k for k in a.keys() & b.keys() if a[k].isdisjoint(b[k]))


def stale_references(rule: dict, tracked: set[str], packages: dict) -> list[str]:
    """Compare explicit guidance to repository evidence, independent of vector scores."""
    text = rule["instruction"]
    reasons = []
    for path in sorted(set(re.findall(r"\.github/workflows/[\w-]+\.ya?ml", text)) - tracked):
        reasons.append("Workflow absent from this tree: " + path)
    for path, engines in packages.items():
        if "/" in path and path.rsplit("/", 1)[0] + "/" not in text:
            continue
        for tool, version in re.findall(r"\b(npm|node)@(\d+)\b", text, re.I):
            floor = re.fullmatch(r">=\s*(\d+)(?:\.\d+){0,2}", str(engines.get(tool.lower(), "")))
            if floor and int(version) < int(floor[1]):
                reasons.append(f"{tool}@{version} below declared minimum in {path}")
    return reasons


def evidence(rules: list[dict], results: list[dict], revision: str) -> list[dict]:
    from .prevention_runtime import git, read_files

    by_id = {r["id"]: r for r in rules}
    tracked = {
        p.decode("utf8", "replace")
        for p in git("ls-tree", "-r", "--name-only", "-z", revision).split(b"\0")
        if p
    }
    manifests = {
        p for p in tracked if p in {"package.json", "ui/package.json", "server/package.json"}
    }
    packages = {}
    for path, text in read_files(revision, manifests).items():
        try:
            packages[path] = json.loads(text).get("engines") or {}
        except (ValueError, AttributeError):
            continue
    for result in results:
        result["stale_references"] = stale_references(by_id[result["id"]], tracked, packages)
    return results


def compare(rules: list[dict], target_ids: set[str], vectors: list[list[float]]) -> list[dict]:
    matches = neighbors(rules, target_ids, vectors)
    by_id = {r["id"]: r for r in rules}
    results = []
    for uid, near in matches.items():
        item = by_id[uid]
        links = []
        for other, score in near:
            peer = by_id[other]
            same = bool(item.get("class") and item["class"] == peer.get("class"))
            paths = sorted(set(item["scope"]) & set(peer["scope"]))
            mutual = bool(
                other in matches
                and matches[other]
                and matches[other][0][0] == uid
                and other == near[0][0]
            )
            polarity = r"\b(never|cannot|avoid|do not|must not|don't)\b"
            contrast = bool(re.search(polarity, item["instruction"], re.I)) != bool(
                re.search(polarity, peer["instruction"], re.I)
            )
            likely = score >= 0.80 or (score >= 0.79 and (same or (mutual and paths)))
            links.append(
                dict(
                    id=other,
                    score=round(score, 5),
                    same_class=same,
                    shared_paths=paths,
                    mutual=mutual,
                    check_polarity=contrast,
                    opposing=contradictory(item["title"], peer["title"])
                    or contradictory(semantic_text(item), semantic_text(peer)),
                    candidate=bool(likely),
                )
            )
        results.append(dict(id=uid, signature=digest(item), links=links))
    return results


def semantic_review(catalog: dict, *, pinned: bool = False) -> dict:
    inventory = relevance(catalog, pinned=pinned)
    active = {row["id"]: row for row in inventory["lessons"] if row["state"] != "retired"}
    targets = {uid for uid, row in active.items() if row["state"] in {"guidance", "review"}}
    rules = [r for r in catalog["rules"] if r["id"] in active]
    vectors = []
    if targets:
        for i in range(0, len(rules), 16):
            vectors.extend(embed([semantic_text(r) for r in rules[i : i + 16]]))
    return dict(
        repo=catalog["repo"],
        revision=inventory["revision"],
        model="bge-m3:latest",
        catalog=catalog["checksum"],
        results=evidence(rules, compare(rules, targets, vectors), inventory["revision"])
        if targets
        else [],
    )
