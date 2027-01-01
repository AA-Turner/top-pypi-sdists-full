# -*- coding: utf-8 -*-
"""Base des classes de calcul entièrement décrites par leur ``INTERFACE`` (attributs, ports, contrôles)."""
import copy

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.results_frame import build_df, clear_results

T0 = 273.15
SECONDS_PER_HOUR = 3600.0


class InterfaceModel:
    """Pose les paramètres, les choix et les ports de ``INTERFACE``. Une sous-classe écrit ``calculate``."""

    INTERFACE = {'titre': '', 'entrees': [], 'sorties': [], 'parametres': [], 'choix': [], 'resultats': []}

    def __init__(self):
        self.Timestamp = None
        for port in self.INTERFACE['entrees'] + self.INTERFACE['sorties']:
            setattr(self, port, FluidPort())
        for p in self.INTERFACE['parametres'] + self.INTERFACE.get('choix', []):
            setattr(self, p['k'], copy.deepcopy(p['defaut']))
        clear_results(self)

    def _start(self):
        """Efface le calcul précédent et vérifie les choix."""
        clear_results(self)
        for port in self.INTERFACE['sorties']:
            getattr(self, port).F = None
        for c in self.INTERFACE.get('choix', []):
            if getattr(self, c['k']) not in c['options']:
                raise ValueError("%s : « %s » inconnu (%s)" % (c['l'], getattr(self, c['k']), ', '.join(c['options'])))

    def _positive(self, *names):
        """Champs exigés strictement positifs ; le refus reprend le libellé de l'INTERFACE."""
        self._check(names, lambda v: v > 0, "strictement positif")

    def _not_negative(self, *names):
        self._check(names, lambda v: v >= 0, "positif ou nul")

    def _fraction(self, *names, zero=True):
        self._check(names, lambda v: (0 <= v if zero else 0 < v) and v <= 1,
                    "entre 0 et 1" if zero else "supérieur à 0 et au plus 1")

    def _check(self, names, test, attendu):
        labels = {p['k']: p['l'] for p in self.INTERFACE['parametres']}
        for n in names:
            v = getattr(self, n)
            if v is None:
                raise ValueError("%s (%s) : valeur à renseigner" % (labels[n], n))
            if not test(v):
                raise ValueError("%s (%s) : %s attendu, reçu %g" % (labels[n], n, attendu, v))

    def _publish(self):
        self.df = build_df(self, {r['k']: getattr(self, r['k']) for r in self.INTERFACE['resultats']})


def set_port(port, fluid, F, P, h):
    port.fluid, port.F, port.P, port.h = fluid, F, P, h


def prop(key, i1, v1, i2, v2, fluid):
    """Propriété CoolProp ; un état hors domaine est refusé avec ses valeurs."""
    try:
        return ThermoPropsSI(key, i1, v1, i2, v2, fluid)
    except ValueError as e:
        raise ValueError("%s : propriété %s introuvable à %s = %g, %s = %g" % (fluid, key, i1, v1, i2, v2)) from e
