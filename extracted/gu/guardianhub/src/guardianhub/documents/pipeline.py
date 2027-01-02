"""Ingestion steps as plain async functions. Temporal activities (activities.py) are thin wrappers around these, so
the same code runs in a worker, in a test or from a script.

    crawl_source       fetch a source, extract what changed, save documents, report crawl health
    index_documents    chunk + embed documents into an index version (replacing their old chunks)
    index_pending      index whatever the version lacks or holds at older content (works after a crashed crawl)
    withdraw_missing   documents gone from the source N runs in a row leave the index (RFP 5.4(j))
    ensure_live_version / rebuild: index versions with promote and rollback (RFP 5.5(g))
"""

from __future__ import annotations

import base64
import hashlib
import logging
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Awaitable, Callable, Collection, Dict, Iterator, List, Optional, Sequence

from guardianhub.documents.chunking import chunk_document
from guardianhub.documents.labels import BY_HAND, rule_labels, with_labels
from guardianhub.documents.models import (
    CrawlReport, DocumentRecord, DocumentStatus, IndexReport, IndexStatus, IndexVersion, utcnow,
)
from guardianhub.documents.ports import Embedder, Extractor, Fetcher, KnowledgeStore, Reranker
from guardianhub.documents.profile import CorpusConfig

logger = logging.getLogger(__name__)

Heartbeat = Callable[[dict], None]


@dataclass
class DocumentRuntime:
    """The adapters one service wires up. Corpora are looked up by name (from files, a database or a tenant)."""
    store: KnowledgeStore
    embedder: Embedder
    fetcher: Optional[Fetcher] = None
    extractors: List[Extractor] = field(default_factory=list)
    reranker: Optional[Reranker] = None
    corpora: Dict[str, CorpusConfig] = field(default_factory=dict)
    corpus_loader: Optional[Callable[[str], Awaitable[CorpusConfig]]] = None

    async def corpus(self, name: str) -> CorpusConfig:
        if name in self.corpora:
            return self.corpora[name]
        if self.corpus_loader:
            cfg = await self.corpus_loader(name)
            self.corpora[name] = cfg
            return cfg
        raise KeyError(f"unknown corpus '{name}'")

    def extractor_for(self, page) -> Optional[Extractor]:
        return next((e for e in self.extractors if e.accepts(page)), None)


def _url_facets(cfg: CorpusConfig, url: str) -> Dict[str, List[str]]:
    out: Dict[str, List[str]] = {}
    for f in cfg.facets:
        for pattern in f.from_url:
            m = re.search(pattern, url, flags=re.IGNORECASE)
            if m and m.groups():
                out.setdefault(f.name, []).append(m.group(1).replace("-", " ").replace("_", " ").strip())
    return out


def _merge_facets(doc: DocumentRecord, cfg: CorpusConfig, by_hand: Optional[Dict[str, str]] = None) -> None:
    """`by_hand`: the labels a person chose for this document before it was read again."""
    for name, values in _url_facets(cfg, doc.url).items():
        doc.facets[name] = sorted(set(doc.facets.get(name, [])) | set(values))
    if "language" in cfg.facet_names() and doc.language not in ("", "und"):
        doc.facets["language"] = sorted(set(doc.facets.get("language", [])) | {doc.language.split("-")[0]})
    if by_hand:
        doc.attributes[BY_HAND] = dict(by_hand)
    doc.facets = with_labels(doc.facets, rule_labels(cfg.facets, source_id=doc.source_id, url=doc.url, title=doc.title,
                                                     by_hand=doc.attributes.get(BY_HAND)))


RELABEL_BATCH = 50


async def relabel_documents(rt: DocumentRuntime, corpus_name: str, source_id: Optional[str] = None, *,
                            removed: Sequence[str] = ()) -> int:
    """Give the stored documents and their passages the labels of the corpus's present rules, without reading or
    embedding anything again. `removed`: facets the corpus no longer labels, taken off. Returns how many changed."""
    cfg = await rt.corpus(corpus_name)
    if not removed and not any(f.rules for f in cfg.facets):
        return 0
    gone: Dict[str, List[str]] = {name: [] for name in removed}
    changed: Dict[str, Dict[str, List[str]]] = {}
    for d in await rt.store.labelled_documents(cfg.name, source_id):
        facets = with_labels(d["facets"], {**gone, **rule_labels(
            cfg.facets, source_id=d["source_id"], url=d["url"], title=d["title"], by_hand=d["by_hand"])})
        if facets != d["facets"]:
            changed[d["doc_id"]] = facets
    ids = list(changed)
    for i in range(0, len(ids), RELABEL_BATCH):      # each batch is whole by itself, and no row is held for long
        await rt.store.set_facets(cfg.name, {d: changed[d] for d in ids[i:i + RELABEL_BATCH]})
    return len(changed)


