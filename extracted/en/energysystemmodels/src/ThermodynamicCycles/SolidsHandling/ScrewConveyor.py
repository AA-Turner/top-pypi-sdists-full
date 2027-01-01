# -*- coding: utf-8 -*-
"""Vis d'Archimède : capacité, puissance et couple d'une vis donnée (COMPORTEMENT).

Deux méthodes, au choix (``method``) :

    'couper'     capacité lue par diamètre et classe de matière (table 5.4a), puissance
                 P = {[s n + F Q rho] L + 0,51 H W}/1e6   (HP ; tr/min, ft3/h, lb/ft3, ft, lb/h)
                 s : palier (table 5.4c), F : matière (table 5.4b)
    'saudemont'  Q = 60 phi (pi D^2/4) p n (1 - d)  m3/h ;   P = T (lambda L + H)/250  (ch ; t/h, m)
                 phi : remplissage 1/4, 1/3 ou 1/2 ; d : encombrement des supports ; lambda : 1,85 à 3

``W_shaft`` est la puissance à l'arbre. ``W_motor`` = ``motor_factor`` x W_shaft / rendement n'est
donnée que si ces deux valeurs le sont. En pente, la capacité 'couper' baisse selon p. 70.

SOURCES (``references()``) : Couper et al. 2010, § 5.3, table 5.4, p. 70 à 72 ; Saudemont 2002,
Techniques de l'Ingénieur AG 7 511, § 4.1, p. 13 et 14.

VALIDATION (test/Reference/test_vb113_solids.py), calculé / publié
    Couper, Example 5.3, p. 72 (carbonate de soude, 15 tonnes courtes/h, 100 ft, 12 ft, 12 in) :
        vitesse 37,6 / 37,6 tr/min ; à 40 tr/min P 2,97 / 2,97 HP ; moteur 3,99 / 3,99 HP ;
        couple 4676 / 4678 in.lb ; à 137 ft 4,00 / 4,00 HP et 6299 / 6300 in.lb.
    Saudemont, p. 14 : 12,76 / 12,75 m3/h (ciment, 250 mm, 65 tr/min) ; 1,036 / 1,036 ch (7 t/h, 20 m).

LIMITES
    * Puissance à vide négligée par Saudemont ; sa majoration forfaitaire de 1 ch n'est pas reprise.
    * Le facteur 1,25 de l'exemple 5.3 vient d'un catalogue de 1954 non détenu : il se saisit.
    * Au-delà de 150 ft environ, la source conseille un autre convoyeur (p. 70).
    * Vis à palettes et à ruban : débit inférieur de 10 à 20 % (Saudemont), non appliqué.
"""
import math

from ThermodynamicCycles.SolidsHandling._units import (
    CH, FT, HP, IN, LB, SolidsHandlingError, clear_results, not_negative, positive)
from ThermodynamicCycles.results_frame import build_df, vider_si_refus

#: Table 5.4(a) : diamètre (in) -> classe -> (vitesse maximale tr/min, ft3/h par tr/min)
CAPACITY = {
    6: {'I': (165, 2.27), 'II': (120, 1.5), 'IIX': (60, 1.5), 'III': (60, 0.75)},
    9: {'I': (150, 8.0), 'II': (100, 5.6), 'IIX': (50, 5.6), 'III': (50, 2.8)},
    12: {'I': (140, 19.3), 'II': (90, 13.3), 'IIX': (50, 13.3), 'III': (50, 6.7)},
    14: {'I': (130, 30.8), 'II': (85, 21.1), 'IIX': (45, 21.1), 'III': (45, 10.5)},
    16: {'I': (120, 46.6), 'II': (80, 31.4), 'IIX': (45, 31.4), 'III': (45, 15.7)},
    18: {'I': (115, 66.1), 'II': (75, 45.4), 'IIX': (40, 45.4), 'III': (40, 22.7)},
    20: {'I': (105, 95.0), 'II': (70, 62.1), 'IIX': (40, 62.1), 'III': (40, 31.1)},
}
#: Table 5.4(c) : facteur s par diamètre (in) et palier intermédiaire
BEARINGS = ('billes', 'regule_bronze_bois', 'bronze_autolubrifiant', 'fonte_dure')
BEARING_FACTOR = {
    4: (12, 21, 33, 50), 6: (18, 33, 54, 80), 9: (32, 54, 96, 130), 10: (38, 66, 114, 160),
    12: (55, 96, 171, 250), 14: (78, 135, 255, 350), 16: (106, 186, 336, 480), 18: (140, 240, 414, 600),
    20: (165, 285, 510, 700), 24: (230, 390, 690, 950),
}
#: p. 70 : pente (degrés) -> part de la capacité
SLOPE = ((8.0, 1.0), (20.0, 0.55), (30.0, 0.30), (45.0, 0.0))


