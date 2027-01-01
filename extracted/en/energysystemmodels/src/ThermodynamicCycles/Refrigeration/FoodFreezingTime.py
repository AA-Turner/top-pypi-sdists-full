# -*- coding: utf-8 -*-
"""Durée de congélation d'un aliment et froid à fournir (COMPORTEMENT).

    durée = rho dH/(T_f - T_milieu) (P D/h + R D²/k_s)     D : plus petite dimension ; T_f : début de congélation

``method`` :
    plank                 dH = L_f ; P et R géométriques (1/2 et 1/8, 1/4 et 1/16, 1/6 et 1/24, brique : éq. d'Ede) ; congélation
                          seule, sans refroidissement avant ni après ;
    nagaoka, levy         Plank avec dH' = (1 + 0,008 T_i) dH, ou (1 + 0,008 (T_i - T_f)) dH, dH = c_l (T_i - T_f) + L_f
                          + c_s (T_f - T_c) ;
    cleland_earle         P et R de la table 5 d'ASHRAE (Plank, Stefan, Biot), T_c autre que -10 °C par l'éq. 32 ;
    cleland_earle_1984    P et R de la plaque (Sun, éq. 6.16 à 6.19), divisés par E ;
    hung_thompson         plaque de Hung et Thompson (ASHRAE, éq. 33 à 37), divisée par E ;
    pham                  Pham 1986 (Sun, éq. 6.29 à 6.35), divisé par E.
``E`` (forme autre que la plaque), choix ``E_method`` : cleland_1987 (ASHRAE éq. 60 à 63) ou hossain (ellipsoïde de même
section et de même volume, éq. 65).

SOURCES (``references()``) : ASHRAE Refrigeration 2018, ch. 20, p. 20.7 à 20.14 ; Sun 2012, ch. 6, p. 131 à 141 ; Smith 2011,
p. 288 à 290 ; Fellows 2000, p. 424 et 425 ; Wilhelm 2004, p. 203 et 204 ; Lewis 1996, p. 312.

VALIDATION (test/Reference/test_vb142_food_freezing.py), calculé / publié
    ASHRAE Refrigeration 2018, Example 3, p. 20.13 (cleland_earle, brique de boeuf 40 x 120 x 160 mm) : 5 239 / 5 250 s (-0,2 %),
        P 0,467 / 0,468 ; R 0,248 / 0,248.
    ASHRAE Refrigeration 2018, Example 4, p. 20.14 (hung_thompson, fût de jus 0,30 x 0,45 m) : 61 794 / 61 600 s (+0,3 %),
        E 2,193 / 2,193.
    Sun 2012, Example 6.1, p. 135 et 136 (plank, brique 1 x 0,6 x 0,25 m) : 18,65 / 18,7 h ; P et R lus sur abaque 0,3 et
        0,085, calculés 0,3 et 0,0847.
    Sun 2012, Example 6.2 (même brique) : nagaoka 22,57 / 22,41 h (+0,7 %) ; levy 22,88 / 22,41 h (+2,1 %) : le dH' imprimé,
        297,59 kJ/kg, ne vaut ni 1,04 ni 1,054 fois les 288,9 kJ/kg de la formule.
    Sun 2012, Example 6.3 (cleland_earle_1984, agneau 25 mm) : 2,290 / 2,289 h.
    Sun 2012, Example 6.4, p. 139 et 140 (pham, brique 1 x 0,6 x 0,25 m) : ÉCART. Plaque 40,06 / 41,37 h (-3,2 %) : la source
        prend 3 520 J/kg/K au lieu des 2 500 de son énoncé ; avec 3 520, 41,37 h (et un Stefan hors domaine).
        E : 1,183 / 1,494 : l'expression numérique que la source imprime vaut 1,183, pas 1,494 ; d'où 33,9 h au lieu de 27,7 h.
    Sun 2012, Example 6.5, p. 140 et 141 (plaque 8 mm) : levy 537,0 / 537 s ; cleland_earle_1984 475,2 / 475 s ; pham 464,2 / 464 s.
    Smith 2011, Example 11.2, p. 288 : 1 393 / 1 393 s ; Example 11.3 (carton 1 mm) : 2 650 / 2 653 s, avec le k = 0,07 W/m/K du
        calcul (l'énoncé imprime 0,7) ; Example 11.4, p. 289 et 290 (levy) : 959,0 / 959 s et 23,74 / 23,7 kW.
    Fellows 2000, Sample problem 21.1, p. 424 et 425 : cube 5 cm 2 648 / 2 648 s ; bloc 10 cm sous carton 26 845 / 26 700 s ;
        cube 2,5 cm 1 238 / 1 226 s (+1,0 %).
    Wilhelm 2004, Example 8.5, p. 203 et 204 : galette 1 cm 1 430 / 1 429 s.
    Lewis 1996, p. 312 : filet 2,5 cm 6 108 / 6 045 s (+1,0 %, arrondis de la source).

LIMITES
    * Domaine de chaque corrélation contrôlé (Bi, Stefan, Plank, dimensions) : au-delà, refus. L'éq. 32 est empirique : elle
      porte 1,65 Ste/k_s avec k_s en W/m/K, comme l'écrivent les deux sources.
    * Propriétés au début de congélation et congelées à fournir ; ``dH_vol`` remplace le calcul rho_s (L_f + c_s dT).
    * Un milieu relié est pris à sa température d'entrée sur toute la durée. Pas de décongélation, pas de perte de masse.
"""
import math

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort
from ThermodynamicCycles.Refrigeration._food_geometry import (
    SHAPES, FoodError, effective_h, load_and_outlet, medium_temperature, not_negative, positive, ratios, smallest)
