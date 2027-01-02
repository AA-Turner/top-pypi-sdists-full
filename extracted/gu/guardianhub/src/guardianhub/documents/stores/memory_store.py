"""A KnowledgeStore in process memory, with the same behaviour as the pgvector store: for tests, local runs and
demos without a database. Not for production (no persistence, linear scans).
"""

from __future__ import annotations

import math
from collections import defaultdict
from datetime import datetime, timezone
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from guardianhub.documents.labels import BY_HAND
from guardianhub.documents.models import (
    Chunk, DocumentRecord, DocumentStatus, Embedding, Hit, IndexStatus, IndexVersion, SearchQuery,
)
from guardianhub.documents.stores.pgvector_store import keyword_terms
from guardianhub.documents.text import hamming, words


def _cos(a: Sequence[float], b: Sequence[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a)) or 1.0
    nb = math.sqrt(sum(y * y for y in b)) or 1.0
    return dot / (na * nb)


class MemoryStore:
    def __init__(self):
        self.corpora: Dict[str, dict] = {}
        self.docs: Dict[Tuple[str, str], dict] = {}            # (corpus, doc_id) -> {"doc", "etag", ...}
        self.versions: Dict[Tuple[str, int], IndexVersion] = {}
        self.chunks: Dict[Tuple[str, int], Dict[str, Tuple[Chunk, Embedding, bool]]] = defaultdict(dict)
        self.indexed: Dict[Tuple[str, int, str], str] = {}     # (corpus, version, doc_id) -> content hash indexed

    async def ensure_schema(self) -> None:
        return None

    async def ensure_corpus(self, corpus: str, profile: dict) -> None:
        c = self.corpora.setdefault(corpus, {"live": None, "previous": None})
        c["profile"] = profile

    # documents
    async def known_documents(self, corpus: str, source_id: str) -> Dict[str, dict]:
        return {e["doc"].url: {"doc_id": e["doc"].doc_id, "content_hash": e["doc"].content_hash, "etag": e["etag"],
                               "last_modified": e["last_modified"], "status": e["doc"].status.value,
                               "missed_runs": e["missed"],
                               "raw_hash": str(e["doc"].attributes.get("raw_hash") or ""),
                               "duplicate": bool(e["doc"].attributes.get("duplicate_of")),
                               "by_hand": dict(e["doc"].attributes.get(BY_HAND) or {})}
                for (c, _), e in self.docs.items() if c == corpus and e["doc"].source_id == source_id}

    async def save_document(self, doc: DocumentRecord, *, etag: str = "", last_modified: str = "",
                            run_id: str = "") -> None:
        self.docs[(doc.corpus, doc.doc_id)] = {"doc": doc.model_copy(deep=True), "etag": etag,
                                               "last_modified": last_modified, "run": run_id, "missed": 0}

    async def touch_documents(self, corpus: str, doc_ids: Iterable[str], run_id: str) -> None:
        for d in doc_ids:
            e = self.docs.get((corpus, d))
            if e:
                e["run"], e["missed"] = run_id, 0

    async def load_document(self, corpus: str, doc_id: str) -> Optional[DocumentRecord]:
        e = self.docs.get((corpus, doc_id))
        return e["doc"].model_copy(deep=True) if e else None

    async def labelled_documents(self, corpus: str, source_id: Optional[str] = None) -> List[dict]:
        return [{"doc_id": d, "source_id": e["doc"].source_id, "url": e["doc"].url, "title": e["doc"].title,
                 "facets": dict(e["doc"].facets), "by_hand": dict(e["doc"].attributes.get(BY_HAND) or {})}
                for (c, d), e in self.docs.items() if c == corpus and e["doc"].status != DocumentStatus.WITHDRAWN
                and (source_id is None or e["doc"].source_id == source_id)]

    async def set_facets(self, corpus: str, facets: Dict[str, Dict[str, List[str]]]) -> None:
        for doc_id, values in facets.items():
            e = self.docs.get((corpus, doc_id))
            if e:
                e["doc"].facets = dict(values)
        for (c, _), part in self.chunks.items():
            for ch, _emb, _sup in part.values() if c == corpus else ():
                if ch.doc_id in facets:
                    ch.facets = dict(facets[ch.doc_id])

    async def set_label_by_hand(self, corpus: str, doc_id: str, name: str, value: Optional[str]) -> bool:
        e = self.docs.get((corpus, doc_id))
        if not e:
            return False
        kept = {k: v for k, v in (e["doc"].attributes.get(BY_HAND) or {}).items() if k != name}
        e["doc"].attributes[BY_HAND] = {**kept, name: value} if value else kept
        return True

    async def find_near_duplicate(self, corpus: str, simhash: int, *, exclude_doc_id: str,
                                  max_distance: int = 3) -> Optional[str]:
        if not simhash:
            return None
        best = None
        for (c, d), e in self.docs.items():
            doc = e["doc"]
            if (c != corpus or d == exclude_doc_id or doc.status != DocumentStatus.ACTIVE
                    or doc.attributes.get("duplicate_of")):
                continue
            dist = hamming(doc.simhash, simhash)
            if dist <= max_distance and (best is None or dist < best[0]):
                best = (dist, d)
        return best[1] if best else None

    async def mark_missing(self, corpus: str, source_id: str, run_id: str, *, withdraw_after: int) -> List[str]:
        out = []
        for (c, d), e in self.docs.items():
            doc = e["doc"]
            if c != corpus or doc.source_id != source_id or doc.status == DocumentStatus.WITHDRAWN:
                continue
            if e["run"] != run_id:
                e["missed"] += 1
            if e["missed"] >= withdraw_after:
                doc.status = DocumentStatus.WITHDRAWN
                out.append(d)
        return out

    async def active_document_ids(self, corpus: str, source_id: Optional[str] = None) -> List[str]:
        return sorted(d for (c, d), e in self.docs.items()
                      if c == corpus and e["doc"].status != DocumentStatus.WITHDRAWN
                      and not e["doc"].attributes.get("duplicate_of")
                      and (source_id is None or e["doc"].source_id == source_id))

    async def unindexed_document_ids(self, corpus: str, version: int, source_id: Optional[str] = None,
                                     limit: Optional[int] = None) -> List[str]:
        out = [d for d in await self.active_document_ids(corpus, source_id)
               if self.indexed.get((corpus, version, d)) != self.docs[(corpus, d)]["doc"].content_hash]
        return out[:limit] if limit else out

    async def mark_indexed(self, corpus: str, version: int, doc_id: str, chunks: int = 0) -> None:
        e = self.docs.get((corpus, doc_id))
        if e:
            self.indexed[(corpus, version, doc_id)] = e["doc"].content_hash

    async def ensure_live_version(self, corpus: str, *, embed_model: str, dim: int, sparse_dim: int = 0,
                                  notes: str = "first build") -> IndexVersion:
        live = await self.live_version(corpus)
        if live:
            return live
        v = await self.create_version(corpus, embed_model=embed_model, dim=dim, sparse_dim=sparse_dim, notes=notes)
        return await self.promote(corpus, v.version)

    # versions
    async def create_version(self, corpus: str, *, embed_model: str, dim: int, sparse_dim: int = 0,
                             notes: str = "") -> IndexVersion:
        n = max([v for (c, v) in self.versions if c == corpus], default=0) + 1
        iv = IndexVersion(corpus=corpus, version=n, status=IndexStatus.BUILDING, embed_model=embed_model, dim=dim,
                          sparse_dim=sparse_dim, created_at=datetime.now(timezone.utc), notes=notes)
        self.versions[(corpus, n)] = iv
        return iv.model_copy()

    async def live_version(self, corpus: str) -> Optional[IndexVersion]:
        live = (self.corpora.get(corpus) or {}).get("live")
        return self.versions[(corpus, live)].model_copy() if live else None

    async def list_versions(self, corpus: str) -> List[IndexVersion]:
        return [v.model_copy() for (c, _), v in sorted(self.versions.items()) if c == corpus]

    async def promote(self, corpus: str, version: int) -> IndexVersion:
        iv = self.versions[(corpus, version)]
        if iv.status == IndexStatus.FAILED:
            raise ValueError("a failed version cannot go live")
        c = self.corpora.setdefault(corpus, {"live": None, "previous": None})
        if c["live"] != version:
            if c["live"]:
                self.versions[(corpus, c["live"])].status = IndexStatus.RETIRED
            c["previous"], c["live"] = c["live"], version
            iv.status, iv.promoted_at = IndexStatus.LIVE, datetime.now(timezone.utc)
        return iv.model_copy()

    async def rollback(self, corpus: str) -> IndexVersion:
        prev = (self.corpora.get(corpus) or {}).get("previous")
        if not prev:
            raise ValueError("no previous index version")
        return await self.promote(corpus, prev)

    async def drop_version(self, corpus: str, version: int) -> None:
        if (self.corpora.get(corpus) or {}).get("live") == version:
            raise ValueError("cannot drop the live version")
        self.versions.pop((corpus, version), None)
        self.chunks.pop((corpus, version), None)

    async def mark_version(self, corpus: str, version: int, status: IndexStatus) -> None:
        self.versions[(corpus, version)].status = status

    # chunks
    async def replace_document_chunks(self, corpus: str, version: int, doc_id: str,
                                      chunks: Sequence[Chunk], embeddings: Sequence[Embedding]) -> int:
        part = self.chunks[(corpus, version)]
        for cid in [cid for cid, (ch, _, _) in part.items() if ch.doc_id == doc_id]:
            del part[cid]
        for ch, emb in zip(chunks, embeddings):
            part[ch.chunk_id] = (ch.model_copy(deep=True), emb, False)
        self.versions[(corpus, version)].chunk_count = len(part)
        await self.mark_indexed(corpus, version, doc_id, len(chunks))
        return len(chunks)

    async def delete_document_chunks(self, corpus: str, version: int, doc_id: str) -> int:
        part = self.chunks[(corpus, version)]
        gone = [cid for cid, (ch, _, _) in part.items() if ch.doc_id == doc_id]
        for cid in gone:
            del part[cid]
        self.versions[(corpus, version)].chunk_count = len(part)
        self.indexed.pop((corpus, version, doc_id), None)
        return len(gone)

    async def set_superseded(self, corpus: str, version: int, doc_id: str, superseded: bool) -> None:
        part = self.chunks[(corpus, version)]
        for cid, (ch, emb, _) in list(part.items()):
            if ch.doc_id == doc_id:
                part[cid] = (ch, emb, superseded)

    def _candidates(self, q: SearchQuery, version: IndexVersion):
        for ch, emb, sup in self.chunks[(q.corpus, version.version)].values():
            if sup and not q.include_superseded:
                continue
            if any(not set(vals) & set(ch.facets.get(name, [])) for name, vals in (q.filters or {}).items() if vals):
                continue
            if q.published_after and (not ch.published_at or ch.published_at < q.published_after):
                continue
            if q.published_before and (not ch.published_at or ch.published_at > q.published_before):
                continue
            yield ch, emb, sup

    async def search_dense(self, query: SearchQuery, version: IndexVersion, vector: List[float], k: int) -> List[Hit]:
        scored = [(_cos(vector, emb.dense), ch, sup) for ch, emb, sup in self._candidates(query, version)]
        scored.sort(key=lambda t: -t[0])
        return [Hit(chunk=ch, scores={"dense": s}, superseded=sup) for s, ch, sup in scored[:k]]

    async def search_sparse(self, query: SearchQuery, version: IndexVersion, weights: Dict[int, float],
                            k: int) -> List[Hit]:
        if not weights:
            return []
        scored = [(sum(w * emb.sparse.get(i, 0.0) for i, w in weights.items()), ch, sup)
                  for ch, emb, sup in self._candidates(query, version)]
        scored = [t for t in scored if t[0] > 0]
        scored.sort(key=lambda t: -t[0])
        return [Hit(chunk=ch, scores={"sparse": s}, superseded=sup) for s, ch, sup in scored[:k]]

    async def search_keyword(self, query: SearchQuery, version: IndexVersion, k: int,
                             text_config: str = "simple") -> List[Hit]:
        terms = set(keyword_terms(query.text))
        if not terms:
            return []
        scored = []
        for ch, emb, sup in self._candidates(query, version):
            body = [w.lower() for w in words(" ".join([ch.title] + ch.heading_path + [ch.text]))]
            matched = terms & set(body)
            if matched:
                scored.append((len(matched) / (1.0 + math.log(1 + len(body))), ch, sup))
        scored.sort(key=lambda t: -t[0])
        return [Hit(chunk=ch, scores={"keyword": s}, superseded=sup) for s, ch, sup in scored[:k]]
