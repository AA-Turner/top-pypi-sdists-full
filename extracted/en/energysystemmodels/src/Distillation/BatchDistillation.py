# -*- coding: utf-8 -*-
"""Distillation discontinue d'un mélange binaire : Rayleigh, reflux constant, distillat constant.

``W0`` mol de charge à la fraction ``x0`` du constituant léger ; vapeur ``V`` constante. Bilan de Rayleigh :

    ln(W/W0) = intégrale de x0 à xW de dx/(xD - x)

    rayleigh           alambic simple, sans reflux : xD = y*(xW)
    reflux_constant    ``N_stages`` étages théoriques, BOUILLEUR COMPRIS, reflux ``R`` ; xD baisse
    distillat_constant même colonne, xD imposé ; W = W0 (xD - x0)/(xD - xW), le reflux monte

xD et xW sont reliés étage par étage (McCabe-Thiele) : y(j) = [R x(j-1) + xD]/(R + 1), sans rétention.
Durée : intégrale de (R + 1)/V dD (si ``V`` est donné).

Arrêt (``stop``, ``stop_value``) : 'residu' = xW final ; 'part_distillee' = D/W0 ; 'distillat_moyen' = xD moyen
(rayleigh et reflux_constant).

Équilibre : 'volatilite' (``alpha`` constante) ou 'raoult' (corps purs ``light`` et ``heavy`` à la pression ``P``,
tensions de vapeur CoolProp ; donne aussi les températures du bouilleur).

SOURCES (``references()``) : Seader 2011, ch. 13, § 13.1 et 13.2 ; Korovessi et Linninger 2006, § 5.2 ; Peters,
Timmerhaus et West 2003 (corrigé), 15-4.

VALIDATION (test/Reference/test_vb146_batch_distillation.py), calculé / publié
    Seader, Example 13.1, p. 474 (Rayleigh, 100 kmol, x0 0,5, alpha 2,41, 10 kmol/h), neuf points ; résidu et durée :
        x 0,40 62,51 / 62,51 kmol et 3,75 / 3,75 h ; x 0,20 23,38 / 23,38 kmol et 7,66 / 7,66 h ;
        x 0,05 6,52 / 6,52 kmol et 9,35 / 9,35 h.
    Peters, Timmerhaus et West, corrigé 15-4, p. 15:7 (Rayleigh, alpha 2,9, 0,6 à 0,1) : résidu 11,30 / 11,3 kmol ;
        distillat moyen 0,664 / 0,664.
    Korovessi, Example 5.2, p. 115 (reflux 1,82, 4 étages et bouilleur, alpha 2, 29,3 % distillés) : xW 0,4755 /
        0,4755 ; distillat moyen 0,9004 / 0,9001 ; durée 0,999 / 0,999 h.
    Korovessi, Example 5.3, p. 117 (distillat à 0,9001, même colonne), neuf points : reflux 1,4055 / 1,4057 à xW
        0,5876 ; 1,7498 / 1,7498 à 0,5473 ; 2,5944 / 2,5926 à 0,4755 ; distillat 38,998 / 38,969 mol à la fin.
  Écarts déclarés
    Seader, Example 13.4, p. 476 (hexane-octane, reflux 1, 3 étages, xW 0,06), résolu graphiquement : distillat
        23,9 / 22 kmol ; fraction moyenne 0,646 / 0,70 ; durée 4,78 / 4,4 h (Raoult CoolProp contre courbe lue).
    Korovessi, Example 5.1, p. 113 (Rayleigh, alpha 2, 29,3 % distillés) : le livre imprime xW 0,4793 ; son équation
        donne 0,5461, valeur de la classe. Non retenu comme validation.

LIMITES
    * Binaire ; débits molaires constants, condenseur total, rétention nulle (Seader, § 13.4, en montre l'effet).
    * 'raoult' : solution idéale, vapeur idéale ; à refuser soi-même pour un mélange azéotropique.
    * Multiconstituant et coupes successives : non traités.
"""
import math

from CoolProp.CoolProp import PropsSI
from scipy.integrate import quad
from scipy.interpolate import PchipInterpolator
from scipy.optimize import brentq

from ThermodynamicCycles.results_frame import build_df, clear_results, vider_si_refus

