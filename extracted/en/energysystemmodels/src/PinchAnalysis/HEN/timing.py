# -*- coding: utf-8 -*-
"""Chronométrage des solveurs HEN (boucle de correction C7, 13/12/2026).

Chaque solveur public pose sur le `HenResult` rendu un ``timing`` MESURÉ :

* ``wall_s`` : temps écoulé (``time.perf_counter``) ;
* ``cpu_s`` : temps CPU du PROCESSUS Python appelant (``time.process_time``). Le
  binaire d'IPOPT (``apm``, lancé par GEKKO à chaque NLP) et les processus fils d'une
  évaluation parallèle (``n_jobs > 1``, signalée par ``parallel_note``) n'y sont PAS
  comptés : sur Yang Ex1 (GA 10 × 4), 1,4 s de CPU pour 28 s écoulées. Pour un tableau
  de performance, citer ``wall_s`` avec la machine.
* ``nlp_solves`` : résolutions du NLP interne (IPOPT) faites pendant l'appel, fils
  compris ;
* ``ga_evaluations`` : évaluations de la fonction objectif du GA (une par individu
  et par génération, cache compris), 0 hors GA.

Le temps de calcul n'entre dans aucun résultat : il est seulement consigné.
"""
from __future__ import annotations

import functools
import time
from typing import Any, Callable

COUNTERS = {"nlp_solves": 0, "ga_evaluations": 0, "parallel_jobs": 0}


def timed(fn: Callable[..., Any]) -> Callable[..., Any]:
    """Pose ``result.timing`` sur le résultat rendu par ``fn`` (s'il a ce champ)."""

    @functools.wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        before = dict(COUNTERS)
        t0, c0 = time.perf_counter(), time.process_time()
        result = fn(*args, **kwargs)
        if hasattr(result, "timing"):
            d = {k: COUNTERS[k] - before[k] for k in COUNTERS}
            timing = {"function": fn.__name__, "wall_s": time.perf_counter() - t0,
                      "cpu_s": time.process_time() - c0, "nlp_solves": d["nlp_solves"],
                      "ga_evaluations": d["ga_evaluations"]}
            if d["parallel_jobs"]:
                timing["parallel_note"] = (f"{d['parallel_jobs']} NLP résolus dans des processus "
                                           "fils : non comptés dans cpu_s")
            result.timing = timing
        return result

    return wrapper


__all__ = ["COUNTERS", "timed"]
