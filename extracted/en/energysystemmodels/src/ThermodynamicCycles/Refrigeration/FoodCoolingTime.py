# -*- coding: utf-8 -*-
"""Durée de refroidissement d'un aliment sans congélation, et froid à fournir (COMPORTEMENT).

    Y = (T_final - T_milieu)/(T_initial - T_milieu)          Bi = h L/k, L = demi-épaisseur ou rayon

``method`` :
    lin             durée = 3 rho c L²/(w² k E) ln(j/Y), w cot w + Bi - 1 = 0 ; E : dimension équivalente, j : retard
                    (Lin et al. 1996, éq. 13 à 26 et table 4) ; toutes les formes ;
    hayakawa        durée = f/2,303 ln(j_m/Y), f = 2,303 L²/(M1² a), indice de géométrie G (éq. 7 à 12) ; température moyenne
                    d'une section elliptique (``ellipsoide``) ;
    serie           solution exacte en série (``HeatTransfer.TransientSeries``), produit de Newman pour la brique et le cylindre
                    fini ; pas d'ellipsoïde.

SOURCES (``references()``) : ASHRAE Refrigeration 2018, ch. 20, p. 20.1 à 20.7 ; Dincer 2003, p. 449 et 450.

VALIDATION (test/Reference/test_vb142_food_cooling.py), calculé / publié
    ASHRAE Refrigeration 2018, Example 1, p. 20.5 et 20.6 : jambon 0,102 x 0,165 x 0,279 m, 70 à 10 °C en moyenne, air à -1 °C :
        E 1,453 / 1,45 ; j_m 0,719 / 0,721 ; 12 189 / 12 228 s (-0,3 %).
    ASHRAE Refrigeration 2018, Example 2, p. 20.6 et 20.7 (hayakawa) : 12 470 / 12 400 s (+0,6 %, source arrondie à 3 chiffres).
    Dincer 2003, Example 6.3, p. 450 : brique 200 x 300 x 400 mm, 30 à 5 °C au centre : 65 535 / 63 860 s (+2,6 %). La source
        écrit 1,85/2,617 au lieu de 1,85/2,167 (son propre E0, chiffres inversés), d'où E = 1,387 au lieu de 1,353.
    Même brique, solution exacte (serie) : 65 588 s, soit -0,1 % pour Lin au centre et +7,5 % en moyenne.

LIMITES
    * Y < 0,7 au centre et < 0,55 en moyenne (éq. 13), au-delà refus ; la série n'a pas cette limite.
    * Propriétés constantes, milieu à température constante (celle d'entrée si un courant est relié), ni évaporation en surface,
      ni respiration. Le refroidissement s'arrête avant la congélation : ``FoodFreezingTime`` au-delà.
"""
import math

from scipy.optimize import brentq

from HeatTransfer import TransientSeries
from ThermodynamicCycles.FluidPort.FluidPort import FluidPort
from ThermodynamicCycles.Refrigeration._food_geometry import (
    SHAPES, FoodError, effective_h, load_and_outlet, medium_temperature, positive, ratios, smallest)
from ThermodynamicCycles.results_frame import build_df, clear_results, vider_si_refus

METHODS = ('lin', 'hayakawa', 'serie')
Y_MAX = {'centre': 0.7, 'moyenne': 0.55}
_INF = math.inf


def _table_4(shape, b1, b2):
    """(N, p1, p2, p3, gamma1, gamma2, lambda), ASHRAE Refrigeration 2018, table 4, p. 20.5."""
    if shape == 'plaque':
        return 1, 0.0, 0.0, 0.0, _INF, _INF, 1.0
    if shape == 'cylindre':
        return 2, 1.01, 0.0, 0.0, 1.0, _INF, 1.0
    if shape == 'sphere':
        return 3, 1.01, 1.24, 0.0, 1.0, 1.0, 1.0
    if shape == 'brique':
        return 3, 0.75, 0.75, -1.0, 4 * b1 / math.pi, 1.5 * b2, 4 * b1 / math.pi
    if shape == 'ellipsoide':
        return 3, 1.01, 1.24, 1.0, b1, b2, b1
    if b1 > 1:                                                    # cylindre plat : diamètre > hauteur
        return 3, 1.01, 0.75, -1.0, 1.225 * b1, 1.225 * b2, 1.225 * b1
    return 3, 1.01, 0.75, -1.0, b1, 1.5 * b2, b1