async def ensure_live_version(rt: DocumentRuntime, corpus_name: str) -> IndexVersion:
    """The live index version, creating and promoting version 1 for a new corpus."""
    cfg = await rt.corpus(corpus_name)
    await rt.store.ensure_corpus(cfg.name, cfg.model_dump(mode="json", exclude={"sources"}))
    # One atomic call: two crawls of a new corpus starting together must not each create a "first build"
    live = await rt.store.ensure_live_version(cfg.name, embed_model=cfg.embedding.model, dim=cfg.embedding.dim,
                                              sparse_dim=cfg.embedding.sparse_dim if cfg.embedding.sparse else 0)
    if live.embed_model != cfg.embedding.model or live.dim != cfg.embedding.dim:
        logger.warning("corpus %s: live index uses %s/%d but the profile says %s/%d; run a rebuild",
                       cfg.name, live.embed_model, live.dim, cfg.embedding.model, cfg.embedding.dim)
    return live


def raw_hash(page) -> str:
    """sha256 of a binary document's bytes ('' for HTML pages): an unchanged file skips extraction entirely, so a
    retried or nightly crawl does not re-run OCR on every PDF."""
    try:
        if page.body_b64:
            return hashlib.sha256(base64.b64decode(page.body_b64)).hexdigest()
        if page.object_path:
            h = hashlib.sha256()
            with open(page.object_path, "rb") as fh:
                for block in iter(lambda: fh.read(1 << 20), b""):
                    h.update(block)
            return h.hexdigest()
    except (OSError, ValueError):
        pass
    return ""


async def crawl_source(rt: DocumentRuntime, corpus_name: str, source_id: str, run_id: str, *,
                       max_pages: Optional[int] = None, heartbeat: Optional[Heartbeat] = None) -> CrawlReport:
    if rt.fetcher is None:
        raise RuntimeError("this runtime has no fetcher")
    cfg = await rt.corpus(corpus_name)
    source = cfg.source(source_id)
    report = CrawlReport(corpus=cfg.name, source_id=source.id, run_id=run_id)
    known = await rt.store.known_documents(cfg.name, source.id)
    validators = {url: (k.get("etag") or k.get("last_modified") or "") for url, k in known.items()}
    unchanged: List[str] = []

    async for page in rt.fetcher.crawl(source, max_pages=max_pages or source.max_pages, known=validators):
        report.crawled += 1
        canonical = page.canonical_url or page.url
        prior = known.get(canonical)
        if page.status_code == 304 and prior:
            unchanged.append(prior["doc_id"])
            report.unchanged += 1
        elif page.status_code in (401, 403, 429) or "robots" in page.error.lower():
            report.blocked += 1
        elif page.error or page.status_code >= 400:
            report.failed += 1
            if len(report.errors) < 50:
                report.errors.append(f"{page.status_code} {page.url}: {page.error}"[:300])
        elif prior and prior.get("status") == DocumentStatus.ACTIVE.value and prior.get("raw_hash") \
                and prior["raw_hash"] == raw_hash(page):
            unchanged.append(prior["doc_id"])      # same bytes as last time: no extraction, no OCR
            report.unchanged += 1
        else:
            extractor = rt.extractor_for(page)
            if extractor is None:
                report.failed += 1
                if len(report.errors) < 50:
                    report.errors.append(f"no extractor for {page.content_type} at {page.url}")
            else:
                try:
                    doc = await extractor.extract(page, corpus=cfg.name, source=source)
                except Exception as e:  # one bad document must not stop the crawl
                    report.failed += 1
                    if len(report.errors) < 50:
                        report.errors.append(f"extract {page.url}: {e}"[:300])
                    doc = None
                if doc is not None:
                    file_hash = raw_hash(page)
                    if file_hash:
                        doc.attributes["raw_hash"] = file_hash
                    if not doc.blocks:
                        report.failed += 1
                    elif prior and prior.get("content_hash") == doc.content_hash \
                            and prior.get("status") == DocumentStatus.ACTIVE.value:
                        unchanged.append(prior["doc_id"])
                        report.unchanged += 1
                    else:
                        _merge_facets(doc, cfg, (prior or {}).get("by_hand"))
                        if doc.content_type != "text/html":
                            report.documents_found += 1
                        dup = await rt.store.find_near_duplicate(cfg.name, doc.simhash, exclude_doc_id=doc.doc_id)
                        if dup:
                            doc.attributes["duplicate_of"] = dup
                            report.duplicates += 1
                        else:
                            doc.attributes.pop("duplicate_of", None)
                        await rt.store.save_document(doc, etag=page.etag, last_modified=page.last_modified,
                                                     run_id=run_id)
                        if not dup:
                            report.changed_doc_ids.append(doc.doc_id)
                            if prior:
                                report.changed += 1
                            else:
                                report.new += 1
        if heartbeat and report.crawled % 10 == 0:
            heartbeat({"crawled": report.crawled, "changed": len(report.changed_doc_ids)})

    await rt.store.touch_documents(cfg.name, unchanged, run_id)
    report.finished_at = utcnow()
    return report


