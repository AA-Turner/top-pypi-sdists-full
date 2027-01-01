# -*- coding: utf-8 -*-
"""Dimensionnement d'un séparateur huile / eau gravitaire : surface, diamètre, niveaux (DESIGN).

La goutte ``d_drop`` de la phase dispersée doit atteindre l'interface (mêmes lois que ``OilWaterSeparator``) :

    vertical     A = Q/u ; hauteur = ``H_D`` x diamètre ; déversoir léger à ``light_level`` de la hauteur ;
                 bande de dispersion de ``band`` fois la hauteur, traversée en ``t_band``
                 (Towler : 2 à 5 min conseillées, à contrôler par l'utilisateur)
    horizontal   ballon plein ; diamètre imposé, ou le plus petit qui tient le Reynolds ``Re_max`` ;
                 longueur utile L = h Q/(A_c u), plus ``L_ends`` pour l'entrée et la sortie

Interface : ``interface_level`` (part de la hauteur ou du diamètre). Vide : mi-hauteur en vertical (Towler),
sections dans le rapport des débits en horizontal (Couper). ``D`` imposé en vertical (diamètre
normalisé) est refusé s'il est trop petit. ``separator`` est le ``OilWaterSeparator`` obtenu.

SOURCES (``references()``) : Towler & Sinnott 2022, § 16.4.1, p. 605 à 608 ; Couper et al. 2010, § 18.3,
p. 642 à 644.

VALIDATION (test/Reference/test_vb112_separators.py), calculé / publié
    Towler, Example 16.4, p. 607 et 608 : aire 1,133 / 1,16 m2 (-2,3 % : le livre arrondit 1,226 à 1,2 mm/s) ;
        diamètre 1,20 / 1,2 m ; hauteur 2,40 / 2,4 m ; bande 196 / 200 s ; déversoirs 2,16 / 2,16 et
        2,07 / 2,06 m ; tubulure d'entrée 46 / 47 mm.
    Couper, Example 18.1, p. 644 : longueur utile 12,26 / 12,25 ft (D 3 ft), 10,51 / 10,50 (3,5 ft),
        7,35 / 7,35 (5 ft) ; interface à 0,7286 / 0,7286 D.

ÉCART DOCUMENTÉ, NON CORRIGÉ : pour un Reynolds de 5000, le diamètre est de 6,43 ft ici et de 5 ft dans
l'exemple 18.1, qui calcule la vitesse sur la section entière du ballon (voir ``OilWaterSeparator``).

LIMITES : celles de ``OilWaterSeparator`` ; ni épaisseur, ni fonds, ni chicanes, ni coalesceur ; seule la
phase dispersée fixe la taille, la goutte de l'autre phase se lit dans ``d_min_light`` ou ``d_min_heavy``.
"""
import math

from scipy.optimize import brentq

from ThermodynamicCycles.Separation import OilWaterSeparator as ows
from ThermodynamicCycles.Separation._common import SeparationError, clear_results, fraction, positive
from ThermodynamicCycles.results_frame import build_df, vider_si_refus


