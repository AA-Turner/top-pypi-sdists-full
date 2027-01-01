# -*- coding: utf-8 -*-
"""Choix d'une bande : plus petite largeur dont la vitesse nécessaire reste admise (DESIGN).

Vitesse nécessaire tirée de la capacité (table 5.5a), comparée à la vitesse maximale conseillée
pour la matière (table 5.5b, service sans poussière) ; puissance ensuite par ``BeltConveyor``.
Une largeur dont l'abaque
ne couvre pas la longueur est passée. Largeurs de 16 à 60 in, celles de l'abaque de puissance à vide. Pour 16 et 20 in, absentes de la
table 5.5(b), la vitesse de la largeur tabulée juste inférieure est retenue (prudent).

SOURCE (``references()``) : Couper et al. 2010, § 5.3, table 5.5, p. 74 et 75.

VALIDATION (test/Reference/test_vb113_solids.py), Example 5.4, p. 76, calculé / publié, rejoué à
    100 lb/ft3 (erreur de la source, voir ``BeltConveyor``) : 24 / 24 in ; 303 / 303 ft/min pour 350
    admis. Avec les 60 lb/ft3 de l'énoncé, la bande retenue est de 30 in à 310 ft/min : pas de
    valeur publiée.
"""
import math

from ThermodynamicCycles.SolidsHandling import BeltConveyor
from ThermodynamicCycles.SolidsHandling._units import (
    FT, IN, LB, SHORT_TON, SolidsHandlingError, clear_results, not_negative, positive)
from ThermodynamicCycles.results_frame import build_df, vider_si_refus

MATERIALS = ('pierre_minerai_morceaux', 'gravier', 'charbon_morceaux', 'minerai_pierre_concasses',
             'charbon_menu', 'sable', 'copeaux_grain')
#: Table 5.5(b) : largeur (in) -> vitesse maximale (ft/min) dans l'ordre de MATERIALS
MAX_SPEED = {
    12: (250, 300, 250, 350, 350, 350, 400), 18: (300, 350, 300, 400, 400, 400, 500),
    24: (350, 400, 350, 450, 450, 450, 600), 30: (400, 450, 400, 500, 500, 500, 700),
    36: (450, 500, 450, 550, 550, 550, 800), 42: (500, 550, 500, 550, 600, 600, 800),
    48: (550, 600, 550, 550, 650, 600, 800), 54: (550, 600, 600, 550, 700, 600, 800),
    60: (550, 600, 650, 550, 700, 600, 800), 66: (550, 600, 700, 550, 700, 600, 800),
    72: (550, 600, 700, 550, 700, 600, 800),
}


def max_speed(width_in, material):
    """Vitesse maximale conseillée, ft/min."""
    if material not in MATERIALS:
        raise SolidsHandlingError('matière %r : %s' % (material, ', '.join(MATERIALS)))
    return MAX_SPEED[max(w for w in MAX_SPEED if w <= width_in)][MATERIALS.index(material)]


class Object:
    INTERFACE = {
        'titre': "Dimensionnement d'un convoyeur à bande", 'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'm_dot', 'l': 'Débit de solide', 'u': 'kg/s', 'defaut': None},
            {'k': 'rho_bulk', 'l': 'Masse volumique en vrac', 'u': 'kg/m3', 'defaut': None},
            {'k': 'L', 'l': 'Distance horizontale', 'u': 'm', 'defaut': None},
            {'k': 'H', 'l': 'Hauteur de levée', 'u': 'm', 'defaut': 0.0},
            {'k': 'surcharge_angle', 'l': 'Angle de talus en marche', 'u': '°', 'defaut': None}],
        'choix': [{'k': 'material', 'l': 'Matière', 'options': [
            'pierre_minerai_morceaux', 'gravier', 'charbon_morceaux', 'minerai_pierre_concasses', 'charbon_menu',
            'sable', 'copeaux_grain'], 'defaut': 'pierre_minerai_morceaux'}],
        'resultats': [
            {'k': 'width', 'l': 'Largeur retenue', 'u': 'm'},
            {'k': 'speed', 'l': 'Vitesse nécessaire', 'u': 'm/s'},
            {'k': 'speed_max', 'l': 'Vitesse maximale conseillée', 'u': 'm/s'},
            {'k': 'W_dot', 'l': 'Puissance au tambour', 'u': 'W'}]}

    def __init__(self):
        self.Timestamp = None
        self.m_dot = self.rho_bulk = self.L = self.surcharge_angle = None
        self.H = 0.0
        self.material = 'pierre_minerai_morceaux'
        self.belt = None
        self.df = []

    def _abaque_couvre(self, w):
        """La longueur tient dans l'abaque de puissance à vide de cette largeur."""
        try:
            BeltConveyor.empty_power(w, math.hypot(self.L, self.H) / FT)
        except SolidsHandlingError:
            return False
        return True

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        positive(m_dot=self.m_dot, rho_bulk=self.rho_bulk, L=self.L)
        not_negative(H=self.H, surcharge_angle=self.surcharge_angle)
        W, rho = self.m_dot * 3600 / SHORT_TON, self.rho_bulk * FT ** 3 / LB
        for w in BeltConveyor.EMPTY_POWER:
            u = 100 * W / (BeltConveyor.reference_capacity(w, self.surcharge_angle) * rho / 100)
            u_max = max_speed(w, self.material)
            if u <= u_max and self._abaque_couvre(w):
                break
        else:
            raise SolidsHandlingError('aucune bande de 16 à 60 in ne passe %.0f t/h sur %.0f m'
                                      % (3.6 * self.m_dot, math.hypot(self.L, self.H)))
        self.width, self.speed, self.speed_max = w * IN, u * FT / 60, u_max * FT / 60
        b = self.belt = BeltConveyor.Object()
        b.m_dot, b.rho_bulk, b.L, b.H = self.m_dot, self.rho_bulk, self.L, self.H
        b.width, b.speed, b.surcharge_angle = self.width, self.speed, self.surcharge_angle
        b.calculate()
        self.W_dot = b.W_dot
        self.df = build_df(self, {'Largeur (m)': self.width, 'Vitesse (m/s)': self.speed,
                                  'Vitesse maximale (m/s)': self.speed_max,
                                  'Puissance au tambour (kW)': self.W_dot / 1000})


references = BeltConveyor.references
