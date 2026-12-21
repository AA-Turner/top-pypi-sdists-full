"""Read-only mirror previews. Only the interactive local CLI may publish a draft."""

from __future__ import annotations

import asyncio
import base64
import difflib
import hashlib
import json
import re
import subprocess
from dataclasses import dataclass
from urllib.parse import quote

from agntspace.integrations.gh_cli import find_gh

from .lesson_documents import INFRA, PROFILES, SITE, prepare_document
from .lesson_governance import inspect_governance
from .lesson_registry import LessonRegistry, key
from .lesson_sync import MIRROR, render_mirror
from .prevention_runtime import digest
from .repeats import LESSON_TEXT_MAX

PREFIX = "codex/lessons-"
TITLE = "docs: synchronize the AgntSpace lesson mirror"


@dataclass(frozen=True)
class Plan:
    repo: str
    repository_id: int
    visibility: str
    base: str
    head: str
    tree: str
    count: int
    previous: str
    proposed: str
    revision: str
    governance: dict
    document: dict | None = None

    @property
    def document_id(self):
        return (
            digest([self.fingerprint, self.document])
            if self.document and not self.document["missing"]
            else ""
        )

    @property
    def body(self):
        if self.document:
            return self.document["body"]
        return (
            f"Update only the repository lesson mirror ({self.count} lessons). "
            "Review the wording and any sensitive details before merging. "
            "This change does not approve executable checks."
        )

    @property
    def fingerprint(self):
        return digest([self.__dict__, TITLE, self.body, MIRROR, PREFIX])

    @property
    def branch(self):
        if self.document:
            return self.document["branch"]
        return PREFIX + self.fingerprint[:24]

    def review(self):
        patch = "".join(
            difflib.unified_diff(
                self.previous.splitlines(True),
                self.proposed.splitlines(True),
                fromfile="a/" + MIRROR,
                tofile="b/" + MIRROR,
            )
        )
        return dict(
            repo=self.repo,
            visibility=self.visibility,
            base=self.base,
            head=self.head,
            branch=self.branch,
            count=self.count,
            plan=self.fingerprint,
            patch=patch,
            governance=self.governance,
            document=(
                {k: v for k, v in self.document.items() if k != "content"}
                if self.document
                else None
            ),
            document_id=self.document_id,
            mirror_sha256=hashlib.sha256(self.proposed.encode()).hexdigest(),
            file=MIRROR,
            title=TITLE,
            body=self.body,
        )


def snapshot(registry, repo, oid):
    with registry.transaction(repo, preview=True) as tx:
        seen = tx.db.execute("SELECT oid FROM received WHERE repo=?", (tx.repo,)).fetchone()
        if (seen[0] if seen else None) != oid:
            raise ValueError(
                "The GitHub mirror changed or disappeared. Reconcile it before publishing."
            )
        rows = {r["id"]: r for r in tx.all()}
        if any(r.get("incoming") for r in rows.values()):
            raise ValueError("Resolve incoming lesson changes first.")
        if not rows and oid:
            raise ValueError("Cannot replace a remote mirror with an empty registry.")
        payload, count = render_mirror(repo, rows)
        revision = digest([(uid, r["version"]) for uid, r in sorted(rows.items())])
        return payload.decode(), count, revision


def sha(value):
    if not re.fullmatch("[a-f0-9]{40}", value):
        raise ValueError("Invalid GitHub object ID.")
    return value


