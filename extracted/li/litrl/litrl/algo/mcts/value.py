def outcome_to_value(outcome: float) -> float:
    """Map a game outcome in [-1, 1] (loss, draw, win) to a value in [0, 1].

    The tree stores outcomes. This conversion is only for the UCB score, whose exploration term is scaled
    for values in [0, 1].
    """
    return (outcome + 1) / 2
