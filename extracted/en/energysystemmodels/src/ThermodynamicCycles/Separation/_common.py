# -*- coding: utf-8 -*-
"""Contrôles communs des classes de séparation mécanique."""
import math

from ThermodynamicCycles.SolidsHandling._units import G   # noqa: F401 (réexporté)
from ThermodynamicCycles.results_frame import clear_results   # noqa: F401 (réexporté)


class SeparationError(ValueError):
    """Donnée impossible ou cas non traité par la source."""


def positive(**values):
    for name, v in values.items():
        if v is None or not (v > 0 and math.isfinite(v)):
            raise SeparationError('%s : valeur > 0 exigée (reçu %r)' % (name, v))


def fraction(**values):
    for name, v in values.items():
        if v is None or not 0 < v < 1:
            raise SeparationError('%s : valeur entre 0 et 1 exigée (reçu %r)' % (name, v))


def one_of(name, value, options):
    if value not in options:
        raise SeparationError('%s %r : %s' % (name, value, ', '.join(options)))
