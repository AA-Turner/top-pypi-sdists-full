"""Licence names and licence files, normalised to SPDX ids.

:func:`spdx_id` reads a declared name (``apache-2.0``, ``CC BY-NC-ND 4.0``, a
Creative Commons long title); :func:`identify` reads a licence file's text.
Neither guesses: an unknown name or text is ``None``.
"""

from __future__ import annotations

import re

CC_VERSIONS = ("1.0", "2.0", "2.5", "3.0", "4.0")

#: The SPDX ids a licence is normalised to.
SPDX = (
    ["MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "BSD-3-Clause-Clear"]
    + ["ISC", "Unlicense", "CC0-1.0", "MPL-2.0", "EPL-1.0", "EPL-2.0", "BSL-1.0"]
    + ["Artistic-2.0", "Zlib", "WTFPL", "AFL-3.0", "ECL-2.0", "OSL-3.0", "PDDL-1.0"]
    + ["EUPL-1.1", "EUPL-1.2", "ODbL-1.0", "ODC-By-1.0", "LPPL-1.3c", "OpenSSL"]
    + ["GPL-2.0", "GPL-3.0", "LGPL-2.1", "LGPL-3.0", "AGPL-3.0", "CDLA-Sharing-1.0"]
    + ["CDLA-Permissive-1.0", "CDLA-Permissive-2.0", "CC-BY-NC-ND-3.0-IGO"]
    + [
        f"CC-BY{kind}-{version}"
        for kind in ("", "-SA", "-ND", "-NC", "-NC-SA", "-NC-ND")
        for version in CC_VERSIONS
    ]
)

#: Free-text names, keyed as :func:`_key` reads them.
_ALIASES = {
    "apache-2": "Apache-2.0",
    "bsd-3": "BSD-3-Clause",
    "bsd-new": "BSD-3-Clause",
    "bsd-2": "BSD-2-Clause",
    "gpl-2": "GPL-2.0",
    "gpl-3": "GPL-3.0",
    "gpl-2.0-only": "GPL-2.0",
    "gpl-3.0-only": "GPL-3.0",
    "gnu-general-2.0": "GPL-2.0",
    "gnu-general-3.0": "GPL-3.0",
    "lgpl-2.1-only": "LGPL-2.1",
    "lgpl-3.0-only": "LGPL-3.0",
    "gnu-lesser-general-2.1": "LGPL-2.1",
    "gnu-lesser-general-3.0": "LGPL-3.0",
    "agpl-3.0-only": "AGPL-3.0",
    "gnu-affero-general-3.0": "AGPL-3.0",
    "mozilla-2.0": "MPL-2.0",
    "cc0": "CC0-1.0",
    "unlicense": "Unlicense",
}

#: Creative Commons long names, word by word, as their SPDX parts.
_CC_WORDS = {
    "creative": "",
    "commons": "cc",
    "attribution": "by",
    "noncommercial": "nc",
    "noderivatives": "nd",
    "noderivs": "nd",
    "sharealike": "sa",
}
_FILLER = frozenset({"the", "license", "licence", "version", "international", "public"})

#: A LICENSE file's text, matched to its SPDX id; the first match wins.
_FINGERPRINTS = (
    (r"apache license\W+version 2\.0", "Apache-2.0"),
    (r"permission is hereby granted, free of charge", "MIT"),
    (r"gnu affero general public license\W+version 3", "AGPL-3.0"),
    (r"gnu lesser general public license\W+version 3", "LGPL-3.0"),
    (r"gnu lesser general public license\W+version 2\.1", "LGPL-2.1"),
    (r"gnu general public license\W+version 3", "GPL-3.0"),
    (r"gnu general public license\W+version 2", "GPL-2.0"),
    (r"mozilla public license,? (?:version|v\.?) ?2\.0", "MPL-2.0"),
    (r"free and unencumbered software released into the public domain", "Unlicense"),
    (r"neither the name of .{0,200}may be used to endorse", "BSD-3-Clause"),
    (r"redistribution and use in source and binary forms", "BSD-2-Clause"),
)
_CC_TITLE = re.compile(
    r"\b(attribution(?:[-\s](?:noncommercial|noderivatives|noderivs|sharealike))*)"
    r"(?:\s+(\d\.\d))?",
    re.IGNORECASE,
)
#: Two-word spellings, joined before a name is keyed.
_JOINED = (
    (r"\bno[\s_-]*deriv(?:ative)?s\b", "noderivatives"),
    (r"\bnon[\s_-]*commercial\b", "noncommercial"),
    (r"\bshare[\s_-]*alike\b", "sharealike"),
    (r"\bcreative[\s_-]*commons\b", "commons"),
)
#: What makes a name Creative Commons: never a bare ``attribution`` or ``share alike``.
_CC_MARKER = re.compile(r"\bcc\b|creative[\s_-]*commons|creativecommons\.org", re.I)
#: The short form with no marker, ``by-nc-nd``: a leading ``by`` and an element.
_BY_ELEMENTS = re.compile(r"\s*by[\s_-]+(?:nc|nd|sa)\b", re.I)
#: A Creative Commons URL, the form its own licence texts and most LICENSE files use:
#: ``licenses/<elements>/[<version>/]``, or CC0's ``publicdomain/zero/<version>``.
_CC_URL = re.compile(
    r"creativecommons\.org/(?:licenses/(by(?:-(?:nc|nd|sa))*)(?![a-z-])"
    r"(?:/(\d\.\d))?|publicdomain/zero/(\d\.\d))",
    re.I,
)
#: A Creative Commons licence's elements after ``BY``, in SPDX order.
CC_ELEMENTS = ("nc", "nd", "sa")


def _key(text: str) -> str:
    """``text`` as one lowercase, hyphenated key without filler words."""
    text = text.lower()
    for pattern, joined in _JOINED:
        text = re.sub(pattern, joined, text)
    words = re.findall(r"[a-z0-9]+(?:\.[0-9]+)*[a-z]?", text)
    words = [re.sub(r"^v(?=\d)", "", word) for word in words]
    words = [_CC_WORDS.get(word, word) for word in words if word not in _FILLER]
    return "-".join(word for word in words if word)


_BY_KEY = {_key(spdx): spdx for spdx in SPDX} | _ALIASES


def cc_urls(text: str) -> list[str]:
    """The licence each Creative Commons URL in ``text`` names, as written in SPDX
    form: ``CC-BY-NC-ND-4.0``, ``CC-BY-ND`` without a version, ``CC0-1.0``."""
    named: list[str] = []
    for url in _CC_URL.finditer(text or ""):
        elements, version, zero = url.groups()
        if zero:
            named.append(f"CC0-{zero}")
        else:
            named.append(
                "-".join(["CC", elements.upper(), *([version] if version else [])])
            )
    return named


def spdx_id(text: str) -> str | None:
    """The SPDX id ``text`` names (``"apache-2.0"``, ``"CC BY-NC-ND 4.0"``, a
    Creative Commons URL), else ``None``."""
    urls = cc_urls(text)
    return _BY_KEY.get(_key(urls[0] if urls else text))


def cc_family(text: str | None, marked: bool = False) -> str | None:
    """The Creative Commons family ``text`` names, any version or port, else ``None``.

    ``"CC BY-NC-ND"``, ``"cc-by-nc-nd-3.0-igo"`` and the long title are all
    ``"CC-BY-NC-ND"``. Only a name carrying :data:`_CC_MARKER`, or ``by`` and an
    element (``by-nc-nd``), is one; ``marked`` says the text around it carries it.
    """
    text = text or ""
    urls = cc_urls(text)
    if urls:
        text = urls[0].replace("CC0", "cc0")
    if not (marked or _CC_MARKER.search(text) or _BY_ELEMENTS.match(text)):
        return None
    words = _key(text).split("-")
    elements = [element for element in CC_ELEMENTS if element in words]
    if not elements and "by" not in words:
        return None
    return "-".join(["CC", "BY", *(element.upper() for element in elements)])


_CC_MENTION = re.compile(
    r"\b(?:cc|creative[\s_-]*commons)\b[\s_-]*"
    r"(?:(?:attribution|by|non[\s_-]*commercial|nc|no[\s_-]*deriv(?:ative)?s|nd"
    r"|share[\s_-]*alike|sa)(?![a-z])[\s_-]*)+"
    r"|\battribution(?:[\s_-]+(?:non[\s_-]*commercial|no[\s_-]*deriv(?:ative)?s"
    r"|share[\s_-]*alike))+",
    re.IGNORECASE,
)


def cc_families_in(text: str) -> set[str]:
    """Every Creative Commons family a longer text names, wherever it names it.

    A title without a marker counts only in a text that carries one elsewhere.
    """
    marked = bool(_CC_MARKER.search(text))
    mentions = [m.group(0) for m in _CC_MENTION.finditer(text)] + cc_urls(text)
    return {family for mention in mentions if (family := cc_family(mention, marked))}


def identify(text: str) -> str | None:
    """The SPDX id, else the Creative Commons family, a licence file's text is."""
    flat = " ".join(text[:20000].split()).lower()
    for pattern, spdx in _FINGERPRINTS:
        if re.search(pattern, flat):
            return spdx
    if not _CC_MARKER.search(flat):
        return None
    for title in _CC_TITLE.finditer(flat):
        if title.group(1) != "attribution" or title.group(2):
            named = f"cc {title.group(1)} {title.group(2) or ''}"
            return spdx_id(named) or cc_family(named)
    urls = cc_urls(flat)
    return (spdx_id(urls[0]) or cc_family(urls[0])) if urls else None
