"""Stored workflow runs (WFL1-02).

A run is started through a route, a command or an agent tool, kept in
``automation.db`` with its state per step, and carried out one step at a time
by the work queue. It survives a restart and continues from the step it was in.

``model`` (states, moves, counting) and ``inputs`` are pure; ``store`` owns the
tables; ``engine`` carries a step out; ``service`` is what every way in calls.
"""
