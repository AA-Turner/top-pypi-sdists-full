"""The checks every `OutboxStore` adapter must pass."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import Any

from ovok_sdk.outbox.models import OutboxFailure, OutboxItem
from ovok_sdk.outbox.store import OutboxStore

OWNER = "user:Project/1|Patient/1"
OTHER_OWNER = "user:Project/1|Patient/2"
NOW = 1_000_000
NOT_DUE_YET = NOW + 1
FAILURE = OutboxFailure(name="Failure", status=422)

Scenario = Callable[[OutboxStore], None]


@dataclass(frozen=True)
class OutboxStoreCheck:
    """One behaviour every `OutboxStore` must have.

    Attributes:
        name: What the store must do.
        run: Runs the check on a fresh store; raises `AssertionError` when the store lacks it.
    """

    name: str
    run: Callable[[], None]


def outbox_store_contract(create_store: Callable[[], OutboxStore]) -> list[OutboxStoreCheck]:
    """Return the checks to run against a store adapter, each on a fresh store.

    Args:
        create_store: Makes a fresh, empty store.

    Returns:
        One check per behaviour.

    Examples:
        ```python
        class SqliteOutboxStoreTest(unittest.TestCase):
            def test_meets_the_outbox_store_contract(self) -> None:
                for check in outbox_store_contract(SqliteOutboxStore):
                    with self.subTest(check.name):
                        check.run()
        ```
    """
    return [
        OutboxStoreCheck(name, _on_fresh_store(scenario, create_store))
        for name, scenario in _CHECKS.items()
    ]


def _on_fresh_store(scenario: Scenario, create_store: Callable[[], OutboxStore]) -> Callable[[], None]:
    return lambda: scenario(create_store())


def _item(item_id: str, **overrides: Any) -> OutboxItem:
    item = OutboxItem(
        id=item_id,
        owner_key=OWNER,
        kind="measurement",
        entries=[{"fullUrl": f"urn:uuid:{item_id}", "request": {"method": "POST", "url": "Observation"}}],
        state="pending",
        attempts=0,
        next_attempt_at=0,
        created_at=NOW,
        recorded_at=NOW,
    )
    return replace(item, **overrides)


def _expect(actual: object, expected: object) -> None:
    if actual != expected:
        raise AssertionError(f"Expected {expected!r} but got {actual!r}.")


def _ids(items: list[Any]) -> list[str]:
    return [item.id for item in items]


def _gives_back_an_item(store: OutboxStore) -> None:
    item = _item("a", group="recording", seq=2, last_failure=FAILURE)
    store.put(item)
    _expect(store.get("a"), item)


def _gives_none_for_an_unknown_id(store: OutboxStore) -> None:
    _expect(store.get("missing"), None)


def _replaces_the_item_with_the_same_id(store: OutboxStore) -> None:
    store.put(_item("a"))
    store.put(_item("a", attempts=3))
    _expect(getattr(store.get("a"), "attempts", None), 3)


def _removes_an_item(store: OutboxStore) -> None:
    store.put(_item("a"))
    store.remove("a")
    _expect(store.get("a"), None)


def _removes_an_unknown_id(store: OutboxStore) -> None:
    store.remove("missing")
    _expect(store.count(OWNER, "pending"), 0)


def _lists_due_items_newest_first(store: OutboxStore) -> None:
    store.put(_item("old", recorded_at=1))
    store.put(_item("new", recorded_at=3))
    store.put(_item("middle", recorded_at=2))
    _expect(_ids(store.due(OWNER, NOW, 10)), ["new", "middle", "old"])


def _stops_due_items_at_the_limit(store: OutboxStore) -> None:
    store.put(_item("old", recorded_at=1))
    store.put(_item("new", recorded_at=3))
    _expect(_ids(store.due(OWNER, NOW, 1)), ["new"])


def _leaves_out_items_not_yet_due(store: OutboxStore) -> None:
    store.put(_item("later", next_attempt_at=NOT_DUE_YET))
    _expect(store.due(OWNER, NOW, 10), [])


def _leaves_out_rejected_items(store: OutboxStore) -> None:
    store.put(_item("refused", state="rejected"))
    _expect(store.due(OWNER, NOW, 10), [])


def _leaves_out_another_owners_items(store: OutboxStore) -> None:
    store.put(_item("theirs", owner_key=OTHER_OWNER))
    _expect(store.due(OWNER, NOW, 10), [])


def _returns_the_entries_of_due_items(store: OutboxStore) -> None:
    store.put(_item("a"))
    _expect(store.due(OWNER, NOW, 10)[0].entries, _item("a").entries)


def _lists_every_state_of_one_owner(store: OutboxStore) -> None:
    store.put(_item("a"))
    store.put(_item("b", state="rejected"))
    store.put(_item("c", owner_key=OTHER_OWNER))
    _expect(sorted(_ids(store.summaries(OWNER))), ["a", "b"])


def _leaves_the_entries_out_of_summaries(store: OutboxStore) -> None:
    store.put(_item("a"))
    _expect(isinstance(store.summaries(OWNER)[0], OutboxItem), False)


def _counts_one_state_of_one_owner(store: OutboxStore) -> None:
    store.put(_item("a"))
    store.put(_item("b", state="rejected"))
    store.put(_item("c", owner_key=OTHER_OWNER))
    _expect(store.count(OWNER, "pending"), 1)


_CHECKS: dict[str, Scenario] = {
    "gives back an item it was given": _gives_back_an_item,
    "gives None for an ID it does not have": _gives_none_for_an_unknown_id,
    "replaces the item with the same ID": _replaces_the_item_with_the_same_id,
    "removes an item": _removes_an_item,
    "removes an unknown ID without failing": _removes_an_unknown_id,
    "lists due items newest recorded first": _lists_due_items_newest_first,
    "stops due items at the limit": _stops_due_items_at_the_limit,
    "leaves out items that are not yet due": _leaves_out_items_not_yet_due,
    "leaves out rejected items from due": _leaves_out_rejected_items,
    "leaves out another owner's items from due": _leaves_out_another_owners_items,
    "returns the entries of due items": _returns_the_entries_of_due_items,
    "lists every state of one owner in summaries": _lists_every_state_of_one_owner,
    "leaves the entries out of summaries": _leaves_the_entries_out_of_summaries,
    "counts one state of one owner": _counts_one_state_of_one_owner,
}
