# Copyright © 2026 Contrast Security, Inc.
# See https://www.contrastsecurity.com/enduser-terms-0317a for more details.
"""
Assess response analysis: reflected xss and response scanning rules.

The response body is analyzed incrementally, one chunk at a time, so that streaming
responses never need to be held in memory in their entirety. Callers that already have
the full body (WSGI, aiohttp) feed it to the analyzer as a single chunk.
"""

from __future__ import annotations

import codecs
from collections import namedtuple
from html.parser import HTMLParser
from typing import TYPE_CHECKING

from contrast.agent import scope
from contrast.agent.assess.policy import trigger_policy
from contrast.agent.assess.rules.response.xss import is_safe_xss_content_type
from contrast.agent.assess.utils import is_tracked
from contrast.agent.settings import Settings
from contrast.utils.locale import DEFAULT_ENCODING
from contrast.utils.string_utils import ensure_string
from contrast_vendor import structlog as logging

if TYPE_CHECKING:
    from contrast.agent.context import ContrastContext, WebContext

logger = logging.getLogger("contrast")

Tag = namedtuple("Tag", ["type", "tag", "attrs", "snippet"], defaults=(None,))

# Number of characters of surrounding html reported on either side of a tag
SNIPPET_CONTEXT_CHARS = 50

# HTMLParser buffers any construct it hasn't finished parsing (an open tag, comment,
# or the contents of a <script> or <style> element). If a single construct exceeds
# this many characters, HTML analysis of the response is abandoned to bound memory.
MAX_PENDING_HTML_CHARS = 1024 * 1024


def analyze_response(context: ContrastContext, response, trigger_node) -> None:
    """
    Run reflected xss and response scanning rules on a response whose body is fully
    available, such as a WSGI or aiohttp response.

    The body is read out of scope, because some frameworks generate it lazily and we
    must not lose dataflow during that generation.
    """
    if response is None:
        return

    analyzer = ResponseAnalyzer(
        response.status_code, response.headers, trigger_node=trigger_node
    )
    if not analyzer.active:
        return

    with scope.pop_contrast_scope():
        body = response.body

    analyzer.feed(body)
    analyzer.finish(context)


def analyze_response_rules(context: ContrastContext, web_context: WebContext):
    """
    Run only the response scanning rules (not reflected xss) on a fully available
    response.
    """
    analyze_response(context, web_context.response, trigger_node=None)


