import re
from abc import abstractmethod
from typing import Any, Protocol, runtime_checkable

from mistralai.search.toolkit.ingestion.errors import HtmlConversionError

DEFAULT_IGNORE_TAGS: list[str] = [
    "head",
    "header",
    "script",
    "style",
    "title",
    "footer",
    "form",
    "button",
    "nav",
    "iframe",
]

DEFAULT_IGNORE_IDS: list[str] = ["footer", "sidebar", "cookie", "metadata"]

DEFAULT_IGNORE_CLASSES: list[str] = [
    "footer",
    "^ad-",
    "^ad_",
    "^menu$",
    "^newsletter$",
    "^metadata$",
    "^muted$",
    "vot(e|ing)",
]


@runtime_checkable
class HtmlToMarkdownConverter(Protocol):
    """Converts an HTML string to Markdown."""

    @abstractmethod
    def convert(self, html: str) -> str:
        raise NotImplementedError


def _detect_code_language(pre: Any) -> str:
    """Extract language hint from ``<pre><code class="language-xxx">``."""
    code = pre.find("code")
    if code is None:
        return ""
    for cls in code.get("class") or []:
        for prefix in ("language-", "lang-", "highlight-"):
            if cls.startswith(prefix):
                return str(cls[len(prefix) :])
    return ""


_FENCED_BLOCK_RE = re.compile(r"(```[^\n]*\n.*?\n```)", re.DOTALL)


def _normalize_blanks(md: str) -> str:
    """Post-process whitespace conventions.

    Rewrites are skipped inside fenced code blocks so that code content
    (e.g. lines starting with ``#``) is not altered.
    """
    # Collapse 3+ consecutive newlines to exactly 2 (one blank line)
    md = re.sub(r"\n{3,}", "\n\n", md)
    # Ensure blank line before ATX headings that abut text — but only
    # outside fenced code blocks.
    parts = _FENCED_BLOCK_RE.split(md)
    for i, part in enumerate(parts):
        if not part.startswith("```"):
            parts[i] = re.sub(r"(\S)\n(#{1,6} )", r"\1\n\n\2", part)
    return "".join(parts)


def _build_stripping_converter_cls(
    base_cls: type,
    ignore_tags: list[str],
    ignore_ids: set[str],
    ignore_class_patterns: list[re.Pattern[str]],
) -> type:
    """Build a MarkdownConverter subclass with opinionated defaults.

    - Fully removes ignored tags and their content (markdownify's ``strip``
      only removes tag markup but keeps child text).
    - Strips elements whose ``id`` matches *ignore_ids* (literal).
    - Strips elements that carry a CSS class matching any of
      *ignore_class_patterns* (regex via ``re.search``).
    - Uses ``*`` bullets at all depths, not ``*+-`` cycling.
    - Consistent list indentation (``*   `` / ``1.  ``).
    - Detects code-fence language from ``<code class="language-xxx">``.
    - Trims whitespace inside ``<pre>`` blocks.
    - Uses ``* * *`` for ``<hr>``.
    """

    _ignore_ids = ignore_ids
    _ignore_class_patterns = ignore_class_patterns

    class _StrippingConverter(base_cls):
        # -- ID / class filtering ----------------------------------------------

        def process_tag(self, node: Any, parent_tags: set[str] | None = None) -> str:
            if parent_tags is None:
                parent_tags = set()
            if hasattr(node, "get"):
                node_id = node.get("id")
                if node_id and node_id in _ignore_ids:
                    return ""
                node_classes = node.get("class")
                if node_classes:
                    for cls in node_classes:
                        for pattern in _ignore_class_patterns:
                            if pattern.search(cls):
                                return ""
            result: str = super().process_tag(node, parent_tags=parent_tags)
            return result

        # -- List items --------------------------------------------------------

        def convert_li(self, el: Any, text: str, parent_tags: set[str]) -> str:
            parent = el.parent
            if parent is not None and parent.name == "ol":
                start = 1
                if parent.get("start") and str(parent.get("start")).isnumeric():
                    start = int(parent.get("start"))
                li_index = sum(1 for c in el.previous_siblings if getattr(c, "name", None) == "li")
                bullet = "%d." % (start + li_index)
            else:
                depth = -1
                walker = el
                while walker:
                    if getattr(walker, "name", None) == "ul":
                        depth += 1
                    walker = getattr(walker, "parent", None)
                bullets = self.options.get("bullets", "*")
                bullet = bullets[depth % len(bullets)]

            # "*   " (3 spaces) for unordered, "1.  " (2 spaces) for ordered
            bullet_str = bullet + ("  " if bullet.endswith(".") else "   ")
            text = (text or "").strip()
            indent = " " * len(bullet_str)
            text = re.sub(r"\n", "\n" + indent, text)
            return "\n" + bullet_str + text + "\n"

        # -- Code blocks: trim whitespace, detect language ---------------------

        def convert_pre(self, el: Any, text: str, parent_tags: set[str]) -> str:
            if not text:
                return ""
            code_language = self.options.get("code_language", "")
            cb = self.options.get("code_language_callback")
            if cb:
                code_language = cb(el) or code_language
            return "\n```%s\n%s\n```\n" % (code_language, text.strip("\n"))

        # -- Horizontal rules -------------------------------------------------

        def convert_hr(self, el: Any, text: str, parent_tags: set[str]) -> str:
            return "\n\n* * *\n\n"

    # Dynamically add convert_<tag> methods that discard the entire subtree
    for tag in ignore_tags:
        setattr(
            _StrippingConverter,
            f"convert_{tag}",
            staticmethod(lambda el, text, parent_tags: ""),
        )

    return _StrippingConverter


