# -*- coding: utf-8 -*-
"""Unités anglo-saxonnes des sources (définitions exactes) et contrôles communs du paquet."""
from ThermodynamicCycles.results_frame import clear_results  # noqa: F401 (réexporté)

LB = 0.45359237                 # kg
FT = 0.3048                     # m
IN = 0.0254                     # m
SHORT_TON = 2000 * LB           # kg
HP = 550 * LB * 9.80665 * FT    # W
CH = 75 * 9.80665               # W, cheval-vapeur métrique
G = 9.80665                     # m/s2


class SolidsHandlingError(ValueError):
    """Donnée impossible ou cas non traité par la source."""


def positive(**values):
    for name, v in values.items():
        if v is None or not v > 0:
            raise SolidsHandlingError('%s : valeur > 0 exigée (reçu %r)' % (name, v))


def not_negative(**values):
    for name, v in values.items():
        if v is None or not v >= 0:
            raise SolidsHandlingError('%s : valeur >= 0 exigée (reçu %r)' % (name, v))