def nominal_diameter(D, table):
    """Diamètre tabulé (in) correspondant à D (m), à 2 mm près."""
    positive(D=D)
    for d in table:
        if abs(d * IN - D) <= 0.002:
            return d
    raise SolidsHandlingError('diamètre %.0f mm absent de la table (pouces : %s)'
                              % (1000 * D, ', '.join(map(str, table))))


def slope_factor(L, H):
    """Part de la capacité conservée en pente ; L longueur de la vis, H hauteur de levée."""
    not_negative(H=H)
    positive(L=L)
    if H >= L:
        raise SolidsHandlingError('hauteur >= longueur : vis verticale non traitée')
    a = math.degrees(math.asin(H / L))
    if a <= SLOPE[0][0]:
        return 1.0
    for (a0, f0), (a1, f1) in zip(SLOPE, SLOPE[1:]):
        if a <= a1:
            return f0 + (f1 - f0) * (a - a0) / (a1 - a0)
    return 0.0


class Object:
    INTERFACE = {
        'titre': 'Convoyeur à vis', 'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'm_dot', 'l': 'Débit de solide', 'u': 'kg/s', 'defaut': None},
            {'k': 'rho_bulk', 'l': 'Masse volumique en vrac', 'u': 'kg/m3', 'defaut': None},
            {'k': 'D', 'l': 'Diamètre de la spire', 'u': 'm', 'defaut': None},
            {'k': 'speed_rpm', 'l': 'Vitesse de rotation', 'u': 'tr/min', 'defaut': None},
            {'k': 'L', 'l': 'Longueur de la vis', 'u': 'm', 'defaut': None},
            {'k': 'H', 'l': 'Hauteur de levée', 'u': 'm', 'defaut': 0.0},
            {'k': 'F_material', 'l': 'Facteur F de la matière (couper)', 'u': '', 'defaut': None},
            {'k': 'pitch', 'l': 'Pas de la spire (saudemont ; vide = diamètre)', 'u': 'm', 'defaut': None},
            {'k': 'fill', 'l': "Remplissage de l'auge (saudemont)", 'u': '', 'defaut': 0.3333333333333333},
            {'k': 'hanger_loss', 'l': 'Part perdue par les supports (saudemont)', 'u': '', 'defaut': 0.2},
            {'k': 'resistance', 'l': "Résistance à l'avancement lambda (saudemont)", 'u': '', 'defaut': None},
            {'k': 'motor_factor', 'l': 'Facteur de service du moteur', 'u': '', 'defaut': None},
            {'k': 'efficiency', 'l': 'Rendement de transmission', 'u': '', 'defaut': None}],
        'choix': [
            {'k': 'method', 'l': 'Méthode', 'options': ['couper', 'saudemont'], 'defaut': 'couper'},
            {'k': 'material_class', 'l': 'Classe de matière (couper)', 'options': ['I', 'II', 'IIX', 'III'],
             'defaut': 'II'},
            {'k': 'bearing', 'l': 'Palier intermédiaire (couper)', 'options': [
                'billes', 'regule_bronze_bois', 'bronze_autolubrifiant', 'fonte_dure'],
             'defaut': 'bronze_autolubrifiant'}],
        'resultats': [
            {'k': 'Q_max', 'l': 'Capacité à cette vitesse', 'u': 'm3/s'},
            {'k': 'load', 'l': 'Part de la capacité utilisée', 'u': ''},
            {'k': 'W_shaft', 'l': "Puissance à l'arbre", 'u': 'W'},
            {'k': 'W_motor', 'l': 'Puissance du moteur', 'u': 'W'},
            {'k': 'torque', 'l': "Couple à l'arbre", 'u': 'N.m'}]}

    def __init__(self):
        self.Timestamp = None
        self.method, self.material_class, self.bearing = 'couper', 'II', 'bronze_autolubrifiant'
        self.m_dot = self.rho_bulk = self.D = self.speed_rpm = self.L = None
        self.H = 0.0
        self.F_material = self.pitch = self.resistance = None
        self.fill, self.hanger_loss = 1 / 3, 0.2
        self.motor_factor = self.efficiency = None
        self.df = []

    def _couper(self):
        positive(F_material=self.F_material)
        if self.material_class not in ('I', 'II', 'IIX', 'III'):
            raise SolidsHandlingError('classe %r : I, II, IIX ou III' % (self.material_class,))
        if self.bearing not in BEARINGS:
            raise SolidsHandlingError('palier %r : %s' % (self.bearing, ', '.join(BEARINGS)))
        n_max, per_rpm = CAPACITY[nominal_diameter(self.D, CAPACITY)][self.material_class]
        if self.speed_rpm > n_max:
            raise SolidsHandlingError('%.0f tr/min : vitesse maximale conseillée %d tr/min' % (self.speed_rpm, n_max))
        self.Q_max = per_rpm * self.speed_rpm * slope_factor(self.L, self.H) * FT ** 3 / 3600
        s = BEARING_FACTOR[nominal_diameter(self.D, BEARING_FACTOR)][BEARINGS.index(self.bearing)]
        W = self.m_dot * 3600 / LB                      # lb/h, soit Q rho
        self.W_shaft = HP * ((s * self.speed_rpm + self.F_material * W) * self.L / FT + 0.51 * self.H / FT * W) / 1e6

    def _saudemont(self):
        pitch = self.D if self.pitch is None else self.pitch
        positive(resistance=self.resistance, pitch=pitch, fill=self.fill)
        if self.fill > 0.5 or not 0 <= self.hanger_loss < 1:
            raise SolidsHandlingError('remplissage de 0 à 1/2 et perte des supports de 0 à 1 exigés')
        self.Q_max = (self.fill * math.pi * self.D ** 2 / 4 * pitch * (1 - self.hanger_loss) * self.speed_rpm / 60)
        self.W_shaft = CH * self.m_dot * 3.6 / 250 * (self.resistance * self.L + self.H)

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        positive(m_dot=self.m_dot, rho_bulk=self.rho_bulk, D=self.D, speed_rpm=self.speed_rpm, L=self.L)
        not_negative(H=self.H)
        if self.method not in ('couper', 'saudemont'):
            raise SolidsHandlingError("méthode : 'couper' ou 'saudemont'")
        self._couper() if self.method == 'couper' else self._saudemont()
        Q = self.m_dot / self.rho_bulk
        if Q > self.Q_max * (1 + 1e-9):
            raise SolidsHandlingError('vis engorgée : %.2f m3/h demandés, capacité %.2f m3/h'
                                      % (3600 * Q, 3600 * self.Q_max))
        self.load = Q / self.Q_max
        self.torque = self.W_shaft / (2 * math.pi * self.speed_rpm / 60)
        self.W_motor = None
        if self.motor_factor is not None or self.efficiency is not None:
            positive(motor_factor=self.motor_factor, efficiency=self.efficiency)
            self.W_motor = self.motor_factor * self.W_shaft / self.efficiency
        self.df = build_df(self, {
            'Méthode': self.method, 'Capacité (m3/h)': 3600 * self.Q_max, 'Taux de charge': self.load,
            "Puissance à l'arbre (kW)": self.W_shaft / 1000, 'Couple (N.m)': self.torque,
            'Puissance moteur (kW)': None if self.W_motor is None else self.W_motor / 1000})


def references():
    from ThermodynamicCycles.References import cite
    return [cite('couper_2010', section='5.3', table='5.4', page='70 à 72', note='Example 5.3'),
            cite('saudemont_2002', section='4.1', page='AG 7 511-13 et 14')]