class MarkdownifyConverter:
    """Converter backed by the ``markdownify`` library.

    Produces clean markdown with opinionated defaults:

    - ATX-style headings (``# Heading``)
    - ``*`` bullets (no cycling)
    - Consistent list indentation (``*   `` / ``1.  ``)
    - Code fence language detection from ``<code class="language-xxx">``
    - Full subtree stripping for ignored tags
    - ``* * *`` horizontal rules

    Raises ``ImportError`` at construction time when ``markdownify`` is not
    installed.
    """

    def __init__(
        self,
        *,
        ignore_tags: list[str] | None = None,
        ignore_ids: list[str] | None = None,
        ignore_classes: list[str] | None = None,
        escape_misc: bool = True,
    ) -> None:
        try:
            from markdownify import MarkdownConverter as _MarkdownConverter
        except ImportError:
            raise ImportError(
                "markdownify is required for MarkdownifyConverter. "
                "Install it with: uv add mistralai-search-toolkit[html-converter-markdownify]"
            )

        self._ignore_tags = ignore_tags if ignore_tags is not None else list(DEFAULT_IGNORE_TAGS)
        self._ignore_ids = set(ignore_ids if ignore_ids is not None else DEFAULT_IGNORE_IDS)
        ignore_classes_list = ignore_classes if ignore_classes is not None else DEFAULT_IGNORE_CLASSES
        self._ignore_class_patterns = [re.compile(p) for p in ignore_classes_list]
        converter_cls = _build_stripping_converter_cls(
            _MarkdownConverter,
            self._ignore_tags,
            self._ignore_ids,
            self._ignore_class_patterns,
        )
        self._converter = converter_cls(
            heading_style="atx",
            bullets="*",
            keep_inline_images_in=["td", "th", "a"],
            code_language_callback=_detect_code_language,
            sup_symbol="^",
            sub_symbol="~",
            escape_misc=escape_misc,
        )

    def convert(self, html: str) -> str:
        try:
            result: str = self._converter.convert(html)
        except Exception as e:
            raise HtmlConversionError("Failed to convert HTML to Markdown") from e
        result = _normalize_blanks(result)
        return result.strip()


def get_default_converter() -> MarkdownifyConverter:
    """Return a :class:`MarkdownifyConverter` with default options."""
    return MarkdownifyConverter()


__all__ = [
    "DEFAULT_IGNORE_CLASSES",
    "DEFAULT_IGNORE_IDS",
    "DEFAULT_IGNORE_TAGS",
    "HtmlToMarkdownConverter",
    "MarkdownifyConverter",
    "get_default_converter",
]