from ThermodynamicCycles.results_frame import build_df, clear_results, vider_si_refus

METHODS = ('plank', 'nagaoka', 'levy', 'cleland_earle', 'cleland_earle_1984', 'hung_thompson', 'pham')
E_METHODS = ('cleland_1987', 'hossain')
SIMPLE = {'plaque': (1 / 2, 1 / 8), 'cylindre': (1 / 4, 1 / 16), 'sphere': (1 / 6, 1 / 24)}


def _domain(name, **bounds):
    """``bounds`` : grandeur=(valeur, min, max) ; refus nommé hors du domaine."""
    for k, (v, lo, hi) in bounds.items():
        if not lo - 1e-9 * abs(lo) <= v <= hi + 1e-9 * abs(hi):
            raise FoodError('%s : %s = %.3g hors du domaine publié (%g à %g)' % (name, k, v, lo, hi))


def brick_plank(b1, b2):
    """(P, R) d'une brique D x b1 D x b2 D, ASHRAE table 5 (P1, R1) ; cube : 1/6 et 1/24."""
    def xlog(x, *factors):                                        # (x - 1) ... ln(x/(x - 1)), nul en x = 1
        return 0.0 if x - 1 < 1e-12 else math.prod(factors) * (x - 1) * math.log(x / (x - 1))
    P = b1 * b2 / (2 * (b1 * b2 + b1 + b2))
    root = math.sqrt((b1 - b2) * (b1 - 1) + (b2 - 1) ** 2)
    R = (2 * b1 + 2 * b2 - 1) / 72
    if root > 1e-9:
        r, s = (b1 + b2 + 1 + root) / 3, (b1 + b2 + 1 - root) / 3
        R += (xlog(r, b1 - r, b2 - r) - xlog(s, b1 - s, b2 - s)) / (8 * root)
    return P, R


def table_5(shape, b1, b2, Pk, Ste, Bi):
    """(P, R) de Cleland et Earle, ASHRAE Refrigeration 2018, table 5, p. 20.8."""
    if shape == 'plaque':
        return 0.5072 + 0.2018 * Pk + Ste * (0.3224 * Pk + 0.0105 / Bi + 0.0681), 0.1684 + Ste * (0.2740 * Pk - 0.0135)
    if shape == 'cylindre':
        return 0.3751 + 0.0999 * Pk + Ste * (0.4008 * Pk + 0.0710 / Bi - 0.5865), 0.0133 + Ste * (0.0415 * Pk + 0.3957)
    if shape == 'sphere':
        return 0.1084 + 0.0924 * Pk + Ste * (0.231 * Pk - 0.3114 / Bi + 0.6739), 0.0784 + Ste * (0.0386 * Pk - 0.1694)
    P1, R1 = brick_plank(b1, b2)
    P2 = P1 * (1.026 + 0.5808 * Pk + Ste * (0.2296 * Pk + 0.0182 / Bi + 0.1050))
    R2 = R1 * (1.202 + Ste * (3.410 * Pk + 0.7336))
    return P2 + P1 * (0.1136 + Ste * (5.766 * P1 - 1.242)), R2 + R1 * (0.7344 + Ste * (49.89 * R1 - 2.900))


