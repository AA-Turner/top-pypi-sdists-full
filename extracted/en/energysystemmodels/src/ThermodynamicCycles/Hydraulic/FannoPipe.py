# -*- coding: utf-8 -*-
"""Conduite adiabatique avec frottement alimentée par un réservoir : écoulement de Fanno (COMPORTEMENT).

Gaz parfait à gamma constant. Tuyère d'entrée isentropique depuis l'état d'arrêt (P0, T0) du port ``Inlet``, puis :

    f L*/D = (1 - M²)/(gamma M²) + (gamma + 1)/(2 gamma) ln[(gamma + 1) M²/(2 + (gamma - 1) M²)]
    f L/D  = f L*/D (M1) - f L*/D (M2)                 T0 constante

``calcul`` : 'P_sortie' (débit donné) ou 'debit' (contre-pression ``P_back`` donnée ; vide ou assez basse :
écoulement bloqué, M2 = 1, débit maximal).

SOURCE (``references()``) : Babu 2015, ch. 5.

VALIDATION (test/Reference/test_vb144_gas_lines.py), calculé / publié
    Babu, Example 5.1, p. 77 et 78 (air, D 3 cm, réservoir 100 kPa et 300 K, entrée à 100 m/s, f 0,02) :
        M1 0,290 / 0,29 ; T1 295 / 295 K ; P1 94,3 / 94 kPa ; débit 0,0783 / 0,078 kg/s ; L* 8,73 / 8,698 m.
        Conduite de 14,5 m, bloquée : M1 0,237 / 0,24 ; débit 0,0652 / 0,066 kg/s (tables à deux décimales).
    Recoupement avec ``StraightPipe`` ('adiabatic', gaz réel) : écart de perte de charge < 5 %.

LIMITES
    * Gaz parfait, section constante, écoulement subsonique à l'entrée ; pas de perte singulière d'entrée.
    * Le port ``Outlet`` porte la pression statique et l'enthalpie d'ARRÊT (la librairie transporte h sans énergie
      cinétique) ; la température statique est le résultat ``T2``.
"""
import math

import fluids
from scipy.optimize import brentq

from ThermodynamicCycles._interface_model import InterfaceModel, prop, set_port
from ThermodynamicCycles.results_frame import vider_si_refus

R_GAS = 8.31446261815324
M_MIN = 1e-5


def fanno_length(M, g):
    """f L*/D."""
    return (1 - M * M) / (g * M * M) + (g + 1) / (2 * g) * math.log((g + 1) * M * M / (2 + (g - 1) * M * M))


def fanno_mach(fLD, g):
    """Mach subsonique dont f L*/D vaut ``fLD``."""
    if fLD <= 0:
        return 1.0
    return brentq(lambda M: fanno_length(M, g) - fLD, M_MIN, 1.0, xtol=1e-14)


def pressure_ratio(M, g):
    """P/P* de Fanno."""
    return math.sqrt((g + 1) / (2 + (g - 1) * M * M)) / M


