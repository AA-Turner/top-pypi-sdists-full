"""``s.AllowFailure``: an upstream whose failure in the same run does not stop its reader.

The reader declares it, per dependency: a table argument annotated ``s.AllowFailure[ir.Table]``
(short for ``typing.Annotated[ir.Table, s.AllowFailure]``), or an order-only dependency wrapped
in ``deps=(s.AllowFailure("tier/table"),)``. The SegmentStream engine then runs the reader once
that upstream has ended in the run, however it ended, and the reader reads the table as stored.
"""

from dataclasses import dataclass
from typing import TYPE_CHECKING, Annotated, Any, get_args, get_origin

from segmentstream.authoring._errors import invalid

if TYPE_CHECKING:
    import ibis.expr.types as ir

    from segmentstream.authoring._declarations import AssetReference

if TYPE_CHECKING:
    # Type checkers see one name in both forms: ``s.AllowFailure[ir.Table]`` is a table, with
    # every method of one and accepted wherever one is, and ``s.AllowFailure("tier/table")``
    # builds a dependency for ``deps=``. At run time the subscript is ``Annotated`` instead.
    class AllowFailure[T](ir.Table):
        asset: AssetReference

        def __init__(self: "AllowFailure[ir.Table]", asset: "AssetReference") -> None: ...

else:

    @dataclass(frozen=True)
    class AllowFailure:
        """Run this asset after the dependency has ended in the run, even if it failed.

        ``s.AllowFailure[ir.Table]`` annotates a table argument; ``s.AllowFailure("tier/table")``
        wraps an order-only entry of ``deps=``. The asset reads the dependency's table as stored.
        Only the SegmentStream engine runs an asset after a failed upstream.
        """

        asset: Any

        def __class_getitem__(cls, item: object) -> object:
            return Annotated[item, cls]


def marks_allow_failure(name: str, hint: object) -> bool:
    """Whether a parameter's annotation, read with its extras, marks it ``s.AllowFailure``.

    Raises for the forms that do not mark a table argument: a bare ``s.AllowFailure`` and an
    ``s.AllowFailure(...)`` instance, which belongs in ``deps=``.
    """
    if hint is AllowFailure:
        raise invalid(
            f"{name}: s.AllowFailure needs the argument's type, such as s.AllowFailure[ir.Table]."
        )
    if get_origin(hint) is not Annotated:
        return False
    metadata = get_args(hint)[1:]
    if any(isinstance(item, AllowFailure) for item in metadata):
        raise invalid(
            f"{name}: annotate a table argument with s.AllowFailure[ir.Table]; "
            "s.AllowFailure('tier/table') wraps an order-only dependency in deps=."
        )
    # Identity, not equality: annotation metadata may be any object, an Ibis expression included.
    return any(item is AllowFailure for item in metadata)