def embedding_groups(texts: Sequence[str], max_passages: int, max_chars: int) -> Iterator[Sequence[str]]:
    """Consecutive passages for one embedding request each. Passages differ tenfold in length, and on a CPU the time
    grows with the text: 32 table passages of 4,300 characters took about 5 minutes against a limit of 3, so every
    retry failed and the document was never searchable (2 Jan 2027). A passage over the limit goes alone."""
    start = chars = 0
    for i, text in enumerate(texts):
        if i > start and (i - start >= max(1, max_passages) or (max_chars and chars + len(text) > max_chars)):
            yield texts[start:i]
            start, chars = i, 0
        chars += len(text)
    if start < len(texts):
        yield texts[start:]


async def index_documents(rt: DocumentRuntime, corpus_name: str, doc_ids: Sequence[str], version: int, *,
                          heartbeat: Optional[Heartbeat] = None) -> IndexReport:
    cfg = await rt.corpus(corpus_name)
    report = IndexReport(corpus=cfg.name, version=version)
    for doc_id in doc_ids:
        doc = await rt.store.load_document(cfg.name, doc_id)
        if doc is None or doc.status == DocumentStatus.WITHDRAWN or doc.attributes.get("duplicate_of"):
            report.skipped += 1
            continue
        try:
            chunks = chunk_document(doc, cfg.chunking, cfg.embedding.max_input_tokens)
            if not chunks:
                await rt.store.mark_indexed(cfg.name, version, doc_id, 0)   # nothing to index: not pending again
                report.skipped += 1
                continue
            embeddings = []
            for group in embedding_groups([c.embed_text for c in chunks], cfg.embedding.batch_size,
                                          cfg.embedding.batch_chars):
                embeddings.extend(await rt.embedder.embed_passages(group))
            if any(f.rules for f in cfg.facets):     # the rules may have changed while this document was embedded
                now = await rt.store.load_document(cfg.name, doc_id)
                for c in chunks if now else ():
                    c.facets = dict(now.facets)
            report.chunks += await rt.store.replace_document_chunks(cfg.name, version, doc_id, chunks, embeddings)
            report.documents += 1
        except Exception as e:
            logger.exception("index %s/%s failed", cfg.name, doc_id)
            report.failed.append(f"{doc_id}: {str(e) or type(e).__name__}"[:300])     # a timeout has no text
            report.failed_ids.append(doc_id)
        if heartbeat:
            heartbeat({"indexed": report.documents, "chunks": report.chunks})
    return report


async def index_pending(rt: DocumentRuntime, corpus_name: str, version: int, *, source_id: Optional[str] = None,
                        limit: Optional[int] = None, batch: int = 16, skip: Collection[str] = (),
                        heartbeat: Optional[Heartbeat] = None) -> IndexReport:
    """Index every document `version` lacks or holds at an older content hash (optionally one source, at most
    `limit`), except the document ids in `skip`. Safe to repeat: a document indexed once is not pending again until
    its content changes."""
    cfg = await rt.corpus(corpus_name)
    total = IndexReport(corpus=cfg.name, version=version)
    skip = set(skip)
    pending = [d for d in await rt.store.unindexed_document_ids(cfg.name, version, source_id,
                                                                limit + len(skip) if limit else None)
               if d not in skip][:limit or None]
    for i in range(0, len(pending), max(1, batch)):
        r = await index_documents(rt, cfg.name, pending[i:i + batch], version, heartbeat=heartbeat)
        total.documents += r.documents
        total.chunks += r.chunks
        total.skipped += r.skipped
        total.failed.extend(r.failed)
        total.failed_ids.extend(r.failed_ids)
    return total


async def withdraw_missing(rt: DocumentRuntime, corpus_name: str, source_id: str, run_id: str) -> List[str]:
    """Withdraw documents the source no longer has and take them out of the live index."""
    cfg = await rt.corpus(corpus_name)
    withdrawn = await rt.store.mark_missing(cfg.name, source_id, run_id,
                                            withdraw_after=cfg.crawl.withdraw_after_missed_runs)
    live = await rt.store.live_version(cfg.name)
    if live:
        for doc_id in withdrawn:
            await rt.store.delete_document_chunks(cfg.name, live.version, doc_id)
    return withdrawn


async def create_build_version(rt: DocumentRuntime, corpus_name: str, notes: str = "") -> IndexVersion:
    cfg = await rt.corpus(corpus_name)
    await rt.store.ensure_corpus(cfg.name, cfg.model_dump(mode="json", exclude={"sources"}))
    return await rt.store.create_version(cfg.name, embed_model=cfg.embedding.model, dim=cfg.embedding.dim,
                                         sparse_dim=cfg.embedding.sparse_dim if cfg.embedding.sparse else 0,
                                         notes=notes)


async def promote_version(rt: DocumentRuntime, corpus_name: str, version: int) -> IndexVersion:
    return await rt.store.promote(corpus_name, version)


async def rollback_version(rt: DocumentRuntime, corpus_name: str) -> IndexVersion:
    return await rt.store.rollback(corpus_name)