class Object:
    INTERFACE = {
        'titre': "Dimensionnement d'un séparateur huile / eau", 'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'm_dot_light', 'l': 'Débit de la phase légère (huile)', 'u': 'kg/s', 'defaut': None},
            {'k': 'm_dot_heavy', 'l': 'Débit de la phase lourde (eau)', 'u': 'kg/s', 'defaut': None},
            {'k': 'rho_light', 'l': 'Masse volumique de la phase légère', 'u': 'kg/m3', 'defaut': None},
            {'k': 'rho_heavy', 'l': 'Masse volumique de la phase lourde', 'u': 'kg/m3', 'defaut': None},
            {'k': 'mu_light', 'l': 'Viscosité de la phase légère', 'u': 'Pa.s', 'defaut': None},
            {'k': 'mu_heavy', 'l': 'Viscosité de la phase lourde', 'u': 'Pa.s', 'defaut': None},
            {'k': 'd_drop', 'l': 'Goutte à séparer', 'u': 'm', 'defaut': 0.00015},
            {'k': 'u_max', 'l': 'Plafond de la vitesse de décantation', 'u': 'm/s', 'defaut': 0.004},
            {'k': 'D', 'l': 'Diamètre imposé (vide = calculé)', 'u': 'm', 'defaut': None},
            {'k': 'interface_level', 'l': "Interface, part de la hauteur (vide = règle de la source)", 'u': '',
             'defaut': None},
            {'k': 'H_D', 'l': 'Hauteur / diamètre (vertical)', 'u': '', 'defaut': 2.0},
            {'k': 'light_level', 'l': 'Déversoir léger, part de la hauteur (vertical)', 'u': '', 'defaut': 0.9},
            {'k': 'band', 'l': 'Bande de dispersion, part de la hauteur (vertical)', 'u': '', 'defaut': 0.1},
            {'k': 'Re_max', 'l': 'Reynolds maximal (horizontal, diamètre calculé)', 'u': '', 'defaut': 5000.0},
            {'k': 'L_ends', 'l': "Longueur d'entrée et de sortie (horizontal)", 'u': 'm', 'defaut': 0.6096},
            {'k': 'V_inlet', 'l': "Vitesse dans la tubulure d'entrée", 'u': 'm/s', 'defaut': 1.0}],
        'choix': [
            {'k': 'orientation', 'l': 'Cuve', 'options': ['vertical', 'horizontal'], 'defaut': 'vertical'},
            {'k': 'criterion', 'l': 'Critère (horizontal)', 'options': ['trajet', 'aire_interface'],
             'defaut': 'trajet'},
            {'k': 'dispersed', 'l': 'Phase dispersée', 'options': ['auto', 'legere', 'lourde', 'les_deux'],
             'defaut': 'auto'},
            {'k': 'drag_law', 'l': 'Loi de traînée des gouttes', 'options': ['stokes', 'schiller_naumann'],
             'defaut': 'stokes'}],
        'resultats': [
            {'k': 'D_vessel', 'l': 'Diamètre retenu', 'u': 'm'},
            {'k': 'A_interface', 'l': "Aire de l'interface", 'u': 'm2'},
            {'k': 'H', 'l': 'Hauteur (vertical)', 'u': 'm'},
            {'k': 'L', 'l': 'Longueur utile (horizontal)', 'u': 'm'},
            {'k': 'L_total', 'l': 'Longueur totale (horizontal)', 'u': 'm'},
            {'k': 'z_interface', 'l': "Hauteur de l'interface", 'u': 'm'},
            {'k': 'z_light', 'l': 'Déversoir de la phase légère (vertical)', 'u': 'm'},
            {'k': 'z_heavy', 'l': 'Déversoir de la phase lourde (vertical)', 'u': 'm'},
            {'k': 't_band', 'l': 'Traversée de la bande de dispersion (vertical)', 'u': 's'},
            {'k': 'D_inlet', 'l': "Diamètre minimal de la tubulure d'entrée", 'u': 'm'},
            {'k': 'd_min_light', 'l': 'Plus petite goutte légère séparée', 'u': 'm'},
            {'k': 'd_min_heavy', 'l': 'Plus petite goutte lourde séparée', 'u': 'm'},
            {'k': 'load', 'l': 'Part de la capacité utilisée', 'u': ''},
            {'k': 'Re', 'l': 'Reynolds de la couche traversée (horizontal)', 'u': ''},
            {'k': 'dispersed_used', 'l': 'Phase dispersée retenue', 'u': ''}]}

    def __init__(self):
        self.Timestamp = None
        self.m_dot_light = self.m_dot_heavy = self.rho_light = self.rho_heavy = None
        self.mu_light = self.mu_heavy = self.D = self.interface_level = None
        self.d_drop, self.u_max = 150e-6, 4e-3
        self.H_D, self.light_level, self.band = 2.0, 0.9, 0.1
        self.Re_max, self.L_ends, self.V_inlet = 5000.0, 0.6096, 1.0
        self.orientation, self.criterion, self.dispersed = 'vertical', 'trajet', 'auto'
        self.drag_law = 'stokes'
        self.separator = None
        clear_results(self)

    def _separator(self, **geometry):
        s = ows.Object()
        for k in ('m_dot_light', 'm_dot_heavy', 'rho_light', 'rho_heavy', 'mu_light', 'mu_heavy', 'd_drop', 'u_max',
                  'orientation', 'criterion', 'dispersed', 'drag_law'):
            setattr(s, k, getattr(self, k))
        for k, v in geometry.items():
            setattr(s, k, v)
        s.calculate()
        return s

    def _vertical(self, Q, u, crossed):
        positive(H_D=self.H_D)
        fraction(light_level=self.light_level, band=self.band)
        D = math.sqrt(4 / math.pi * max(Q[k] / u[k] for k in crossed))
        if self.D is not None:
            if self.D < D * (1 - 1e-9):
                raise SeparationError('diamètre imposé %.3f m trop petit : %.3f m nécessaires' % (self.D, D))
            D = self.D
        level = 0.5 if self.interface_level is None else self.interface_level
        H = self.H_D * D
        if level + self.band > self.light_level or level < self.band:
            raise SeparationError('interface à %g de la hauteur : la bande de dispersion (%g) atteint le fond ou le '
                                  'déversoir léger (%g)' % (level, self.band, self.light_level))
        s = self._separator(D=D, z_light=self.light_level * H, z_interface=level * H)
        self.H, self.z_light, self.z_heavy = H, s.z_light, s.z_weir_heavy
        self.t_band = self.band * H / min(u[k] for k in crossed)
        return s

    def _horizontal(self, Q, u, crossed):
        if self.L_ends is None or not self.L_ends >= 0:
            raise SeparationError('L_ends : valeur >= 0 exigée (reçu %r)' % (self.L_ends,))
        level = self.interface_level
        if level is None:
            part = Q['heavy'] / (Q['heavy'] + Q['light'])
            level = brentq(lambda z: ows.circle_section(1.0, z)[0] - part * math.pi / 4, 0.0, 1.0, xtol=1e-14)
        section, w = ows.layers(1.0, level)                    # ballon de diamètre 1
        nu = {'heavy': self.mu_heavy / self.rho_heavy, 'light': self.mu_light / self.rho_light}
        Re_D = max(section[k][2] * Q[k] / section[k][1] / nu[k] for k in crossed)     # Re x D
        D = self.D
        if D is None:
            positive(Re_max=self.Re_max)
            D = Re_D / self.Re_max
        elif Re_D / D > ows.FLOW_QUALITY[-1][0]:
            raise SeparationError('Reynolds %.0f : mauvaise séparation annoncée au-delà de %d (p. 642), augmenter le '
                                  'diamètre' % (Re_D / D, ows.FLOW_QUALITY[-1][0]))
        L = max(Q[k] / u[k] * (1 / w if self.criterion == 'aire_interface' else section[k][0] / section[k][1])
                for k in crossed) / D
        s = self._separator(D=D, L=L, z_interface=level * D)
        self.L, self.L_total, self.Re = L, L + self.L_ends, Re_D / D
        return s

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        self.separator = None
        Q_l, Q_h = ows.check_liquids(self)
        positive(V_inlet=self.V_inlet)
        if self.D is not None:
            positive(D=self.D)
        if self.interface_level is not None:
            fraction(interface_level=self.interface_level)
        psi = ows.dispersion_factor(Q_l, Q_h, self.rho_light, self.rho_heavy, self.mu_light, self.mu_heavy)
        _, crossed = ows.crossed_layers(self.dispersed, psi)
        fluid = {'heavy': (self.rho_heavy, self.mu_heavy), 'light': (self.rho_light, self.mu_light)}
        u = {k: ows.design_velocity(self.d_drop, self.rho_heavy - self.rho_light, *fluid[k], self.u_max,
                                    self.drag_law)
             for k in crossed}
        Q = {'heavy': Q_h, 'light': Q_l}
        s = (self._vertical if self.orientation == 'vertical' else self._horizontal)(Q, u, crossed)
        self.separator = s
        self.D_vessel, self.A_interface, self.z_interface = s.D, s.A_interface, s.z_i
        self.D_inlet = math.sqrt(4 * (Q_l + Q_h) / (math.pi * self.V_inlet))
        self.d_min_light, self.d_min_heavy, self.load = s.d_min_light, s.d_min_heavy, s.load
        self.dispersed_used = s.dispersed_used
        self.df = build_df(self, {
            'Diamètre (m)': s.D, 'Hauteur (m)': self.H, 'Longueur totale (m)': self.L_total,
            "Aire de l'interface (m2)": s.A_interface, 'Interface (m)': s.z_i, 'Déversoir léger (m)': self.z_light,
            'Déversoir lourd (m)': self.z_heavy, "Tubulure d'entrée (m)": self.D_inlet,
            'Phase dispersée': s.dispersed_used})


def references():
    from ThermodynamicCycles.References import cite
    return [cite('towler_sinnott_2022', section='16.4.1', page='605 à 608', note='Example 16.4'),
            cite('couper_2010', section='18.3', page='642 à 644', note='Example 18.1')]