def lin_factors(shape, b1, b2, Bi, where):
    """(E, j) de Lin et al., éq. 15 à 26."""
    N, p1, p2, p3, g1, g2, lam = _table_4(shape, b1, b2)
    if shape == 'ellipsoide':                                     # éq. 19
        E0 = (1.5 * (b1 + b2 + b1 ** 2 * (1 + b2) + b2 ** 2 * (1 + b1)) / (b1 * b2 * (1 + b1 + b2))
              - ((b1 - b2) ** 2) ** 0.4 / 15)
    else:
        E0 = {'plaque': 1.0, 'cylindre': 2.0, 'sphere': 3.0}.get(shape, 1 + 1 / b1 + 1 / b2)

    def f(b):                                                     # éq. 22
        return 0.0 if math.isinf(b) else 1 / b ** 2 + 0.01 * p3 * math.exp(b - b ** 2 / 6)

    def tail(g, a, b):
        return 0.0 if math.isinf(g) else math.exp(a * g - b * g ** 2)
    E_inf = 0.75 + p1 * f(b1) + p2 * f(b2)
    E = (Bi ** (4 / 3) + 1.85) / (Bi ** (4 / 3) / E_inf + 1.85 / E0)
    j_inf = 1.271 + 0.305 * tail(g1, 0.172, 0.115) + 0.425 * tail(g2, 0.09, 0.128)
    j = (Bi ** 1.35 + 1 / lam) / (Bi ** 1.35 / j_inf + 1 / lam)
    if where == 'moyenne':
        j *= ((1.5 + 0.69 * Bi) / (1.5 + Bi)) ** N
    return E, j


def hayakawa_m2(b1, b2, Bi):
    """M1² de Hayakawa et Villalobos, éq. 7, 8 et 12, section elliptique."""
    G = 0.25 + 3 / (8 * b1 ** 2) + 3 / (8 * b2 ** 2)
    if not (0.25 <= G <= 1.0 and 0.01 <= 1 / Bi <= 100):
        raise FoodError('G = %.3g ou 1/Bi = %.3g hors du domaine de l\'éq. 12 (0,25 à 1 et 0,01 à 100)' % (G, 1 / Bi))
    g, b = math.log(G), math.log(1 / Bi)
    return math.exp(0.92083090 + 0.83409615 * g - 0.78765739 * b - 0.04821784 * g * b - 0.04088987 * g ** 2
                    - 0.10045526 * b ** 2 + 0.01521388 * g ** 3 + 0.00119941 * g * b ** 3 + 0.00129982 * b ** 4)