async def prepare(registry: LessonRegistry, repo: str, fetch, *, evidence=(0, "", "")) -> Plan:
    repo = key(repo)
    if not re.fullmatch(r"[a-z0-9-]+/[\w.-]+", repo) or repo.split("/")[1] in (".", ".."):
        raise ValueError("Invalid repository.")
    path = "repos/" + repo
    meta = await fetch(path)
    if key(meta["full_name"]) != repo or meta.get("archived") or meta.get("disabled"):
        raise ValueError("Repository moved, archived or disabled.")
    base = meta["default_branch"]
    ref = await fetch(path + "/git/ref/heads/" + quote(base, safe="/"))
    head = sha(ref["object"]["sha"])
    tree = sha((await fetch(path + "/git/commits/" + head))["tree"]["sha"])
    listing = await fetch(path + "/git/trees/" + tree)
    if listing.get("truncated"):
        raise ValueError("GitHub returned an incomplete root tree.")
    if any(
        it["path"] != MIRROR and it["path"].casefold() == MIRROR.casefold()
        for it in listing["tree"]
    ):
        raise ValueError("A case-variant lesson mirror already exists.")
    entry = next((it for it in listing["tree"] if it["path"] == MIRROR), None)
    oid = None
    before = ""
    if entry:
        if entry["mode"] != "100644" or entry["type"] != "blob" or entry["size"] > LESSON_TEXT_MAX:
            raise ValueError("Expected a regular lesson mirror within the size limit.")
        oid = sha(entry["sha"])
        blob = await fetch(path + "/git/blobs/" + oid)
        if blob["encoding"] != "base64" or blob["sha"] != oid:
            raise ValueError("GitHub could not read the pinned mirror.")
        before = base64.b64decode(blob["content"]).decode("utf-8")
    after, count, revision = await asyncio.to_thread(snapshot, registry, repo, oid)
    if not entry and not count:
        after = ""
    sources = {}
    governance = await inspect_governance(
        path, listing, fetch, creating=entry is None, sources=sources
    )
    document = None
    if any(evidence) and repo != SITE:
        raise ValueError("Website evidence is only valid for ModelGraphXWebsite.")
    if repo in PROFILES and before != after:
        governance["blocked"] = True
        governance["notice"] = (
            "Mirror-only approval is disabled. Review the additional document and PR body separately."
        )
        if entry and repo == INFRA:
            governance["notice"] = (
                "The layout profile only handles new mirrors. Review existing documentation separately."
            )
        else:
            try:
                document = await prepare_document(
                    repo, meta["id"], listing, fetch, sources, head, after, count, PREFIX, evidence
                )
            except ValueError as exc:
                governance["notice"] = "Publication stopped. " + str(exc)
    return Plan(
        repo,
        meta["id"],
        meta["visibility"],
        base,
        head,
        tree,
        count,
        before,
        after,
        revision,
        governance,
        document,
    )


class GitHubCLI:
    """Always use github.com and the local interactive user's gh identity."""

    def __init__(self):
        self.binary = find_gh()
        if not self.binary:
            raise ValueError("Install GitHub CLI and sign in to github.com.")

    async def request(self, path, body=None):
        args = [
            self.binary,
            "api",
            "--hostname",
            "github.com",
            "--method",
            "GET" if body is None else "POST",
            path,
        ]
        if body is not None:
            args.extend(["--input", "-"])
        result = await asyncio.to_thread(
            subprocess.run,
            args,
            input=json.dumps(body).encode() if body is not None else b"",
            capture_output=True,
            timeout=60,
        )
        if result.returncode:
            raise ValueError(
                "GitHub CLI request failed. Check sign-in, permissions and any existing review branch before retrying."
            )
        return json.loads(result.stdout)


async def active_review(repo, fetch):
    for page in range(1, 11):
        pulls = await fetch(f"repos/{repo}/pulls?state=open&per_page=100&page={page}")
        for pull in pulls:
            source = pull["head"]
            if (
                source["ref"].startswith(PREFIX)
                and (source.get("repo") or {}).get("full_name", "").lower() == repo
            ):
                return pull
        if len(pulls) < 100:
            return None
    raise ValueError("Too many open pull requests to exclude duplicates.")