class ResponseAnalyzer:
    """
    Incrementally analyzes a response for reflected xss and response scanning rules.

    Construct this as soon as the status code and headers are known, call `feed` with
    each body chunk, and call `finish` once the body is complete. No chunk is retained
    after `feed` returns. Only the tags that rules care about, plus a bounded amount of
    surrounding html for reporting, are kept.

    `feed` and `finish` must be called in contrast scope so that our own processing of
    the body (decoding, parsing) does not propagate dataflow.
    """

    def __init__(self, status_code: int, headers, trigger_node=None):
        self.status_code = status_code
        self.headers = headers
        self.content_type = headers.get("content-type", "")

        self._xss_trigger_node = (
            trigger_node
            if trigger_node is not None
            and not is_safe_xss_content_type(self.content_type)
            else None
        )

        self._rules = [
            rule
            for rule in Settings().enabled_response_rules()
            if rule.is_valid(status_code, self.content_type)
        ]
        self._decoder = None
        self._parser = None
        if self._rules:
            self._decoder = _get_incremental_decoder()
            if any(rule.inspects_body for rule in self._rules):
                self._parser = _StreamingBodyParser()

        self._saw_body = False
        self._parse_error = None
        self._html_incomplete = False
        self._finished = False

    @property
    def active(self) -> bool:
        """
        Whether any analysis applies to this response at all. When False, callers may
        skip reading the body entirely.
        """
        return self._xss_trigger_node is not None or bool(self._rules)

    def feed(self, chunk) -> None:
        if self._finished or not chunk:
            return

        if self._xss_trigger_node is not None:
            self._analyze_xss(chunk)

        if self._rules:
            self._feed_text(self._decode(chunk))

    def finish(self, context: ContrastContext) -> None:
        if self._finished:
            return
        self._finished = True

        if not self._rules:
            return

        if self._decoder is not None:
            self._feed_text(self._decode_final())

        if not self._saw_body:
            return

        form_tags, meta_tags = self._close_parser()

        if self._html_incomplete:
            rules = [rule for rule in self._rules if not rule.inspects_body]
        else:
            rules = self._rules

        logger.debug("Analyzing response rules", response_rules=rules)

        for rule in rules:
            violated, properties = rule.is_violated(self.headers, form_tags, meta_tags)
            if violated:
                rule.build_and_append_finding(properties, context)

    def _analyze_xss(self, chunk) -> None:
        """
        Reflected xss is a dataflow rule, so only chunks that carry tracked (untrusted)
        data can violate it. Each chunk carries its own slice of any taint ranges, so
        untrusted data that spans a chunk boundary is still seen. Repeated findings for
        the same dataflow are deduplicated by the trigger rule.
        """
        if not is_tracked(chunk):
            return

        from contrast.agent.policy import registry

        rule = registry.get_triggers_by_rule("reflected-xss")
        trigger_node, args = self._xss_trigger_node
        trigger_policy.apply(rule, [trigger_node], chunk, args)

    def _decode(self, chunk) -> str:
        if isinstance(chunk, str):
            return chunk
        if isinstance(chunk, (bytes, bytearray, memoryview)):
            if self._decoder is None:
                return ""
            try:
                return self._decoder.decode(chunk)
            except Exception:
                logger.debug("Failed to decode response body chunk")
                self._decoder = None
                return ""
        return ensure_string(chunk)

    def _decode_final(self) -> str:
        try:
            return self._decoder.decode(b"", final=True)
        except Exception:
            return ""

    def _feed_text(self, text: str) -> None:
        if not text:
            return
        self._saw_body = True

        if self._parser is None:
            return

        try:
            within_limit = self._parser.feed_text(text)
        except AssertionError as exc:
            self._parse_error = exc
            self._parser.stop()
            self._parser = _StoppedParser(self._parser)
            return

        if not within_limit:
            logger.debug(
                "Response body contains an unterminated html construct larger than "
                "the analysis limit; skipping html response rules",
                limit=MAX_PENDING_HTML_CHARS,
            )
            self._html_incomplete = True
            self._parser = _StoppedParser(self._parser)

    def _close_parser(self):
        parser = self._parser
        if parser is None:
            return [], []

        if self._parse_error is None:
            try:
                parser.close()
            except AssertionError as exc:
                self._parse_error = exc

        if self._parse_error is not None:
            # Invalid HTML throws assertion errors. HTMLParser doesn't expose an API
            # to disable these assertions.
            # We don't validate that the body is HTML, and the error can be ignored
            # if the body isn't HTML. If the body is HTML or we partially parsed
            # tags, throw the exception so that we can investigate the issue.
            if "html" in self.content_type:
                raise RuntimeError(
                    f"Failed to parse response body content_type={self.content_type!r}"
                ) from self._parse_error
            if parser.form_tags or parser.meta_tags:
                raise RuntimeError(
                    f"Partially parsed response body form_tags={parser.form_tags!r} "
                    f"meta_tags={parser.meta_tags!r}"
                ) from self._parse_error

        return parser.form_tags, parser.meta_tags


class TagSnippet:
    """
    The html surrounding a tag, used when reporting a finding: up to
    SNIPPET_CONTEXT_CHARS characters before the tag, the tag itself, and up to
    SNIPPET_CONTEXT_CHARS characters after it. The trailing context may arrive in later
    chunks, so it is filled in as the body streams.
    """

    __slots__ = ("end", "html", "remaining", "start")

    def __init__(self, html: str, start: int, end: int, remaining: int):
        self.html = html
        self.start = start
        self.end = end
        self.remaining = remaining

    def extend(self, text: str) -> None:
        if self.remaining <= 0:
            return
        added = text[: self.remaining]
        self.html += added
        self.remaining -= len(added)

    def __repr__(self):
        return f"TagSnippet(html={self.html!r}, start={self.start}, end={self.end})"


