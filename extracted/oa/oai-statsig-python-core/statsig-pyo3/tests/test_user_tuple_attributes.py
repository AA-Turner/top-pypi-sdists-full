from typing import NamedTuple

from statsig_python_core import StatsigUser


def test_tuple_attributes_match_lists():
    values = {"tags": ["b", "a", "b"], "empty": [], "mixed": ["x", 2, False, 1.5]}
    tuples = {key: tuple(items) for key, items in values.items()}
    user = StatsigUser("user", custom=tuples, private_attributes=tuples)
    assert user.custom == values
    assert user.private_attributes == values


def test_tuple_attributes_preserve_list_filtering():
    class Record(NamedTuple):
        name: str

    user = StatsigUser(
        "user",
        custom={"record": Record("name"), "tags": ("a", object(), "b"), "list": ["x"]},
    )
    assert user.custom == {"tags": ["a", "b"], "list": ["x"]}


def test_tuple_inputs_match_existing_list_coercion_in_ids_and_environment():
    def build(value):
        return StatsigUser(
            "user", custom_ids={"unit": value}, statsig_environment={"tier": value}
        )

    lists = build(["item"])
    tuples = build(("item",))
    assert tuples.custom_ids == lists.custom_ids == {"unit": '["item"]'}
    assert (
        tuples.statsig_environment == lists.statsig_environment == {"tier": '["item"]'}
    )
