# -*- coding: utf-8 -*-
"""Dimensionnement d'un organe déprimogène : débit maximal et DP pleine échelle -> diamètre d.

Classe de DESIGN ; le comportement de l'organe choisi se calcule ensuite avec
``DifferentialPressureMeter`` (même équation, même appel à ``fluids``).

SOURCES : celles de ``DifferentialPressureMeter`` (``references()``).

VALIDATION (test/Reference/test_vb104_metering.py)
    Corrigé Çengel et Cimbala 2013, 8-113, p. 8-86, lu à l'envers (0,4 m3/s, 40 250 Pa,
    C = 0,61) : d 29,999 / 30 cm. Chaque résultat est relu par le calcul direct (écart < 1e-6).

LIMITES : celles de ``DifferentialPressureMeter`` ; d est le diamètre calculé, sans arrondi
à un perçage normalisé.
"""
from ThermodynamicCycles.FluidPort.FluidPort import FluidPort
from ThermodynamicCycles.Metering.DifferentialPressureMeter import (
    TYPES, DifferentialPressureMeterError, fluid_state, references, solve)
from ThermodynamicCycles.results_frame import build_df, vider_si_refus

__all__ = ['Object', 'references']


class Object:
    INTERFACE = {'titre': 'Dimensionnement d\'un organe déprimogène', 'entrees': ['Inlet'], 'sorties': [], 'parametres': [{'k': 'D', 'l': 'Diamètre intérieur de conduite', 'u': 'm', 'defaut': None}, {'k': 'dP_max', 'l': 'DP au débit maximal', 'u': 'Pa', 'defaut': None}, {'k': 'C_impose', 'l': 'Coefficient de décharge étalonné', 'u': '', 'defaut': None}], 'choix': [{'k': 'meter', 'l': 'Organe', 'options': ['diaphragme', 'tuyere_long_rayon', 'tuyere_isa_1932', 'venturi_usine', 'venturi_brut'], 'defaut': 'diaphragme'}], 'resultats': [{'k': 'd', 'l': 'Diamètre du col ou de l\'orifice', 'u': 'm'}, {'k': 'beta', 'l': 'Rapport des diamètres', 'u': ''}]}

    def __init__(self):
        self.Timestamp = None
        self.Inlet = FluidPort()        # état amont et débit MAXIMAL
        self.D = self.dP_max = self.C_impose = None
        self.meter = 'diaphragme'
        self.df = []

    @vider_si_refus
    def calculate(self):
        P1, m = self.Inlet.P, self.Inlet.F
        if self.meter not in TYPES:
            raise DifferentialPressureMeterError('organe %r inconnu : %s' % (self.meter, ', '.join(TYPES)))
        if self.D is None or not self.D > 0 or m is None or not m > 0:
            raise DifferentialPressureMeterError('D > 0 et débit > 0 exigés')
        rho, mu, k, liquid = fluid_state(self.Inlet)
        if self.dP_max is None or not 0 < self.dP_max < P1:
            raise DifferentialPressureMeterError('0 < dP_max < P amont exigé')
        self.d = solve(self.meter, rho, mu, k, self.D, P1, liquid, self.C_impose, m=m, P2=P1 - self.dP_max)
        if not 0 < self.d < self.D:
            raise DifferentialPressureMeterError('aucun d < D ne donne cette DP : conduite trop petite')
        # Contrôle par le calcul direct : une racine non convergée ne passe pas
        back = solve(self.meter, rho, mu, k, self.D, P1, liquid, self.C_impose, D2=self.d, P2=P1 - self.dP_max)
        if abs(back / m - 1) > 1e-6:
            raise DifferentialPressureMeterError('dimensionnement non convergé (débit relu %.6g)' % back)
        self.beta = self.d / self.D
        self.df = build_df(self, {'Organe': self.meter, 'd (m)': self.d, 'beta (-)': self.beta,
                                  'Débit maximal (kg/s)': m, 'DP au débit maximal (Pa)': self.dP_max})