MODES = ('rayleigh', 'reflux_constant', 'distillat_constant')
STOPS = ('residu', 'part_distillee', 'distillat_moyen')
MAX_STAGES = 200                # borne de calcul, pas une limite physique


class BatchDistillationError(ValueError):
    """Donnée impossible, ou séparation que la colonne ne peut pas atteindre."""


def _positive(**values):
    for k, v in values.items():
        if v is None or not v > 0:
            raise BatchDistillationError('%s : valeur > 0 exigée (reçu %r)' % (k, v))


class ConstantVolatility:
    """y = alpha x/[1 + (alpha - 1) x]"""

    def __init__(self, alpha):
        if alpha is None or not alpha > 1:
            raise BatchDistillationError('alpha supérieure à 1 exigée (reçu %r)' % (alpha,))
        self.alpha = alpha

    def y(self, x):
        return self.alpha * x / (1 + (self.alpha - 1) * x)

    def x(self, y):
        return y / (self.alpha - (self.alpha - 1) * y)

    def T(self, x):
        return None


class RaoultEquilibrium:
    """Loi de Raoult entre deux corps purs CoolProp à la pression P (201 températures, interpolation monotone)."""

    def __init__(self, light, heavy, P):
        _positive(P=P)
        if not light or not heavy:
            raise BatchDistillationError('raoult : donner les deux corps purs (noms CoolProp)')
        T1, T2 = (PropsSI('T', 'P', P, 'Q', 0, f) for f in (light, heavy))
        if T1 >= T2:
            raise BatchDistillationError('%s bout au-dessus de %s : constituants inversés' % (light, heavy))
        xs, ys, Ts = [], [], []
        for k in range(201):
            T = T2 + (T1 - T2) * k / 200
            p1, p2 = (PropsSI('P', 'T', T, 'Q', 0, f) for f in (light, heavy))
            x = (P - p2) / (p1 - p2)
            xs.append(x), ys.append(x * p1 / P), Ts.append(T)
        xs[0] = ys[0] = 0.0
        xs[-1] = ys[-1] = 1.0
        self._y, self._x, self._T = (PchipInterpolator(*v) for v in ((xs, ys), (ys, xs), (xs, Ts)))

    def y(self, x):
        return float(self._y(x))

    def x(self, y):
        return float(self._x(y))

    def T(self, x):
        return float(self._T(x))


def still_fraction(xD, R, N, eq):
    """Fraction dans le bouilleur pour le distillat xD, le reflux R (math.inf admis) et N étages, bouilleur compris."""
    slope = 1.0 if math.isinf(R) else R / (R + 1)
    y = xD
    for _ in range(int(N) - 1):
        previous, y = y, slope * eq.x(y) + (1 - slope) * xD
        if y == previous:                       # pincement : les étages suivants ne changent plus rien
            break
    return eq.x(y)


def distillate_fraction(xW, R, N, eq):
    """Fraction du distillat pour le bouilleur xW : inverse de ``still_fraction``."""
    if N == 1:
        return eq.y(xW)
    return brentq(lambda xD: still_fraction(xD, R, N, eq) - xW, xW, 1.0, xtol=1e-13)


def required_reflux(xD, xW, N, eq):
    """Reflux qui donne xD au-dessus d'un bouilleur à xW avec N étages."""
    if still_fraction(xD, math.inf, N, eq) >= xW:
        raise BatchDistillationError('distillat à %.4g impossible au-dessus de xW = %.4g avec %d étages, même à '
                                     'reflux total' % (xD, xW, N))
    if still_fraction(xD, 0.0, N, eq) <= xW:
        return 0.0
    # inconnue : pente R/(R + 1), bornée
    s = brentq(lambda s: still_fraction(xD, s / (1 - s), N, eq) - xW, 0.0, 1 - 1e-12, xtol=1e-14)
    return s / (1 - s)


