# -*- coding: utf-8 -*-
"""Convoyeur à bande en auge (45°) : remplissage et puissance d'une bande donnée (COMPORTEMENT).

    P = (0,4 + L/300) W/100 + 0,001 H W + P0 u/100     (HP ; ft, tonnes courtes/h, ft/min)
    capacité = C(largeur, talus) x u/100 x rho/100     (tonnes courtes/h ; table 5.5a, lb/ft3)

L : distance HORIZONTALE, H : levée. P0 (bande à vide, HP par 100 ft/min) est lu sur l'abaque 5.5(c),
numérisé ici en droites (ordonnée à l'origine, valeur au bout du tracé), à 0,1 HP près environ ; la
longueur y est celle du convoyeur. Talus : angle en marche, 0 à 30°, interpolé entre colonnes.

SOURCE (``references()``) : Couper et al. 2010, § 5.3, table 5.5, p. 74 et 75.

VALIDATION (test/Reference/test_vb113_solids.py), calculé / publié
    Example 5.4, p. 76 (400 tonnes courtes/h, 1200 ft, pente 5°, bande de 24 in à 303 ft/min) :
        P 69,0 / 69,0 HP ; P0 3,11 / 3,1 ; longueur 1204,6 / 1205 ft ; levée 105,0 / 105 ft.
    Example 5.3, p. 72 : bande de 14 in, 267 ft/min, 60 lb/ft3 : 61,5 / 61,5 tonnes courtes/h.
    ERREUR DE LA SOURCE : l'Example 5.4 oublie la masse volumique (60 lb/ft3 au lieu des 100 de la
        table) dans sa vitesse de 303 ft/min. La bande de 24 in devrait tourner à 505 ft/min, au-delà
        de ses 350 admis. Le test rejoue l'exemple à 100 lb/ft3 ; la puissance n'en dépend pas.

LIMITES : pertes de la transmission et du moteur en sus (10 à 20 % selon la source) ; bande plate,
descente et freinage non traités ; aucune règle CEMA ni DIN 22101 (non détenues).
"""
import math

from ThermodynamicCycles.SolidsHandling._units import (
    FT, HP, IN, LB, SHORT_TON, SolidsHandlingError, clear_results, not_negative, positive)
from ThermodynamicCycles.results_frame import build_df, vider_si_refus

ANGLES = (0.0, 10.0, 20.0, 30.0)
#: Table 5.5(a), auge à 45° : largeur (in) -> tonnes courtes/h à 100 ft/min et 100 lb/ft3
CAPACITY = {
    14: (27.99, 33.00, 38.40, 43.80), 16: (38.70, 45.60, 52.50, 60.00), 18: (51.00, 60.00, 69.00, 78.60),
    20: (65.10, 76.20, 87.90, 100.0), 24: (98.10, 114.9, 132.0, 149.7), 30: (160.8, 187.5, 214.8, 243.6),
    36: (238.5, 277.8, 318.0, 360.3), 42: (331.8, 385.8, 441.3, 499.5), 48: (440.1, 511.5, 584.4, 661.2),
    54: (563.1, 654.6, 747.9, 845.7), 60: (702.0, 815.4, 931.2, 1053.0), 66: (856.5, 994.2, 1134.9, 1282.8),
    72: (1026.0, 1190.1, 1358.4, 1535.4),
}
#: Abaque 5.5(c) : largeur (in) -> (HP à longueur nulle, HP au bout, longueur du bout en ft)
EMPTY_POWER = {
    16: (0.2, 1.35, 800), 18: (0.25, 2.0, 1000), 20: (0.35, 2.55, 1200), 24: (0.4, 4.0, 1600),
    30: (0.5, 7.2, 2200), 36: (0.55, 9.45, 2200), 42: (0.7, 10.85, 2200), 48: (0.8, 12.75, 2200),
    54: (0.9, 14.7, 2200), 60: (0.95, 16.45, 2200),
}


def nominal_width(width, table):
    """Largeur tabulée (in) correspondant à ``width`` (m), à 2 mm près."""
    positive(width=width)
    for w in table:
        if abs(w * IN - width) <= 0.002:
            return w
    raise SolidsHandlingError('largeur %.0f mm absente de la table (pouces : %s)'
                              % (1000 * width, ', '.join(map(str, table))))


