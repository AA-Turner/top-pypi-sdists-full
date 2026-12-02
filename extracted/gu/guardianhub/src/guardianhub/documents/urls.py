"""URL rules shared by the web gateway (crawling) and its callers: canonical form, a source's domains and
include / exclude rules, document links, sitemaps. Pure functions, no network.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from typing import Iterable, List, Optional, Set, Tuple
from urllib.parse import parse_qsl, urlencode, urljoin, urlsplit, urlunsplit

from guardianhub.documents.models import SourceSpec

DOCUMENT_TYPES = (".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx", ".odt", ".ods", ".odp", ".csv", ".rtf")
_TRACKING = re.compile(r"^(utm_\w+|fbclid|gclid|mc_cid|mc_eid|_ga|sessionid|phpsessid|jsessionid)$", re.I)


def canonical_url(url: str) -> str:
    """Lowercase scheme and host, no fragment, no tracking parameters, no default port, no trailing slash (except
    the root), sorted query. Two links to the same page give the same document id."""
    parts = urlsplit(url.strip())
    scheme = (parts.scheme or "https").lower()
    host = (parts.hostname or "").lower()
    if parts.port and not ((scheme == "http" and parts.port == 80) or (scheme == "https" and parts.port == 443)):
        host = f"{host}:{parts.port}"
    path = re.sub(r"/{2,}", "/", parts.path or "/")
    if len(path) > 1 and path.endswith("/"):
        path = path[:-1]
    query = urlencode(sorted((k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True)
                             if not _TRACKING.match(k)))
    return urlunsplit((scheme, host, path, query, ""))


def source_domains(source: SourceSpec) -> Set[str]:
    if source.allowed_domains:
        return {d.lower().lstrip(".") for d in source.allowed_domains}
    return {(urlsplit(s).hostname or "").lower() for s in source.seeds if s}


def in_domains(url: str, domains: Set[str]) -> bool:
    host = (urlsplit(url).hostname or "").lower()
    return any(host == d or host.endswith("." + d) for d in domains)


def allowed(url: str, source: SourceSpec, domains: Optional[Set[str]] = None) -> bool:
    """In the source's domains, matching an include rule (if any) and no exclude rule."""
    if not url.lower().startswith(("http://", "https://")):
        return False
    if not in_domains(url, domains if domains is not None else source_domains(source)):
        return False
    if source.include and not any(re.search(p, url) for p in source.include):
        return False
    return not any(re.search(p, url) for p in source.exclude)


def is_document_link(url: str, types: Iterable[str] = DOCUMENT_TYPES) -> bool:
    path = urlsplit(url).path.lower()
    return any(path.endswith(t) for t in types)


def parse_sitemap(xml_text: str) -> Tuple[List[str], List[str]]:
    """(page URLs, nested sitemap URLs) from a sitemap or sitemap index."""
    try:
        root = ET.fromstring(xml_text.encode("utf-8") if isinstance(xml_text, str) else xml_text)
    except ET.ParseError:
        return [], []
    tag = root.tag.split("}")[-1]
    locs = [el.text.strip() for el in root.iter() if el.tag.split("}")[-1] == "loc" and el.text]
    return ([], locs) if tag == "sitemapindex" else (locs, [])


def absolute_links(base: str, hrefs: Iterable[str]) -> List[str]:
    """Absolute http(s) URLs for a page's hrefs (mailto:, tel:, javascript: and fragments dropped)."""
    out: List[str] = []
    for href in hrefs:
        if href and not href.startswith(("mailto:", "tel:", "javascript:", "#")):
            out.append(urljoin(base, href))
    return out
