from mistralai.evaluations.optimization.search_space import (
    Tunable,
    TunableSystem,
    coerce,
    extract,
    materialize,
    seed_values,
)


def test_tunable_system_accepts_tunable_params() -> None:
    # The optimize() input template validates Tunable values in params (System stays scalar),
    # and extract() splits them the same way as a plain dict.
    ts = TunableSystem(name="candidate", params={"instruction": Tunable("seed"), "model": "mistral-small-latest"})
    fixed, tunables = extract(ts.params)
    assert fixed == {"model": "mistral-small-latest"}
    assert set(tunables) == {"instruction"}
    assert tunables["instruction"].seed == "seed"


def test_extract_splits_fixed_and_tunable() -> None:
    params = {
        "system_prompt": Tunable("hello"),
        "limit": Tunable(600, bounds=(200, 2000)),
        "temperature": 0.1,
    }
    fixed, tunables = extract(params)

    assert fixed == {"temperature": 0.1}
    assert set(tunables) == {"system_prompt", "limit"}
    assert isinstance(tunables["limit"], Tunable)
    assert tunables["limit"].bounds == (200, 2000)


def test_seed_values_and_materialize() -> None:
    _, tunables = extract({"prompt": Tunable("seed"), "limit": Tunable(600)})
    assert seed_values(tunables) == {"prompt": "seed", "limit": 600}

    compiled = materialize({"temperature": 0.1}, {"prompt": "evolved", "limit": 800})
    assert compiled == {"temperature": 0.1, "prompt": "evolved", "limit": 800}


def test_coerce_preserves_seed_type() -> None:
    # LLM returns JSON, so a numeric slot may come back as a string.
    assert coerce(Tunable(seed=600), "800") == 800
    assert isinstance(coerce(Tunable(seed=600), "800"), int)
    assert coerce(Tunable(seed=0.1), 1) == 1.0
    assert isinstance(coerce(Tunable(seed=0.1), 1), float)
    assert coerce(Tunable(seed="x"), 42) == "42"


def test_coerce_int_accepts_decimal_strings_and_floats() -> None:
    # int("600.0") raises; the mutator's JSON may deliver ints as decimal strings or floats.
    assert coerce(Tunable(seed=600), "800.0") == 800
    assert isinstance(coerce(Tunable(seed=600), "800.0"), int)
    assert coerce(Tunable(seed=600), 800.9) == 800  # truncates, then would clamp to bounds


def test_coerce_clamps_to_bounds() -> None:
    slot = Tunable(seed=600, bounds=(200, 2000))
    assert coerce(slot, 5000) == 2000
    assert coerce(slot, 10) == 200
    assert coerce(slot, 800) == 800


def test_coerce_none_falls_back_to_seed() -> None:
    # A JSON null proposal isn't a usable value — coerce returns the seed for any slot type
    # instead of raising (int/float) or producing the literal "None" (str).
    assert coerce(Tunable(seed=600), None) == 600
    assert coerce(Tunable(seed=0.1), None) == 0.1
    assert coerce(Tunable(seed="hi"), None) == "hi"
    assert coerce(Tunable(seed=True), None) is True


def test_coerce_bool_handles_json_string_spellings() -> None:
    # The LLM returns JSON, so a bool slot may come back as a string. Plain bool("false")
    # is True, so string spellings must be handled explicitly.
    slot = Tunable(seed=True)
    for falsey in ("false", "False", "0", "no", "off", "", "  false  "):
        assert coerce(slot, falsey) is False
    for truthy in ("true", "True", "1", "yes", True, 1):
        assert coerce(slot, truthy) is True