class _StreamingBodyParser(HTMLParser):
    """
    Collects <form> and <meta> tags from html fed in arbitrary pieces.

    Besides HTMLParser's own buffer of unparsed input, this keeps a small window of
    recently parsed text so that the html preceding a form tag can be reported. Absolute
    character offsets into the body are tracked so that tags can be located in that
    window.

    Some Python patch releases defer parsing in `HTMLParser.feed`, accumulating input in
    a private `_pending` list until enough has arrived. All pending input is joined into
    `rawdata` before any parsing happens, so while a tag is being parsed `rawdata` holds
    exactly the unparsed tail of the input. Between calls, unparsed input is `rawdata`
    plus anything still pending.
    """

    def __init__(self):
        super().__init__()
        self.form_tags = []
        self.meta_tags = []

        # total number of characters fed so far
        self._total = 0
        # recent text, beginning at absolute offset self._window_start
        self._window = ""
        self._window_start = 0
        # absolute offset of the start tag currently being parsed
        self._tag_start = 0
        self._pending_snippets: list[TagSnippet] = []

    def feed_text(self, text: str) -> bool:
        """
        Feed more of the body to the parser.

        Returns False if HTMLParser is buffering more unparsed input than
        MAX_PENDING_HTML_CHARS, in which case the caller should stop feeding this
        parser.
        """
        for snippet in self._pending_snippets:
            snippet.extend(text)
        self._pending_snippets = [s for s in self._pending_snippets if s.remaining > 0]

        self._window += text
        self._total += len(text)

        self.feed(text)

        unparsed = self._unparsed_len()
        keep_from = max(0, self._total - unparsed - SNIPPET_CONTEXT_CHARS)
        if keep_from > self._window_start:
            self._window = self._window[keep_from - self._window_start :]
            self._window_start = keep_from

        return unparsed <= MAX_PENDING_HTML_CHARS

    def _unparsed_len(self) -> int:
        pending = getattr(self, "_pending", None) or ()
        return len(self.rawdata) + sum(len(piece) for piece in pending)

    def stop(self):
        """Release buffered input. The parser must not be used afterwards."""
        self.rawdata = ""
        if getattr(self, "_pending", None):
            self._pending = []
            self._pending_len = 0
        self._window = ""
        self._pending_snippets = []

    def parse_starttag(self, i):
        # See the class docstring: during parsing, rawdata is the unparsed tail of
        # everything fed so far.
        self._tag_start = self._total - len(self.rawdata) + i
        return super().parse_starttag(i)

    def handle_starttag(self, tag, attrs):
        if tag == "form":
            text = self.get_starttag_text()
            self.form_tags.append(
                Tag(
                    type="form",
                    tag=text,
                    attrs=attrs,
                    snippet=self._build_snippet(self._tag_start, text),
                )
            )
        elif tag == "meta":
            self.meta_tags.append(
                Tag(type="meta", tag=self.get_starttag_text(), attrs=attrs)
            )

    def _build_snippet(self, tag_start: int, tag_text: str) -> TagSnippet:
        tag_end = tag_start + len(tag_text)
        html_start = max(0, tag_start - SNIPPET_CONTEXT_CHARS)
        html_end = tag_end + SNIPPET_CONTEXT_CHARS
        available_end = min(self._total, html_end)

        html = self._window[
            html_start - self._window_start : available_end - self._window_start
        ]
        snippet = TagSnippet(
            html=html,
            start=tag_start - html_start,
            end=tag_end - html_start,
            remaining=html_end - available_end,
        )
        if snippet.remaining > 0:
            self._pending_snippets.append(snippet)
        return snippet

    def error(self, message: str):
        """
        error is a method that should be overridden by a subclass to handle
        HTMLParser errors. In py3.10, it is no longer used and the parser
        will raise AssertionErrors instead. This method unifies the behavior
        across versions.
        """
        raise AssertionError(message)


class _StoppedParser:
    """
    Stand-in for a parser that will receive no more input, preserving the tags it had
    already collected.
    """

    def __init__(self, parser: _StreamingBodyParser):
        parser.stop()
        self.form_tags = parser.form_tags
        self.meta_tags = parser.meta_tags

    def feed_text(self, text: str) -> bool:
        return True

    def stop(self):
        pass

    def close(self):
        pass


def _get_incremental_decoder():
    try:
        return codecs.getincrementaldecoder(DEFAULT_ENCODING)(errors="ignore")
    except Exception:
        logger.debug(
            "WARNING: Failed to create decoder for encoding %s", DEFAULT_ENCODING
        )
        return None