def record(registry, plan, actor, commit=None, url=None):
    with registry.transaction(plan.repo) as tx:
        args = (plan.repo, plan.fingerprint)
        if plan.document and not commit and not url:
            tx.db.execute(
                """INSERT INTO publication_documents
                (repo,plan,actor,document_id,path,content_sha256) VALUES(?,?,?,?,?,?)
                ON CONFLICT(repo,plan,actor) DO NOTHING""",
                (
                    *args,
                    actor,
                    plan.document_id,
                    plan.document["path"],
                    hashlib.sha256(plan.document["content"].encode()).hexdigest(),
                ),
            )
        tx.db.execute(
            """INSERT INTO publications(repo,plan,actor,base,branch) VALUES(?,?,?,?,?)
        ON CONFLICT(repo,plan) DO NOTHING""",
            (*args, actor, plan.head, plan.branch),
        )
        tx.db.execute(
            """UPDATE publications SET commit_sha=COALESCE(commit_sha,?),
                      url=COALESCE(?,url) WHERE repo=? AND plan=?""",
            (commit, url, *args),
        )
        return tx.db.execute(
            "SELECT commit_sha,url FROM publications WHERE repo=? AND plan=?", args
        ).fetchone()


async def publish(
    registry, repo, expected, confirm, client, enabled, *, document_id="", evidence=(0, "", "")
):
    """No mutation until an exact, freshly revalidated plan receives terminal approval."""
    repo = key(repo)
    api = client.request
    if not enabled(repo):
        raise ValueError("Enable monitoring and lessons for this repository first.")
    plan = await prepare(registry, repo, api, evidence=evidence)
    if plan.fingerprint != expected:
        raise ValueError("Preview changed. Review the current diff first.")
    if document_id != plan.document_id or (plan.governance["blocked"] and not plan.document_id):
        raise ValueError(
            "Repository governance requires separate review. Mirror-only publication stopped."
        )
    if plan.previous == plan.proposed:
        raise ValueError("No lesson changes to publish.")
    actor = (await api("user"))["login"]
    existing = await active_review(repo, api)
    if existing:
        raise ValueError("An open lesson PR already exists: " + existing["html_url"])
    if plan.document:
        document_phrase = f"approve document {repo} {plan.document_id[:12]}"
        if confirm(actor, plan, document_phrase) != document_phrase:
            raise ValueError("Document approval cancelled.")
    phrase = f"publish {repo} {plan.fingerprint[:12]}"
    if confirm(actor, plan, phrase) != phrase:
        raise ValueError("Publication cancelled.")

    async def verify():
        if (
            not enabled(repo)
            or (await api("user"))["login"] != actor
            or await prepare(registry, repo, api, evidence=evidence) != plan
        ):
            raise ValueError("Repository, account or lessons changed. Review again.")
        if await active_review(repo, api):
            raise ValueError("Another lesson PR is open.")

    await verify()
    root = "repos/" + repo
    ref = "refs/heads/" + plan.branch
    commit, url = record(registry, plan, actor)
    if url:
        return url
    matches = await api(root + "/git/matching-refs/heads/" + plan.branch)
    found = next((it["object"]["sha"] for it in matches if it["ref"] == ref), None)
    if found and found != commit:
        raise ValueError("Unexpected branch contents. No branch was overwritten.")
    if not found:
        if not commit:
            files = [dict(path=MIRROR, mode="100644", type="blob", content=plan.proposed)]
            if plan.document:
                files.append(
                    dict(
                        path=plan.document["path"],
                        mode="100644",
                        type="blob",
                        content=plan.document["content"],
                    )
                )
            tree = await api(
                root + "/git/trees",
                dict(
                    base_tree=plan.tree,
                    tree=files,
                ),
            )
            result = await api(
                root + "/git/commits",
                dict(message=TITLE, tree=sha(tree["sha"]), parents=[plan.head]),
            )
            commit = sha(result["sha"])
            stored, _ = record(registry, plan, actor, commit)
            if stored != commit:
                raise ValueError("Another publication is in progress.")
        await verify()
        await api(root + "/git/refs", dict(ref=ref, sha=commit))
    await verify()
    actual = await api(root + "/git/ref/heads/" + plan.branch)
    if actual["object"]["sha"] != commit:
        raise ValueError("Branch or preview changed. Inspect the review branch before proceeding.")
    pull = await api(
        root + "/pulls",
        dict(
            title=TITLE,
            head=plan.branch,
            base=plan.base,
            draft=True,
            body=plan.body,
        ),
    )
    url = pull["html_url"]
    record(registry, plan, actor, commit, url)
    return url