class Object(InterfaceModel):
    INTERFACE = {
        'titre': 'Conduite adiabatique avec frottement (Fanno)',
        'entrees': ['Inlet'], 'sorties': ['Outlet'],
        'parametres': [
            {'k': 'D', 'l': 'Diamètre intérieur', 'u': 'm', 'defaut': None},
            {'k': 'L', 'l': 'Longueur', 'u': 'm', 'defaut': None},
            {'k': 'P_back', 'l': 'Contre-pression (debit ; vide : écoulement bloqué)', 'u': 'Pa', 'defaut': None},
            {'k': 'f_darcy', 'l': 'Coefficient de frottement de Darcy donné', 'u': '', 'defaut': None},
            {'k': 'roughness', 'l': 'Rugosité', 'u': 'm', 'defaut': 0.046e-3},
            {'k': 'gamma', 'l': 'Rapport des chaleurs massiques donné', 'u': '', 'defaut': None},
            {'k': 'molar_mass', 'l': 'Masse molaire donnée', 'u': 'kg/mol', 'defaut': None},
        ],
        'choix': [{'k': 'calcul', 'l': 'Grandeur calculée', 'options': ['P_sortie', 'debit'], 'defaut': 'P_sortie'}],
        'resultats': [
            {'k': 'F_kg_s', 'l': 'Débit massique', 'u': 'kg/s'},
            {'k': 'F_max', 'l': 'Débit maximal (sortie sonique)', 'u': 'kg/s'},
            {'k': 'choked', 'l': 'Écoulement bloqué', 'u': ''},
            {'k': 'M1', 'l': "Mach à l'entrée", 'u': ''},
            {'k': 'P1', 'l': "Pression statique à l'entrée", 'u': 'Pa'},
            {'k': 'T1', 'l': "Température statique à l'entrée", 'u': 'K'},
            {'k': 'M2', 'l': 'Mach à la sortie', 'u': ''},
            {'k': 'P2', 'l': 'Pression statique à la sortie', 'u': 'Pa'},
            {'k': 'T2', 'l': 'Température statique à la sortie', 'u': 'K'},
            {'k': 'P02', 'l': "Pression d'arrêt à la sortie", 'u': 'Pa'},
            {'k': 'L_star', 'l': 'Longueur de blocage depuis cette entrée', 'u': 'm'},
            {'k': 'f_used', 'l': 'Coefficient de frottement de Darcy', 'u': ''},
        ],
        'exemple_entrees': [{'fluide': 'Air', 'debit_kg_s': 0.05, 't_c': 26.85, 'p_bar': 1.0}],
    }

    @vider_si_refus
    def calculate(self):
        self._start()
        self._positive('D', 'L')
        a = self.Inlet
        P0, D = a.P, self.D
        T0_ = prop('T', 'P', P0, 'H', a.h, a.fluid)
        g = self.gamma
        if g is None:
            g = prop('C', 'P', P0, 'T', T0_, a.fluid) / prop('O', 'P', P0, 'T', T0_, a.fluid)
        if not g > 1:
            raise ValueError("rapport des chaleurs massiques supérieur à 1 attendu")
        MW = self.molar_mass if self.molar_mass is not None else prop('M', 'P', P0, 'T', T0_, a.fluid)
        r = R_GAS / MW
        area = math.pi * D * D / 4

        def flow(M):
            return area * P0 * math.sqrt(g / (r * T0_)) * M * (1 + (g - 1) / 2 * M * M) ** (-(g + 1) / (2 * (g - 1)))

        def friction(F):
            if self.f_darcy is not None:
                return self.f_darcy
            mu = prop('V', 'P', P0, 'T', T0_, a.fluid)
            return fluids.friction_factor(Re=4 * F / (math.pi * D * mu), eD=self.roughness / D)

        def choked_mach():
            M = 0.3
            for _ in range(100):
                new = fanno_mach(friction(flow(M)) * self.L / D, g)
                if abs(new - M) < 1e-13:
                    break
                M = new
            return new

        def outlet(M1):
            """(M2, P2) pour ce Mach d'entrée."""
            M2 = fanno_mach(fanno_length(M1, g) - friction(flow(M1)) * self.L / D, g)
            P1 = P0 * (1 + (g - 1) / 2 * M1 * M1) ** (-g / (g - 1))
            return M2, P1 * pressure_ratio(M2, g) / pressure_ratio(M1, g)

        M_max = choked_mach()
        F_max = flow(M_max)
        M1, choked = M_max, True
        if self.calcul == 'P_sortie':
            if not (a.F and a.F > 0):
                raise ValueError("débit d'entrée strictement positif attendu")
            if a.F > F_max * (1 + 1e-9):
                raise ValueError("débit %.4g kg/s impossible : la conduite se bloque à %.4g kg/s" % (a.F, F_max))
            if a.F < F_max * (1 - 1e-9):
                M1, choked = brentq(lambda M: flow(M) - a.F, 0.0, M_max, xtol=1e-15), False
        elif self.P_back is not None:
            self._positive('P_back')
            if self.P_back >= P0:
                raise ValueError("contre-pression supérieure ou égale à la pression du réservoir")
            if self.P_back > outlet(M_max)[1]:
                M1 = brentq(lambda M: outlet(M)[1] - self.P_back, 1e-4, M_max, xtol=1e-14)
                choked = False
        self.M1, self.F_kg_s, self.F_max = M1, flow(M1), F_max
        self.M2, self.P2 = outlet(M1)
        self.choked = 'oui' if choked else 'non'
        self.T1, self.T2 = (T0_ / (1 + (g - 1) / 2 * M * M) for M in (self.M1, self.M2))
        self.P1 = P0 * (self.T1 / T0_) ** (g / (g - 1))
        self.P02 = self.P2 * (T0_ / self.T2) ** (g / (g - 1))
        self.f_used = friction(self.F_kg_s)
        self.L_star = fanno_length(M1, g) * D / self.f_used
        set_port(self.Outlet, a.fluid, self.F_kg_s, self.P2, a.h)
        self._publish()


def references():
    from ThermodynamicCycles.References import cite
    return [cite('babu_2015', chapter='5', page='77 et 78', note='Example 5.1')]
