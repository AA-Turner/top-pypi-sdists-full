"""Labels commands: the org's label vocabulary, and the values hidden from its picker.

`cmpnd labels list` reads `GET /api/v1/labels`. `cmpnd labels hide KEY=VALUE` and
`cmpnd labels show KEY=VALUE` hide a value from the label picker and show it
again. A hide never touches a trace, so `cmpnd traces list --label KEY=VALUE`
still finds the value.
"""

from __future__ import annotations

from argparse import ArgumentParser, ArgumentTypeError, _SubParsersAction
from typing import Any

from ... import _label_vocabulary
from ... import labels as trace_labels
from .. import api_client


def _label_value(text: str) -> tuple[str, str]:
    """Parse ``KEY=VALUE``, splitting on the first ``=``, which no label key holds."""
    key, sep, value = text.partition("=")
    if not sep or trace_labels.key_problem(key) is not None:
        raise ArgumentTypeError(f"expected KEY=VALUE with a label key, got {text!r}")
    return key, value


def register(subparsers: _SubParsersAction[ArgumentParser]) -> None:
    parser = subparsers.add_parser("labels", help="List the org's trace labels, and hide values from the picker")
    sub = parser.add_subparsers(dest="action")

    ls = sub.add_parser("list", help="List the label keys the org's traces carry, with their values and counts")
    ls.add_argument("--key", help="List this key alone")
    ls.add_argument(
        "--include-hidden",
        dest="include_hidden",
        action="store_true",
        help="Also list the values hidden from the picker, marked hidden",
    )
    ls.add_argument("--after", help="List the key's values after this one, from its next_after; needs --key")
    ls.add_argument(
        "--after-key",
        dest="after_key",
        help="List the keys after this one, from the answer's next_after_key; takes no --key",
    )
    ls.add_argument("--limit", type=int, help="Values per key, 1 to 500 (the server's default is 20)")
    ls.set_defaults(func=handle_list)

    for verb, help_text in (
        ("hide", "Hide a label value from the picker. Traces keep it, and a filter on it still matches"),
        ("show", "Show a hidden label value in the picker again"),
    ):
        command = sub.add_parser(verb, help=help_text)
        command.add_argument("pair", metavar="KEY=VALUE", type=_label_value, help="The label key and value")
        command.set_defaults(func=handle_hide if verb == "hide" else handle_show)


def handle_list(client: api_client.ApiClient, args: Any) -> Any:
    try:
        return _label_vocabulary.list_vocabulary(
            client,
            key=getattr(args, "key", None),
            include_hidden=bool(getattr(args, "include_hidden", False)),
            after=getattr(args, "after", None),
            after_key=getattr(args, "after_key", None),
            limit=getattr(args, "limit", None),
        )
    except ValueError as exc:
        message = str(exc).replace("after needs key", "--after needs --key")
        raise api_client.CliError(message.replace("after_key takes no key", "--after-key takes no --key")) from exc


def handle_hide(client: api_client.ApiClient, args: Any) -> Any:
    return _set_hidden(client, args, hidden=True)


def handle_show(client: api_client.ApiClient, args: Any) -> Any:
    return _set_hidden(client, args, hidden=False)


def _set_hidden(client: api_client.ApiClient, args: Any, *, hidden: bool) -> dict[str, Any]:
    key, value = args.pair
    try:
        _label_vocabulary.set_hidden(client, key, value, hidden=hidden)
    except ValueError as exc:
        raise api_client.CliError(str(exc)) from exc
    return {"key": key, "value": value, "hidden": hidden}
