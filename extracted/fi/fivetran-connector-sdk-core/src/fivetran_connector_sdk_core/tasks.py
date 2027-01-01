"""How the tasks of `op.error` and `op.warning` (what the dashboard calls them) read in the terminal.

The connector sends `{"message": ..., "trace": ...}`. The message may use a few HTML tags, as it may on the Fivetran dashboard:
`<p>` starts a line, `<strong>` is bold, `<a href>` becomes `text: url` and `<code>` is put in backticks. Any other tag is kept
as written. The trace is appended as it came, because a stack trace is text, not markup.
"""
import json
import os
import sys
from html.parser import HTMLParser
from typing import List, Optional, Tuple

from fivetran_connector_sdk_core.log import Level, log

MISSING_MESSAGE = "No message was provided by the connector code."
_VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
_BOLD, _RESET = "\x1b[1m", "\x1b[0m"


class _Node:
    def __init__(self, tag: str, attrs: dict):
        self.tag = tag
        self.attrs = attrs
        self.children: list = []


class _Tree(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = _Node("", {})
        self.open = [self.root]

    def handle_starttag(self, tag, attrs):
        node = _Node(tag, dict(attrs))
        self.open[-1].children.append(node)
        if tag not in _VOID:
            self.open.append(node)

    def handle_startendtag(self, tag, attrs):
        self.open[-1].children.append(_Node(tag, dict(attrs)))

    def handle_endtag(self, tag):
        if tag in [n.tag for n in self.open[1:]]:
            while self.open.pop().tag != tag:
                continue

    def handle_data(self, data):
        self.open[-1].children.append(data)


def _render_node(node: _Node, bold: bool) -> str:
    inner = None if node.tag in _VOID else _render(node.children, bold)
    if node.tag == "strong":
        return _BOLD + inner + _RESET if bold else inner
    if node.tag == "code":
        return f"`{inner}`"
    if node.tag == "a":
        href = node.attrs.get("href") or ""
        return f"{inner}: {href}" if href else inner
    if inner is None:
        return f"<{node.tag}>"
    return f"<{node.tag}>{inner}</{node.tag}>"


def _render(nodes: list, bold: bool) -> str:
    out = []
    for node in nodes:
        if isinstance(node, str):
            out.append(node)
        else:
            out.append(_render_node(node, bold))
    return "".join(out)


def format_html(html: str, bold: Optional[bool] = None) -> List[str]:
    """The lines of a message: one for each `<p>`, and one for the text around them."""
    if bold is None:
        bold = "NO_COLOR" not in os.environ and sys.stdout.isatty()
    tree = _Tree()
    tree.feed(html)
    tree.close()
    paragraphs, current = [], []
    for node in tree.root.children:
        if not isinstance(node, str) and node.tag == "p":
            if current:
                paragraphs.append(current)
                current = []
            paragraphs.append(node.children)
        else:
            current.append(node)
    if current:
        paragraphs.append(current)
    lines = (_render(p, bold).strip() for p in paragraphs)
    return [line for line in lines if line]


def _text(data: dict, key: str) -> str:
    value = data.get(key)
    return "" if value is None else str(value)


def parse(raw: str, context: str) -> Tuple[str, str]:
    """The formatted message and the trace of a task or warning; says why when the payload was not as expected."""
    message, trace = raw, ""
    try:
        data = json.loads(raw)
    except ValueError:
        log(f"Failed to parse connector SDK {context} as JSON, falling back to the raw message. "
                          f"Actual message: {raw}", Level.WARNING)
    else:
        data = data if isinstance(data, dict) else {}
        if _text(data, "message").strip():
            message = _text(data, "message")
        else:
            message = MISSING_MESSAGE
            log(f'Connector SDK {context} JSON is missing a "message" field, falling back to a placeholder '
                              f"message. Actual message: {raw}", Level.WARNING)
        if _text(data, "trace").strip():
            trace = _text(data, "trace")
    return "\n".join(format_html(message)), trace