def reference_capacity(width_in, angle):
    """Tonnes courtes/h à 100 ft/min et 100 lb/ft3 (table 5.5a)."""
    if not 0 <= angle <= 30:
        raise SolidsHandlingError('talus de 0 à 30° exigé (reçu %r)' % (angle,))
    row = CAPACITY[width_in]
    i = min(int(angle // 10), 2)
    return row[i] + (row[i + 1] - row[i]) * (angle - ANGLES[i]) / 10


def empty_power(width_in, length_ft):
    """HP par 100 ft/min de la bande à vide ; refus au-delà du tracé de l'abaque."""
    if width_in not in EMPTY_POWER:
        raise SolidsHandlingError("bande de %g in absente de l'abaque 5.5(c)" % width_in)
    p0, p1, end = EMPTY_POWER[width_in]
    if length_ft > end:
        raise SolidsHandlingError("%.0f m : au-delà de l'abaque pour cette largeur (%.0f m)"
                                  % (length_ft * FT, end * FT))
    return p0 + (p1 - p0) * length_ft / end


class Object:
    INTERFACE = {
        'titre': 'Convoyeur à bande', 'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'm_dot', 'l': 'Débit de solide', 'u': 'kg/s', 'defaut': None},
            {'k': 'rho_bulk', 'l': 'Masse volumique en vrac', 'u': 'kg/m3', 'defaut': None},
            {'k': 'width', 'l': 'Largeur de bande', 'u': 'm', 'defaut': None},
            {'k': 'speed', 'l': 'Vitesse de bande', 'u': 'm/s', 'defaut': None},
            {'k': 'L', 'l': 'Distance horizontale', 'u': 'm', 'defaut': None},
            {'k': 'H', 'l': 'Hauteur de levée', 'u': 'm', 'defaut': 0.0},
            {'k': 'surcharge_angle', 'l': 'Angle de talus en marche', 'u': '°', 'defaut': None},
            {'k': 'slope_max_deg', 'l': 'Pente maximale de la matière (vide = non contrôlée)', 'u': '°',
             'defaut': None}],
        'choix': [{'k': 'material', 'l': 'Matière, pour contrôler la vitesse maximale', 'options': [
            'non_controlee', 'pierre_minerai_morceaux', 'gravier', 'charbon_morceaux', 'minerai_pierre_concasses',
            'charbon_menu', 'sable', 'copeaux_grain'], 'defaut': 'non_controlee'}],
        'resultats': [
            {'k': 'capacity', 'l': 'Capacité à cette vitesse', 'u': 'kg/s'},
            {'k': 'load', 'l': 'Part de la capacité utilisée', 'u': ''},
            {'k': 'W_empty', 'l': 'Puissance à vide', 'u': 'W'},
            {'k': 'W_horizontal', 'l': 'Puissance de translation', 'u': 'W'},
            {'k': 'W_lift', 'l': 'Puissance de levée', 'u': 'W'},
            {'k': 'W_dot', 'l': 'Puissance au tambour', 'u': 'W'}]}

    def __init__(self):
        self.Timestamp = None
        self.m_dot = self.rho_bulk = self.width = self.speed = self.L = self.surcharge_angle = None
        self.H = 0.0
        self.material, self.slope_max_deg = 'non_controlee', None
        self.df = []

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        positive(m_dot=self.m_dot, rho_bulk=self.rho_bulk, speed=self.speed, L=self.L)
        not_negative(H=self.H, surcharge_angle=self.surcharge_angle)
        w = nominal_width(self.width, CAPACITY)
        slope = math.degrees(math.atan2(self.H, self.L))
        if self.slope_max_deg is not None and slope > self.slope_max_deg:
            raise SolidsHandlingError('pente de %.1f° : au-delà des %.1f° admis pour la matière (table 5.3)'
                                      % (slope, self.slope_max_deg))
        if self.material != 'non_controlee':
            from ThermodynamicCycles.SolidsHandling.BeltConveyorDesign import max_speed
            u_max = max_speed(w, self.material) * FT / 60
            if self.speed > u_max * (1 + 1e-9):
                raise SolidsHandlingError('%.2f m/s : vitesse maximale conseillée %.2f m/s pour cette largeur et '
                                          'cette matière (table 5.5b)' % (self.speed, u_max))
        u, W = self.speed * 60 / FT, self.m_dot * 3600 / SHORT_TON
        rho = self.rho_bulk * FT ** 3 / LB
        self.capacity = reference_capacity(w, self.surcharge_angle) * u / 100 * rho / 100 * SHORT_TON / 3600
        self.load = self.m_dot / self.capacity
        if self.load > 1 + 1e-9:
            raise SolidsHandlingError('bande débordée : %.1f t/h demandés, capacité %.1f t/h'
                                      % (3.6 * self.m_dot, 3.6 * self.capacity))
        self.length = math.hypot(self.L, self.H)
        self.W_empty = HP * empty_power(w, self.length / FT) * u / 100
        self.W_horizontal = HP * (0.4 + self.L / FT / 300) * W / 100
        self.W_lift = HP * 0.001 * self.H / FT * W
        self.W_dot = self.W_empty + self.W_horizontal + self.W_lift
        self.df = build_df(self, {
            'Capacité (t/h)': 3.6 * self.capacity, 'Taux de charge': self.load,
            'À vide (kW)': self.W_empty / 1000, 'Translation (kW)': self.W_horizontal / 1000,
            'Levée (kW)': self.W_lift / 1000, 'Puissance au tambour (kW)': self.W_dot / 1000})


def references():
    from ThermodynamicCycles.References import cite
    return [cite('couper_2010', section='5.3', table='5.5', page='74 à 76', note='Example 5.4')]