def equivalent_dimensionality(shape, b1, b2, Bi, method):
    """E, rapport de la durée de la plaque à celle de la forme ; ``Bi`` = h D/k_s."""
    if shape in SIMPLE:
        return {'plaque': 1.0, 'cylindre': 2.0, 'sphere': 3.0}[shape]
    if method == 'cleland_1987':                                  # ASHRAE éq. 60 à 63 et table 7
        def X(b):
            phi = 2.32 / b ** 1.77
            return phi / (Bi ** 1.34 + phi)
        E1 = X(b1) / b1 + (1 - X(b1)) * 0.73 / b1 ** 2.50
        E2 = X(b2) / b2 + (1 - X(b2)) * 0.50 / b2 ** 3.69
        if shape == 'cylindre_fini':
            return 1 + 2 * E1 if b1 > 1 else 2 + E2
        return 1 + E1 + E2
    if shape == 'brique':                                         # section b1 D², volume b1 b2 D³ (Sun éq. 6.36)
        b1, b2 = 4 * b1 / math.pi, 1.5 * b2
    elif shape == 'cylindre_fini':
        b1, b2 = (1.0, 1.5 * b2) if b1 == 1 else (4 * b1 / math.pi, 1.5 * math.pi / 4 * b2)
    half = Bi / 2                                                 # éq. 65 : Biot sur la demi-dimension
    return 1 + sum((1 + 2 / half) / (b ** 2 + 2 * b / half) for b in (b1, b2))


