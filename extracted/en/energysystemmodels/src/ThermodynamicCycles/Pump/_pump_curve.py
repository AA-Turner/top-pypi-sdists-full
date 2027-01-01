# -*- coding: utf-8 -*-
"""Courbe constructeur d'une pompe et points homologues, communs à la sélection et au circulateur.

La courbe H(Q) passe par les points saisis (cubique monotone par morceaux, SciPy ``PchipInterpolator``) : pas
d'oscillation entre deux points et aucune extrapolation. Un point (Q, H) atteint à une autre vitesse est ramené
sur la courbe le long de la parabole de similitude H/Q2 = constante (Rishel et al. 2006, éq. 10.1, p. 282).
"""
from scipy.interpolate import PchipInterpolator
from scipy.optimize import brentq

from ThermodynamicCycles.results_frame import clear_results  # noqa: F401 (réexporté)


class PumpSelectionError(ValueError):
    """Donnée impossible, ou point que la pompe ne peut pas atteindre."""


def positive(**values):
    for name, v in values.items():
        if v is None or not v > 0:
            raise PumpSelectionError('%s : valeur > 0 exigée (reçu %r)' % (name, v))


def not_negative(**values):
    for name, v in values.items():
        if v is None or not v >= 0:
            raise PumpSelectionError('%s : valeur >= 0 exigée (reçu %r)' % (name, v))


def interpolator(x, y, name):
    """Interpolateur monotone, après contrôle des points."""
    if x is None or y is None:
        raise PumpSelectionError('%s : abscisses et valeurs exigées' % name)
    x, y = [float(v) for v in x], [float(v) for v in y]
    if len(x) != len(y) or len(x) < 2:
        raise PumpSelectionError('%s : deux listes de même longueur, deux points au moins (reçu %d et %d)'
                                 % (name, len(x), len(y)))
    if x[0] < 0 or any(b <= a for a, b in zip(x, x[1:])):
        raise PumpSelectionError('%s : abscisses positives et strictement croissantes exigées' % name)
    if any(not v >= 0 for v in y):
        raise PumpSelectionError('%s : valeurs positives exigées' % name)
    return PchipInterpolator(x, y, extrapolate=False)


class PumpCurve:
    """Courbe à la vitesse et au diamètre de référence : Q (m3/h), H (m), rendement facultatif."""

    def __init__(self, flows, heads, efficiencies=None):
        self._h = interpolator(flows, heads, 'courbe H(Q)')
        self.flows, self.heads = [float(q) for q in flows], [float(h) for h in heads]
        self.q_min, self.q_max = self.flows[0], self.flows[-1]
        self._eta = None
        if efficiencies is not None:
            self._eta = interpolator(flows, efficiencies, 'courbe de rendement')
            if max(efficiencies) > 1:
                raise PumpSelectionError('rendement : valeurs de 0 à 1 exigées')

    def _inside(self, q):
        """Débit ramené sur la borne si l'écart n'est qu'un arrondi, sinon refus."""
        tol = 1e-9 * self.q_max
        if not self.q_min - tol <= q <= self.q_max + tol:
            raise PumpSelectionError('débit %.4g m3/h hors de la courbe fournie [%.4g ; %.4g] : non extrapolé'
                                     % (q, self.q_min, self.q_max))
        return min(max(q, self.q_min), self.q_max)

    def head(self, q):
        return float(self._h(self._inside(q)))

    def efficiency(self, q):
        """Rendement au débit q, ou None si la courbe de rendement n'est pas fournie."""
        if self._eta is None:
            return None
        eta = float(self._eta(self._inside(q)))
        if not eta > 0:
            raise PumpSelectionError('rendement nul à %.4g m3/h : puissance indéfinie' % q)
        return eta

    def crossings(self, other):
        """Débits où H(q) = other(q), par changement de signe sur 400 intervalles puis Brent."""
        n = 400
        grid = [self.q_min + (self.q_max - self.q_min) * i / n for i in range(n)] + [self.q_max]

        def gap(q):
            return float(self._h(q)) - other(q)

        values = [gap(q) for q in grid]
        roots = [q for q, v in zip(grid, values) if v == 0]
        roots += [brentq(gap, a, b, xtol=1e-12, rtol=1e-13)
                  for a, b, va, vb in zip(grid, grid[1:], values, values[1:]) if va * vb < 0]
        return sorted(roots)

    def homologous(self, q, h):
        """Débit, sur la courbe, du point homologue de (q, h) : H(q1)/q1^2 = h/q^2."""
        roots = [r for r in self.crossings(lambda x: h * (x / q) ** 2) if r > 0]
        if len(roots) == 1:
            return roots[0]
        if roots:
            raise PumpSelectionError('courbe instable : %d points homologues de (%.4g m3/h ; %.4g m)'
                                     % (len(roots), q, h))
        cote = 'avant le premier' if self.head(self.q_min) < h * (self.q_min / q) ** 2 else 'au-delà du dernier'
        raise PumpSelectionError('point (%.4g m3/h ; %.4g m) : son homologue tombe %s point de la courbe fournie'
                                 % (q, h, cote))
