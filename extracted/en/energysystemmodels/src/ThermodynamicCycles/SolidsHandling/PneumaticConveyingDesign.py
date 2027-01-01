# -*- coding: utf-8 -*-
"""Choix du diamètre d'une ligne pneumatique : le plus petit diamètre admissible (DESIGN).

Chaque diamètre proposé est calculé par ``PneumaticConveying`` à la même vitesse d'air ; est
retenu le plus petit dont la perte de charge tient dans la surpression disponible et dans
``dP_max``, donc le moins gourmand en air. ``table`` garde le motif de chaque refus.

SOURCE : celle de ``PneumaticConveying``.

VALIDATION (test/Reference/test_vb113_solids.py)
    Couper 2010, Example 5.2, p. 69 : les quatre diamètres du livre donnent les mêmes dP et
    puissances. Le CHOIX, lui, n'est pas validé : le livre retient 4 in par rapprochement avec sa
    table 5.1, sans critère calculé. Ici 3 in suffit pour 12,3 psi disponibles (mais sort en phase
    dense) ; 4 in sort si la perte admise est de 8 psi.
"""
import warnings

from ThermodynamicCycles.SolidsHandling import PneumaticConveying
from ThermodynamicCycles.SolidsHandling._units import SolidsHandlingError, clear_results, positive
from ThermodynamicCycles.results_frame import build_df, vider_si_refus

references = PneumaticConveying.references


class Object(PneumaticConveying.Object):
    INTERFACE = {
        'titre': "Dimensionnement d'une ligne pneumatique", 'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'm_solid', 'l': 'Débit de solide', 'u': 'kg/s', 'defaut': None},
            {'k': 'diameters', 'l': 'Diamètres intérieurs proposés', 'u': 'm', 'defaut': None},
            {'k': 'dP_max', 'l': 'Perte de charge admise (vide = surpression disponible)', 'u': 'Pa', 'defaut': None},
            {'k': 'L', 'l': 'Longueur de ligne', 'u': 'm', 'defaut': None},
            {'k': 'dz', 'l': 'Hauteur de levée', 'u': 'm', 'defaut': 0.0},
            {'k': 'n_elbows', 'l': 'Nombre de coudes longs à 90°', 'u': '', 'defaut': 0},
            {'k': 'n_cyclones', 'l': "Nombre d'étages de cyclone", 'u': '', 'defaut': 1},
            {'k': 'n_filters', 'l': 'Nombre de filtres', 'u': '', 'defaut': 0},
            {'k': 'V_free', 'l': "Vitesse de l'air ramené à la pression d'aspiration", 'u': 'm/s', 'defaut': None},
            {'k': 'P1', 'l': "Pression d'aspiration", 'u': 'Pa', 'defaut': 101325.0},
            {'k': 'P2', 'l': "Pression à l'entrée de la ligne", 'u': 'Pa', 'defaut': None},
            {'k': 'T1', 'l': "Température d'aspiration", 'u': '°C', 'defaut': 20.0},
            {'k': 'rho_free', 'l': "Masse volumique de l'air aspiré", 'u': 'kg/m3', 'defaut': 1.2014},
            {'k': 'rho_solid', 'l': 'Masse volumique du grain', 'u': 'kg/m3', 'defaut': None},
            {'k': 'f_solid', 'l': 'Coefficient de frottement du solide (tangente du talus)', 'u': '', 'defaut': 1.0},
            {'k': 'efficiency', 'l': 'Rendement du surpresseur', 'u': '', 'defaut': None},
            {'k': 'd_particle', 'l': 'Diamètre des grains (contrôle de saltation)', 'u': 'm', 'defaut': None}],
        'choix': [],
        'resultats': [
            {'k': 'D', 'l': 'Diamètre retenu', 'u': 'm'},
            {'k': 'dP', 'l': 'Perte de charge', 'u': 'Pa'},
            {'k': 'W_dot', 'l': 'Puissance du surpresseur', 'u': 'W'},
            {'k': 'phase', 'l': 'Régime (dense : hors du domaine de la méthode)', 'u': ''}]}

    def __init__(self):
        super().__init__()
        self.diameters = self.dP_max = None
        self.table = []

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        if not self.diameters:
            raise SolidsHandlingError('aucun diamètre proposé')
        if self.dP_max is not None:
            positive(dP_max=self.dP_max)
        chosen, self.table = None, []
        for D in sorted(self.diameters):
            self.D = D
            try:
                super().calculate()
            except (PneumaticConveying.SaltationError, PneumaticConveying.PressureShortageError) as e:
                self.table.append((D, None, None, str(e)))
                continue
            ok = self.dP_max is None or self.dP <= self.dP_max
            self.table.append((D, self.dP, self.W_dot, 'admis' if ok else 'perte de charge au-delà de dP_max'))
            if ok and chosen is None:
                chosen = D
        if chosen is None:
            self.D = None
            raise SolidsHandlingError('aucun diamètre admissible : '
                                      + ' ; '.join('%g m, %s' % (t[0], t[3]) for t in self.table))
        self.D = chosen
        super().calculate()
        if self.phase == 'dense':
            warnings.warn('Transport pneumatique : %.1f kg de solide par kg d\'air au diamètre retenu (%.0f mm), '
                          'phase dense, hors du domaine de la méthode' % (self.loading, 1000 * self.D))
        self.df = build_df(self, {'Diamètre (m)': self.D, 'Perte de charge (Pa)': self.dP,
                                  'Puissance (kW)': self.W_dot / 1000, 'Régime': self.phase})