class Object:
    INTERFACE = {
        'titre': 'Distillation discontinue', 'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'W0', 'l': 'Charge', 'u': 'mol', 'defaut': None},
            {'k': 'x0', 'l': 'Fraction molaire du léger dans la charge', 'u': '', 'defaut': None},
            {'k': 'stop_value', 'l': "Valeur du critère d'arrêt", 'u': '', 'defaut': None},
            {'k': 'N_stages', 'l': 'Étages théoriques, bouilleur compris', 'u': '', 'defaut': None},
            {'k': 'R', 'l': 'Reflux (reflux_constant)', 'u': '', 'defaut': None},
            {'k': 'xD', 'l': 'Fraction du distillat (distillat_constant)', 'u': '', 'defaut': None},
            {'k': 'V', 'l': 'Débit de vapeur', 'u': 'mol/s', 'defaut': None},
            {'k': 'alpha', 'l': 'Volatilité relative (volatilite)', 'u': '', 'defaut': None},
            {'k': 'light', 'l': 'Constituant léger (raoult)', 'u': '', 'defaut': ''},
            {'k': 'heavy', 'l': 'Constituant lourd (raoult)', 'u': '', 'defaut': ''},
            {'k': 'P', 'l': 'Pression (raoult)', 'u': 'Pa', 'defaut': 101325.0}],
        'choix': [
            {'k': 'mode', 'l': 'Conduite', 'options': ['rayleigh', 'reflux_constant', 'distillat_constant'],
             'defaut': 'rayleigh'},
            {'k': 'stop', 'l': "Critère d'arrêt", 'options': ['residu', 'part_distillee', 'distillat_moyen'],
             'defaut': 'residu'},
            {'k': 'equilibrium', 'l': 'Équilibre', 'options': ['volatilite', 'raoult'], 'defaut': 'volatilite'}],
        'resultats': [
            {'k': 'W', 'l': 'Résidu', 'u': 'mol'},
            {'k': 'D', 'l': 'Distillat', 'u': 'mol'},
            {'k': 'xW', 'l': 'Fraction du léger dans le résidu', 'u': ''},
            {'k': 'xD_mean', 'l': 'Fraction moyenne du distillat', 'u': ''},
            {'k': 'xD_start', 'l': 'Fraction du distillat au début', 'u': ''},
            {'k': 'xD_end', 'l': 'Fraction du distillat à la fin', 'u': ''},
            {'k': 'recovery', 'l': 'Part du léger récupérée', 'u': ''},
            {'k': 'R_start', 'l': 'Reflux au début', 'u': ''},
            {'k': 'R_end', 'l': 'Reflux à la fin', 'u': ''},
            {'k': 'time', 'l': 'Durée', 'u': 's'},
            {'k': 'T_start', 'l': 'Température du bouilleur au début (raoult)', 'u': 'K'},
            {'k': 'T_end', 'l': 'Température du bouilleur à la fin (raoult)', 'u': 'K'}]}

    def __init__(self):
        self.Timestamp = None
        self.mode, self.stop, self.equilibrium = 'rayleigh', 'residu', 'volatilite'
        self.W0 = self.x0 = self.stop_value = self.N_stages = self.R = self.xD = self.V = self.alpha = None
        self.light = self.heavy = ''
        self.P = 101325.0
        self.df = []

    # ------------------------------------------------------------ xW final
    def _final_still(self, W_of, x_min):
        """xW qui satisfait le critère d'arrêt ; ``W_of(x)`` = résidu, x_min = limite atteignable."""
        x0, W0, v = self.x0, self.W0, self.stop_value
        if self.stop == 'residu':
            if not x_min < v < x0:
                raise BatchDistillationError('résidu à %.4g : entre %.4g et la charge %.4g exigé' % (v, x_min, x0))
            return v
        if self.stop == 'part_distillee':
            if not 0 < v < 1:
                raise BatchDistillationError('part distillée entre 0 et 1 exigée')

            def gap(x):
                return W_of(x) / W0 - (1 - v)
        else:
            if not x0 < v < 1:
                raise BatchDistillationError('distillat moyen : plus riche que la charge exigé')

            def gap(x):
                W = W_of(x)
                return v - (W0 * x0 - W * x) / (W0 - W)
        hi, lo = x0 * (1 - 1e-7), x_min + 1e-9 * (x0 - x_min)
        if self.stop == 'distillat_moyen' and gap(hi) > 0:
            raise BatchDistillationError('distillat moyen à %.4g impossible : %.4g au plus, au début'
                                         % (v, v - gap(hi)))
        if gap(lo) * gap(hi) > 0:
            raise BatchDistillationError("critère d'arrêt non atteint avant xW = %.4g" % x_min)
        return brentq(gap, lo, hi, xtol=1e-12)

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        _positive(W0=self.W0, x0=self.x0, stop_value=self.stop_value)
        for k, options in (('mode', MODES), ('stop', STOPS), ('equilibrium', ('volatilite', 'raoult'))):
            if getattr(self, k) not in options:
                raise BatchDistillationError('%s : %s' % (k, ', '.join(options)))
        if self.x0 >= 1:
            raise BatchDistillationError('fraction de la charge inférieure à 1 exigée')
        if self.V is not None:
            _positive(V=self.V)
        eq = (ConstantVolatility(self.alpha) if self.equilibrium == 'volatilite'
              else RaoultEquilibrium(self.light, self.heavy, self.P))
        W0, x0, duration = self.W0, self.x0, None
        N = 1
        if self.mode != 'rayleigh':
            _positive(N_stages=self.N_stages)
            N = int(self.N_stages)
            if N != self.N_stages:
                raise BatchDistillationError("nombre d'étages entier exigé")
            if N > MAX_STAGES:
                raise BatchDistillationError('%.4g étages théoriques : %d au plus' % (N, MAX_STAGES))

        if self.mode == 'distillat_constant':
            xD = self.xD
            if xD is None or not x0 < xD < 1:
                raise BatchDistillationError('xD entre la charge et 1 exigé')
            if self.stop == 'distillat_moyen':
                raise BatchDistillationError("distillat_constant : arrêt par 'residu' ou 'part_distillee'")
            self.R_start = required_reflux(xD, x0, N, eq)
            if self.R_start == 0 and still_fraction(xD, 0.0, N, eq) < x0 * (1 - 1e-9):
                raise BatchDistillationError('%d étages donnent déjà mieux que xD = %.4g sans reflux' % (N, xD))

            def W_of(x):
                return W0 * (xD - x0) / (xD - x)
            xW = self._final_still(W_of, still_fraction(xD, math.inf, N, eq))
            self.R_end = required_reflux(xD, xW, N, eq)
            self.xD_start = self.xD_end = xD
            if self.V is not None:
                integral = quad(lambda x: (required_reflux(xD, x, N, eq) + 1) / (xD - x) ** 2, xW, x0,
                                epsrel=1e-8, limit=200)[0]
                duration = W0 * (xD - x0) / self.V * integral
        else:
            R = 0.0
            if self.mode == 'reflux_constant':
                _positive(R=self.R)
                R = self.R
                self.R_start = self.R_end = R

            def W_of(x):
                return W0 * math.exp(-quad(lambda v: 1 / (distillate_fraction(v, R, N, eq) - v), x, x0,
                                           epsrel=1e-9, limit=200)[0])
            xW = self._final_still(W_of, 0.0)
            self.xD_start, self.xD_end = (distillate_fraction(x, R, N, eq) for x in (x0, xW))
            if self.V is not None:
                duration = (R + 1) / self.V * (W0 - W_of(xW))
        self.xW, self.W = xW, W_of(xW)
        self.D, self.time = W0 - self.W, duration
        self.xD_mean = (W0 * x0 - self.W * xW) / self.D
        self.recovery = self.D * self.xD_mean / (W0 * x0)
        self.T_start, self.T_end = eq.T(x0), eq.T(xW)
        self.df = build_df(self, {
            'Conduite': self.mode, 'Résidu (mol)': self.W, 'Distillat (mol)': self.D, 'x résidu': xW,
            'x distillat moyen': self.xD_mean, 'Récupération du léger': self.recovery, 'Reflux final': self.R_end,
            'Durée (h)': None if duration is None else duration / 3600})


def references():
    from ThermodynamicCycles.References import cite
    return [cite('seader_2011', chapter='13', section='13.1 et 13.2', page='473 à 478', note='Examples 13.1 à 13.5'),
            cite('korovessi_linninger_2006', chapter='5', section='5.2', page='112 à 118', note='Examples 5.1 à 5.3'),
            cite('peters_timmerhaus_west_2003_corrige', page='15:7', note='exercice 15-4')]