class Object:
    INTERFACE = {
        'titre': "Refroidissement d'un aliment (durée)", 'entrees': ['Medium_Inlet'], 'sorties': ['Medium_Outlet'],
        'parametres': [
            {'k': 'D', 'l': 'Épaisseur ou diamètre', 'u': 'm', 'defaut': None},
            {'k': 'D2', 'l': 'Deuxième dimension, ou hauteur du cylindre fini', 'u': 'm', 'defaut': None},
            {'k': 'D3', 'l': 'Plus grande dimension', 'u': 'm', 'defaut': None},
            {'k': 'T_initial', 'l': 'Température initiale', 'u': '°C', 'defaut': None},
            {'k': 'T_final', 'l': 'Température finale', 'u': '°C', 'defaut': None},
            {'k': 'T_medium', 'l': "Température du milieu (sans effet si un courant est relié)", 'u': '°C', 'defaut': None},
            {'k': 'h', 'l': "Coefficient d'échange en surface", 'u': 'W/m2/K', 'defaut': None},
            {'k': 'x_pack', 'l': "Épaisseur de l'emballage", 'u': 'm', 'defaut': None},
            {'k': 'k_pack', 'l': "Conductivité de l'emballage", 'u': 'W/m/K', 'defaut': None},
            {'k': 'rho', 'l': 'Masse volumique', 'u': 'kg/m3', 'defaut': None},
            {'k': 'c', 'l': 'Chaleur massique', 'u': 'J/kg/K', 'defaut': None},
            {'k': 'k', 'l': 'Conductivité', 'u': 'W/m/K', 'defaut': None},
            {'k': 'm_dot_product', 'l': 'Débit de produit (puissance à évacuer)', 'u': 'kg/s', 'defaut': None}],
        'choix': [
            {'k': 'shape', 'l': 'Forme',
             'options': ['plaque', 'cylindre', 'sphere', 'brique', 'cylindre_fini', 'ellipsoide'], 'defaut': 'plaque'},
            {'k': 'where', 'l': 'Température visée', 'options': ['centre', 'moyenne'], 'defaut': 'centre'},
            {'k': 'method', 'l': 'Méthode', 'options': ['lin', 'hayakawa', 'serie'], 'defaut': 'lin'}],
        'resultats': [
            {'k': 't_cool', 'l': 'Durée de refroidissement', 'u': 's'},
            {'k': 'Bi', 'l': 'Nombre de Biot', 'u': ''},
            {'k': 'Y', 'l': 'Écart restant visé', 'u': ''},
            {'k': 'E', 'l': 'Dimension équivalente E', 'u': ''},
            {'k': 'j', 'l': 'Facteur de retard j', 'u': ''},
            {'k': 'f', 'l': "Durée d'une division par dix de l'écart", 'u': 's'},
            {'k': 'q_removed', 'l': 'Chaleur retirée', 'u': 'J/kg'},
            {'k': 'Q_removed', 'l': 'Puissance à évacuer', 'u': 'W'},
            {'k': 'holdup', 'l': 'Masse de produit en refroidissement', 'u': 'kg'},
            {'k': 'T_medium_out', 'l': 'Température du milieu en sortie', 'u': '°C'}],
        'exemple_entrees': [{'fluide': 'Air', 'debit_kg_s': 1.0, 't_c': -1.0, 'p_bar': 1.01325}]}

    def __init__(self):
        self.Timestamp = None
        self.Medium_Inlet, self.Medium_Outlet = FluidPort(), FluidPort()
        self.D = self.D2 = self.D3 = self.T_initial = self.T_final = self.T_medium = self.h = None
        self.x_pack = self.k_pack = self.rho = self.c = self.k = self.m_dot_product = None
        self.shape, self.where, self.method = 'plaque', 'centre', 'lin'
        clear_results(self)

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        if self.method not in METHODS or self.where not in Y_MAX or self.shape not in SHAPES:
            raise FoodError('méthode, position ou forme inconnue : %r, %r, %r' % (self.method, self.where, self.shape))
        positive(rho=self.rho, c=self.c, k=self.k)
        b1, b2 = ratios(self.shape, self.D, self.D2, self.D3)
        T_m, h = medium_temperature(self), effective_h(self.h, self.x_pack, self.k_pack)
        if not (T_m < self.T_final < self.T_initial):
            raise FoodError('il faut T_milieu < T_final < T_initial (reçu %g, %g, %g °C)'
                            % (T_m, self.T_final, self.T_initial))
        L = smallest(self.shape, self.D, self.D2) / 2
        Bi, Y, a = h * L / self.k, (self.T_final - T_m) / (self.T_initial - T_m), self.k / (self.rho * self.c)
        E = j = f = None
        if self.method == 'serie':
            t = TransientSeries.time_to_reach(self._factors(h, a), Y, self.where)
        else:
            if not Y < Y_MAX[self.where]:
                raise FoodError("écart restant Y = %.3f : l'approximation à un terme demande moins de %g (%s) ; method='serie'"
                                % (Y, Y_MAX[self.where], self.where))
            if self.method == 'lin':
                E, j = lin_factors(self.shape, b1, b2, Bi, self.where)
                w = brentq(lambda x: x * math.cos(x) + (Bi - 1) * math.sin(x), 1e-9, math.pi, xtol=1e-14)
                f = math.log(10) * 3 * L ** 2 / (w ** 2 * a * E)
            else:
                if self.shape != 'ellipsoide' or self.where != 'moyenne':
                    raise FoodError("method='hayakawa' : ellipsoide et température moyenne seulement")
                M2 = hayakawa_m2(b1, b2, Bi)
                f, j = math.log(10) * L ** 2 / (M2 * a), 0.892 * math.exp(-0.0388 * M2)
            t = f * math.log10(j / Y)
            if not t > 0:
                raise FoodError('écart restant Y = %.3f au-dessus du facteur de retard j = %.3f' % (Y, j))
        self.Bi, self.Y, self.E, self.j, self.f, self.t_cool = Bi, Y, E, j, f, t
        self.q_removed = self.c * (self.T_initial - self.T_final)
        load_and_outlet(self, self.q_removed, t)
        self.df = build_df(self, {
            'Durée (h)': t / 3600, 'Bi': Bi, 'Écart restant': Y, 'E': E, 'j': j, 'Chaleur retirée (kJ/kg)': self.q_removed / 1e3,
            'Puissance à évacuer (kW)': None if self.Q_removed is None else self.Q_removed / 1e3,
            'Masse en refroidissement (kg)': self.holdup})

    def _factors(self, h, a):
        def one(shape, D):
            return shape, D / 2, h * D / 2 / self.k, a
        if self.shape in ('plaque', 'cylindre', 'sphere'):
            return [one(self.shape, self.D)]
        if self.shape == 'brique':
            return [one('plaque', self.D), one('plaque', self.D2), one('plaque', self.D3)]
        if self.shape == 'cylindre_fini':
            return [one('cylindre', self.D), one('plaque', self.D2)]
        raise FoodError("method='serie' : pas de solution exacte pour l'ellipsoïde")


def references():
    from ThermodynamicCycles.References import cite
    return [cite('ashrae_refrigeration_2018', chapter='20', page='20.1 à 20.7', note='éq. 1 à 26, Examples 1 et 2'),
            cite('dincer_2003', chapter='6', page='449 et 450', note='Example 6.3')] + TransientSeries.references()
