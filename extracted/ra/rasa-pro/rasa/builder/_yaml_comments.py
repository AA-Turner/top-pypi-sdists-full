"""Keep what follows a YAML block, such as a blank line, when the block changes.

ruamel stores the blank lines and comments after a block on the deepest last
key under it, so removing or appending at the end of the block moves or drops
them. Popping the token first and putting it back on the new end keeps them.
"""

from typing import Any, Optional, Tuple

from ruamel.yaml.comments import CommentedMap, CommentedSeq


def _last_key(node: Any) -> Optional[Tuple[Any, Any]]:
    """Return the deepest last mapping and key under `node`, or None.

    The blank lines and comments after a block sit on that key.
    """
    found = None
    while isinstance(node, (CommentedMap, CommentedSeq)) and len(node):
        if isinstance(node, CommentedSeq):
            node = node[-1]
            continue
        key = list(node)[-1]
        found = (node, key)
        node = node[key]
    return found


def pop_trailing_comment(node: Any) -> Any:
    """Remove and return what follows the end of `node`, such as a blank line."""
    last = _last_key(node)
    if last is None:
        return None
    node, key = last
    entry = node.ca.items.get(key)
    if not entry or len(entry) < 3 or entry[2] is None:
        return None
    token = entry[2]
    entry[2] = None
    return token


def put_trailing_comment(node: Any, token: Any) -> None:
    """Put `token` back after the end of `node`."""
    last = _last_key(node)
    if token is None or last is None:
        return
    node, key = last
    node.ca.items.setdefault(key, [None, None, None, None])[2] = token