class Object:
    INTERFACE = {
        'titre': "Congélation d'un aliment (durée)", 'entrees': ['Medium_Inlet'], 'sorties': ['Medium_Outlet'],
        'parametres': [
            {'k': 'D', 'l': 'Épaisseur ou diamètre', 'u': 'm', 'defaut': None},
            {'k': 'D2', 'l': 'Deuxième dimension, ou hauteur du cylindre fini', 'u': 'm', 'defaut': None},
            {'k': 'D3', 'l': 'Plus grande dimension', 'u': 'm', 'defaut': None},
            {'k': 'T_initial', 'l': 'Température initiale (sans effet pour plank)', 'u': '°C', 'defaut': None},
            {'k': 'T_freeze', 'l': 'Température de début de congélation', 'u': '°C', 'defaut': None},
            {'k': 'T_center', 'l': 'Température finale au centre (sans effet pour plank)', 'u': '°C', 'defaut': None},
            {'k': 'T_medium', 'l': "Température du milieu (sans effet si un courant est relié)", 'u': '°C', 'defaut': None},
            {'k': 'h', 'l': "Coefficient d'échange en surface", 'u': 'W/m2/K', 'defaut': None},
            {'k': 'x_pack', 'l': "Épaisseur de l'emballage", 'u': 'm', 'defaut': None},
            {'k': 'k_pack', 'l': "Conductivité de l'emballage", 'u': 'W/m/K', 'defaut': None},
            {'k': 'rho_s', 'l': 'Masse volumique du produit congelé', 'u': 'kg/m3', 'defaut': None},
            {'k': 'rho_l', 'l': 'Masse volumique avant congélation (vide = congelé)', 'u': 'kg/m3', 'defaut': None},
            {'k': 'L_f', 'l': 'Chaleur latente de congélation', 'u': 'J/kg', 'defaut': None},
            {'k': 'c_l', 'l': 'Chaleur massique avant congélation', 'u': 'J/kg/K', 'defaut': None},
            {'k': 'c_s', 'l': 'Chaleur massique du produit congelé', 'u': 'J/kg/K', 'defaut': None},
            {'k': 'k_s', 'l': 'Conductivité du produit congelé', 'u': 'W/m/K', 'defaut': None},
            {'k': 'dH_vol', 'l': "Écart d'enthalpie de la méthode (vide = calculé)", 'u': 'J/m3', 'defaut': None},
            {'k': 'm_dot_product', 'l': 'Débit de produit (puissance à évacuer)', 'u': 'kg/s', 'defaut': None}],
        'choix': [
            {'k': 'shape', 'l': 'Forme',
             'options': ['plaque', 'cylindre', 'sphere', 'brique', 'cylindre_fini', 'ellipsoide'], 'defaut': 'plaque'},
            {'k': 'method', 'l': 'Méthode',
             'options': ['plank', 'nagaoka', 'levy', 'cleland_earle', 'cleland_earle_1984', 'hung_thompson', 'pham'],
             'defaut': 'pham'},
            {'k': 'E_method', 'l': 'Dimension équivalente E', 'options': ['cleland_1987', 'hossain'], 'defaut': 'cleland_1987'}],
        'resultats': [
            {'k': 't_freeze', 'l': 'Durée de congélation', 'u': 's'},
            {'k': 't_slab', 'l': 'Durée de la plaque de même épaisseur', 'u': 's'},
            {'k': 'E', 'l': 'Dimension équivalente E', 'u': ''},
            {'k': 'Bi', 'l': 'Nombre de Biot h D/k', 'u': ''},
            {'k': 'Ste', 'l': 'Nombre de Stefan', 'u': ''},
            {'k': 'Pk', 'l': 'Nombre de Plank', 'u': ''},
            {'k': 'P', 'l': 'Facteur P', 'u': ''},
            {'k': 'R', 'l': 'Facteur R', 'u': ''},
            {'k': 'q_removed', 'l': 'Chaleur retirée', 'u': 'J/kg'},
            {'k': 'Q_removed', 'l': 'Puissance à évacuer', 'u': 'W'},
            {'k': 'holdup', 'l': 'Masse de produit dans le congélateur', 'u': 'kg'},
            {'k': 'T_medium_out', 'l': 'Température du milieu en sortie', 'u': '°C'}],
        'exemple_entrees': [{'fluide': 'Air', 'debit_kg_s': 1.0, 't_c': -30.0, 'p_bar': 1.01325}]}

    def __init__(self):
        self.Timestamp = None
        self.Medium_Inlet, self.Medium_Outlet = FluidPort(), FluidPort()
        self.D = self.D2 = self.D3 = self.T_initial = self.T_freeze = self.T_center = self.T_medium = None
        self.h = self.x_pack = self.k_pack = self.rho_s = self.rho_l = self.L_f = self.c_l = self.c_s = self.k_s = None
        self.dH_vol = self.m_dot_product = None
        self.shape, self.method, self.E_method = 'plaque', 'pham', 'cleland_1987'
        clear_results(self)

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        if self.method not in METHODS or self.shape not in SHAPES or self.E_method not in E_METHODS:
            raise FoodError('méthode ou forme inconnue : %r, %r, %r' % (self.method, self.shape, self.E_method))
        positive(k_s=self.k_s, rho_s=self.rho_s)
        b1, b2 = ratios(self.shape, self.D, self.D2, self.D3)
        D, h, T_m, T_f = smallest(self.shape, self.D, self.D2), effective_h(self.h, self.x_pack, self.k_pack), \
            medium_temperature(self), self.T_freeze
        if T_f is None or not T_m < T_f:
            raise FoodError('il faut T_milieu < T_freeze (reçu %g et %r °C)' % (T_m, T_f))
        sensible = self.method != 'plank'
        if sensible:
            positive(c_l=self.c_l, c_s=self.c_s)
            if not (T_m < self.T_center < T_f <= self.T_initial):
                raise FoodError('il faut T_milieu < T_center < T_freeze <= T_initial (reçu %g, %g, %g, %g °C)'
                                % (T_m, self.T_center, T_f, self.T_initial))
        if self.dH_vol is None or self.method in ('plank', 'nagaoka', 'levy', 'pham'):
            positive(L_f=self.L_f)
            if self.dH_vol is not None:
                raise FoodError('dH_vol : sans effet pour cette méthode, qui part de L_f ; laisser vide')
        Bi = h * D / self.k_s
        t_slab, E, dH, Ste, Pk, P, R = getattr(self, '_' + {'nagaoka': 'plank', 'levy': 'plank'}.get(self.method, self.method))(
            D, h, T_m, T_f, Bi, b1, b2)
        t = t_slab / E
        if sensible and self.L_f is not None:
            self.q_removed = self.c_l * (self.T_initial - T_f) + self.L_f + self.c_s * (T_f - self.T_center)
        elif not sensible:
            self.q_removed = self.L_f
        else:
            self.q_removed = None      # recalcul sans L_f : pas de valeur du calcul précédent
        if self.q_removed is None and self.m_dot_product is not None:
            raise FoodError('m_dot_product : donner aussi L_f pour calculer la puissance à évacuer')
        self.t_freeze, self.E, self.Bi, self.Ste, self.Pk, self.P, self.R = t, E, Bi, Ste, Pk, P, R
        self.t_slab = t_slab if self.method in ('cleland_earle_1984', 'hung_thompson', 'pham') else None
        self.E = self.E if self.t_slab is not None else None
        load_and_outlet(self, self.q_removed, t)
        self.df = build_df(self, {
            'Durée (h)': t / 3600, 'Bi': Bi, 'Stefan': Ste, 'Plank': Pk, 'P': P, 'R': R, 'E': self.E,
            'Chaleur retirée (kJ/kg)': None if self.q_removed is None else self.q_removed / 1e3,
            'Puissance à évacuer (kW)': None if self.Q_removed is None else self.Q_removed / 1e3,
            'Masse dans le congélateur (kg)': self.holdup})

    # ------------------------------------------------------------------ méthodes : (durée, E, dH, Ste, Pk, P, R)
    def _plank(self, D, h, T_m, T_f, Bi, b1, b2):
        if self.shape in SIMPLE:
            P, R = SIMPLE[self.shape]
        elif self.shape == 'brique':
            P, R = brick_plank(b1, b2)
        else:
            raise FoodError('%s : P et R donnés pour plaque, cylindre, sphere et brique' % self.method)
        dH = self.L_f
        if self.method != 'plank':
            dT = self.T_initial - (T_f if self.method == 'levy' else 0.0)
            not_negative(**{'T_initial (nagaoka, °C)': dT})
            dH = (1 + 0.008 * dT) * (self.c_l * (self.T_initial - T_f) + self.L_f + self.c_s * (T_f - self.T_center))
        dH *= self.rho_s
        return dH / (T_f - T_m) * (P * D / h + R * D ** 2 / self.k_s), 1.0, dH, None, None, P, R

    def _numbers(self, T_m, T_f, dH):
        """(Stefan, Plank), éq. 29 et 30 d'ASHRAE."""
        rho_l = self.rho_l if self.rho_l is not None else self.rho_s
        positive(rho_l=rho_l)
        return self.rho_s * self.c_s * (T_f - T_m) / dH, rho_l * self.c_l * (self.T_initial - T_f) / dH

    def _dH(self, T_f, T_ref, precooling=False):
        """Écart d'enthalpie volumique de T_f (ou T_initial) à T_ref."""
        if self.dH_vol is not None:
            positive(dH_vol=self.dH_vol)
            return self.dH_vol
        dH = self.rho_s * (self.L_f + self.c_s * (T_f - T_ref))
        if precooling:
            dH += (self.rho_l or self.rho_s) * self.c_l * (self.T_initial - T_f)
        return dH

    def _final(self, Ste, T_m, T_ref):
        """Correction de température finale au centre, éq. 32 et 37."""
        if not T_ref > T_m:
            raise FoodError('milieu à %.1f °C : il faut moins que la température de référence %g °C' % (T_m, T_ref))
        return 1 - 1.65 * Ste / self.k_s * math.log((self.T_center - T_m) / (T_ref - T_m))

    def _cleland_earle(self, D, h, T_m, T_f, Bi, b1, b2):
        if self.shape not in SIMPLE and self.shape != 'brique':
            raise FoodError('cleland_earle : plaque, cylindre, sphere ou brique')
        dH = self._dH(T_f, -10.0)
        Ste, Pk = self._numbers(T_m, T_f, dH)
        if self.shape == 'plaque':
            _domain(self.method, **{'h (W/m2/K)': (h, 10, 500), 'D (m)': (D, 0, 0.12),
                                    'T_initial (°C)': (self.T_initial, T_f, 40), 'T_milieu (°C)': (T_m, -45, -15)})
        elif self.shape == 'brique':
            _domain(self.method, Ste=(Ste, 0.155, 0.345), Pk=(Pk, 0, 0.55), Bi=(Bi, 0, 22), beta1=(b1, 1, 4), beta2=(b2, 1, 4))
        else:
            _domain(self.method, Ste=(Ste, 0.155, 0.345), Pk=(Pk, 0, 0.55), Bi=(Bi, 0.5, 4.5))
        P, R = table_5(self.shape, b1, b2, Pk, Ste, Bi)
        t = dH / (T_f - T_m) * (P * D / h + R * D ** 2 / self.k_s) * self._final(Ste, T_m, -10.0)
        return t, 1.0, dH, Ste, Pk, P, R

    def _cleland_earle_1984(self, D, h, T_m, T_f, Bi, b1, b2):
        dH = self._dH(T_f, -10.0)
        Ste, Pk = self._numbers(T_m, T_f, dH)
        _domain(self.method, Ste=(Ste, 0.15, 0.35), Pk=(Pk, 0, 0.55), Bi=(Bi, 0.2, 20))
        P = 0.5 * (1.026 + 0.5808 * Pk + Ste * (0.2296 * Pk + 0.105))
        R = 0.125 * (1.202 + Ste * (3.410 * Pk + 0.7336))
        t = dH / (T_f - T_m) * (P * D / h + R * D ** 2 / self.k_s) * self._final(Ste, T_m, -10.0)
        return t, self._E(b1, b2, Bi), dH, Ste, Pk, P, R

    def _hung_thompson(self, D, h, T_m, T_f, Bi, b1, b2):
        dH = self._dH(T_f, -18.0, precooling=True)
        Ste, Pk = self._numbers(T_m, T_f, dH)
        rho_l = self.rho_l if self.rho_l is not None else self.rho_s
        dT = (T_f - T_m) + ((self.T_initial - T_f) ** 2 * rho_l * self.c_l / 2
                            - (T_f - self.T_center) ** 2 * self.rho_s * self.c_s / 2) / dH
        U = dT / (T_f - T_m)
        P = 0.7306 - 1.083 * Pk + Ste * (15.40 * U - 15.43 + 0.01329 * Ste / Bi)
        R = 0.2079 - 0.2656 * U * Ste
        positive(P=P, R=R)
        t = dH / dT * (P * D / h + R * D ** 2 / self.k_s) * self._final(Ste, T_m, -18.0)
        return t, self._E(b1, b2, Bi), dH, Ste, Pk, P, R

    def _pham(self, D, h, T_m, T_f, Bi, b1, b2):
        Ste, Pk = self._numbers(T_m, T_f, self.rho_s * self.L_f)
        _domain(self.method, Ste=(Ste, 0.11, 0.36), Pk=(Pk, 0.03, 0.61), Bi=(Bi / 2, 0.02, 11))
        T3 = 1.8 + 0.263 * self.T_center + 0.105 * T_m            # éq. 6.32, températures en °C
        rho_l = self.rho_l if self.rho_l is not None else self.rho_s
        dH1, dH2 = rho_l * self.c_l * (self.T_initial - T3), self.rho_s * (self.L_f + self.c_s * (T3 - self.T_center))
        dT1, dT2 = (self.T_initial + T3) / 2 - T_m, T3 - T_m
        positive(**{'T_initial - T3': self.T_initial - T3, 'T3 - T_milieu': dT2})
        t = D / (2 * h) * (dH1 / dT1 + dH2 / dT2) * (1 + Bi / 4)
        return t, self._E(b1, b2, Bi), None, Ste, Pk, None, None

    def _E(self, b1, b2, Bi):
        return equivalent_dimensionality(self.shape, b1, b2, Bi, self.E_method)


def references():
    from ThermodynamicCycles.References import cite
    return [cite('ashrae_refrigeration_2018', chapter='20', page='20.7 à 20.14', note='éq. 27 à 65, Examples 3 et 4'),
            cite('sun_2012_frozen', chapter='6', page='131 à 141', note='Examples 6.1 à 6.5'),
            cite('smith_2011_food', chapter='11', page='288 à 290', note='Examples 11.2 à 11.4'),
            cite('fellows_2000', chapter='21', page='424 et 425', note='Sample problem 21.1'),
            cite('wilhelm_2004', chapter='8', page='203 et 204', note='Example 8.5'),
            cite('lewis_1996', chapter='10', page='311 et 312', note='filets de poisson')]
