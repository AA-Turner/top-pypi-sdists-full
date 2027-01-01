# -*- coding: utf-8 -*-
"""Longue conduite de gaz, régime permanent isotherme (COMPORTEMENT : D, L donnés).

Débit volumique aux conditions de base (T_b, P_b), gaz idéal à la base :

    'weymouth', 'panhandle_a', 'panhandle_b'   ``fluids.compressible``, à l'efficacité E près
    'isotherme'     m² = A² (rho1/P1) (P1² - P2²) / (f L/D + 2 ln(P1/P2))   ``fluids.isothermal_gas``
                    f de Darcy : donné, ou Colebrook par ``fluids.friction_factor``

``calcul`` : 'P_sortie' (débit et P1 donnés), 'debit' (P1 et P2 donnés), 'P_entree' (débit et P2 donnés).
Z au choix : CoolProp à (P_moy, T_moy), corrélation CNGA du gaz naturel, ou valeur donnée ;
P_moy = 2/3 (P1 + P2 - P1 P2/(P1 + P2)).

À utiliser pour une conduite de transport ; pour une ligne d'usine avec gaz réel, pertes singulières ou parois non
isothermes, prendre ``StraightPipe`` ; pour un écoulement adiabatique rapide, ``FannoPipe``.

SOURCES (``references()``) : Menon 2004, ch. 7 ; Rennels 2022 ; Peters et Timmerhaus 1991.

VALIDATION (test/Reference/test_vb144_gas_lines.py), calculé / publié
    Menon, Example 7.18, p. 428 (Panhandle A, Z CNGA) : P2 980,3 / 980,3 psia.
    Menon, Example 7.19, p. 429 (Panhandle B, Z CNGA) : P2 981,3 / 981,3 psia.
    Menon, Example 7.20, p. 430 (Panhandle B, amont inconnu) : 552,8 / 552,80 psia.
    Menon, Example 7.21, p. 432 (Weymouth) : 170,83 / 170,84 MMSCFD.
    Rennels, p. 50 et 51 (100 mi, 1300 -> 300 psia, f 0,0127) : isotherme 66,29 / 66,25 lb/s ; Weymouth 105,2 /
        105,1 MMSCFD ; Panhandle A (E = 0,92) 128,3 / 128,2 MMSCFD. ERREUR DE LA SOURCE : elle convertit 66,25 lb/s en
        136,3 MMSCFD, mais 3600 x 66,25 x 0,8910 fait 212 500 ft3/h et non 267 700 : le débit est de 108,2 MMSCFD,
        en accord avec l'isotherme simplifiée de Crane qu'elle cite (107,8).
    Peters et Timmerhaus, Example 4, p. 490 (air, amont inconnu) : 46,7 / 47 psia (deux chiffres publiés).
    Recoupement avec ``StraightPipe`` ('isothermal', gaz réel par tronçons) : écart de perte de charge < 1 %.

LIMITES
    * Conduite horizontale, température constante, un seul diamètre, pas de perte singulière.
    * CNGA : gaz naturel seulement (Menon, ch. 7).
    * ``fluids.isothermal_gas`` nomme son argument ``rho`` « densité moyenne » : la formule (P1² - P2²)/P1 exige la
      densité d'ENTRÉE, donnée ici. Avec la densité moyenne, le cas de Rennels tombe à 52,0 lb/s.
"""
import math

import fluids
from fluids.compressible import P_isothermal_critical_flow, Panhandle_A, Panhandle_B, Weymouth, isothermal_gas
from scipy.optimize import brentq

from ThermodynamicCycles._interface_model import T0, InterfaceModel, prop, set_port
from ThermodynamicCycles.results_frame import vider_si_refus

R_GAS = 8.31446261815324
M_AIR = 28.9647e-3                      # kg/mol, CoolProp « Air »
PSI = 6894.757293168
EMPIRICAL = {'weymouth': Weymouth, 'panhandle_a': Panhandle_A, 'panhandle_b': Panhandle_B}


def average_pressure(P1, P2):
    return 2.0 / 3.0 * (P1 + P2 - P1 * P2 / (P1 + P2))


def z_cnga(P_avg, T_avg, gravity):
    """Facteur Z du gaz naturel (Menon 2004, ch. 7, Example 7.18 p. 428) ; P absolue (Pa), T (K)."""
    p_gauge = (P_avg - 14.7 * PSI) / PSI
    if p_gauge < 0:
        raise ValueError("Z CNGA : pression moyenne inférieure à l'atmosphère")
    return 1.0 / (1.0 + p_gauge * 344400.0 * 10 ** (1.785 * gravity) / (T_avg * 1.8) ** 3.825)


class GasLine:
    """Gaz et conduite réduits aux nombres dont les formules ont besoin (partagé avec ``GasPipelineDesign``)."""

    def __init__(self, model, fluid):
        self.m, self.fluid = model, fluid
        model._positive('L', 'efficiency', 'Pb')
        for n in ('gravity', 'Z', 'f_darcy', 'mu'):
            if getattr(model, n) is not None:
                model._positive(n)
        self.MW = model.gravity * M_AIR if model.gravity is not None else prop('M', 'P', 1e5, 'T', 300.0, fluid)
        self.G, self.T, self.Tb = self.MW / M_AIR, model.T_avg, model.Tb_degC + T0
        self.rho_b = model.Pb * self.MW / (R_GAS * self.Tb)

    def z(self, P1, P2):
        m, P = self.m, average_pressure(P1, P2)
        if m.Z is not None:
            return m.Z
        if m.z_model == 'cnga':
            return z_cnga(P, self.T, self.G)
        if m.z_model == 'impose':
            raise ValueError("Facteur Z : valeur à renseigner (choix « impose »)")
        return prop('Z', 'P', P, 'T', self.T, self.fluid)

    def friction(self, F, D):
        m = self.m
        if m.f_darcy is not None:
            return m.f_darcy
        mu = m.mu if m.mu is not None else prop('V', 'P', 1e5, 'T', self.T, self.fluid)
        return fluids.friction_factor(Re=4 * F / (math.pi * D * mu), eD=m.roughness / D)

    def critical_pressure(self, P1, f, D):
        """Pression de sortie du débit maximal (marge d'arrondi pour la garde de ``fluids``)."""
        return P_isothermal_critical_flow(P=P1, fd=f, D=D, L=self.m.L) * (1 + 1e-9)

    def flow(self, P1, P2, D):
        """Débit massique (kg/s)."""
        m, Z = self.m, self.z(P1, P2)
        if m.method in EMPIRICAL:
            return self.rho_b * EMPIRICAL[m.method](SG=self.G, Tavg=self.T, L=m.L, D=D, P1=P1, P2=P2, Ts=self.Tb,
                                                    Ps=m.Pb, Zavg=Z, E=m.efficiency)
        rho1 = P1 * self.MW / (Z * R_GAS * self.T)

        def at(f):
            return m.efficiency * isothermal_gas(rho1, f, P1=P1, P2=max(P2, self.critical_pressure(P1, f, D)),
                                                 L=m.L, D=D)
        f = m.f_darcy if m.f_darcy is not None else 0.01
        F = at(f)
        for _ in range(60):
            f_new = self.friction(F, D)
            F_new = at(f_new)
            if abs(F_new - F) <= 1e-10 * F:
                return F_new
            F = F_new
        return F


class Object(InterfaceModel):
    INTERFACE = {
        'titre': 'Conduite de gaz longue distance',
        'entrees': ['Inlet'], 'sorties': ['Outlet'],
        'parametres': [
            {'k': 'D', 'l': 'Diamètre intérieur', 'u': 'm', 'defaut': None},
            {'k': 'L', 'l': 'Longueur', 'u': 'm', 'defaut': None},
            {'k': 'P_out', 'l': 'Pression de sortie imposée (debit, P_entree)', 'u': 'Pa', 'defaut': None},
            {'k': 'efficiency', 'l': 'Efficacité de la conduite E', 'u': '', 'defaut': 1.0},
            {'k': 'gravity', 'l': "Densité par rapport à l'air (vide : fluide de l'entrée)", 'u': '', 'defaut': None},
            {'k': 'T_avg_degC', 'l': "Température moyenne (vide : celle de l'entrée)", 'u': '°C', 'defaut': None},
            {'k': 'Z', 'l': 'Facteur Z donné', 'u': '', 'defaut': None},
            {'k': 'Tb_degC', 'l': 'Température de base', 'u': '°C', 'defaut': 15.0},
            {'k': 'Pb', 'l': 'Pression de base', 'u': 'Pa', 'defaut': 101325.0},
            {'k': 'roughness', 'l': 'Rugosité (isotherme)', 'u': 'm', 'defaut': 0.046e-3},
            {'k': 'f_darcy', 'l': 'Coefficient de frottement de Darcy donné (isotherme)', 'u': '', 'defaut': None},
            {'k': 'mu', 'l': 'Viscosité donnée (isotherme)', 'u': 'Pa.s', 'defaut': None},
        ],
        'choix': [
            {'k': 'method', 'l': 'Équation', 'options': ['isotherme', 'weymouth', 'panhandle_a', 'panhandle_b'],
             'defaut': 'isotherme'},
            {'k': 'calcul', 'l': 'Grandeur calculée', 'options': ['P_sortie', 'debit', 'P_entree'],
             'defaut': 'P_sortie'},
            {'k': 'z_model', 'l': 'Facteur Z', 'options': ['coolprop', 'cnga', 'impose'], 'defaut': 'coolprop'},
        ],
        'resultats': [
            {'k': 'P1', 'l': "Pression d'entrée", 'u': 'Pa'},
            {'k': 'P2', 'l': 'Pression de sortie', 'u': 'Pa'},
            {'k': 'F_kg_s', 'l': 'Débit massique', 'u': 'kg/s'},
            {'k': 'Q_base', 'l': 'Débit volumique aux conditions de base', 'u': 'm3/s'},
            {'k': 'P_avg', 'l': 'Pression moyenne', 'u': 'Pa'},
            {'k': 'Z_avg', 'l': 'Facteur Z moyen', 'u': ''},
            {'k': 'f_used', 'l': 'Coefficient de frottement de Darcy (isotherme)', 'u': ''},
            {'k': 'v_out', 'l': 'Vitesse à la sortie', 'u': 'm/s'},
        ],
        'exemple_entrees': [{'fluide': 'Methane', 'debit_kg_s': 20.0, 't_c': 15.0, 'p_bar': 60.0}],
    }

    @property
    def T_avg(self):
        if self.T_avg_degC is not None:
            return self.T_avg_degC + T0
        return prop('T', 'P', self.Inlet.P, 'H', self.Inlet.h, self.Inlet.fluid)

    @vider_si_refus
    def calculate(self):
        self._start()
        self._positive('D')
        a = self.Inlet
        line = GasLine(self, a.fluid)
        F, P1, P2, D = a.F, a.P, self.P_out, self.D
        if self.calcul != 'P_sortie':
            self._positive('P_out')
        if self.calcul != 'debit' and not (F and F > 0):
            raise ValueError("débit d'entrée strictement positif attendu")
        if self.calcul == 'debit':
            if P2 >= P1:
                raise ValueError("pression de sortie imposée supérieure ou égale à celle de l'entrée")
            F = line.flow(P1, P2, D)
            if self.method == 'isotherme':        # sous la pression critique, la sortie reste à celle-ci
                P2 = max(P2, line.critical_pressure(P1, line.friction(F / self.efficiency, D), D))
        elif self.calcul == 'P_sortie':
            low = P1 * 1e-3
            if self.method == 'isotherme':
                low = line.critical_pressure(P1, line.friction(F / self.efficiency, D), D)
            F_max = line.flow(P1, low, D)
            if F > F_max:
                raise ValueError("débit %.4g kg/s impossible sous %.4g Pa : maximum %.4g kg/s dans cette conduite"
                                 % (F, P1, F_max))
            P2 = brentq(lambda p: line.flow(P1, p, D) - F, low, P1 * (1 - 1e-12), xtol=1e-6, rtol=1e-13)
        else:
            high = P2 * 1.1
            while line.flow(high, P2, D) < F:
                high *= 1.5
                if high > 1e9:
                    raise ValueError("pression d'entrée supérieure à 1e9 Pa : diamètre trop petit pour ce débit")
            P1 = brentq(lambda p: line.flow(p, P2, D) - F, P2 * (1 + 1e-9), high, xtol=1e-6, rtol=1e-13)
        self.P1, self.P2, self.F_kg_s, self.Q_base = P1, P2, F, F / line.rho_b
        self.P_avg, self.Z_avg = average_pressure(P1, P2), line.z(P1, P2)
        if self.method == 'isotherme':
            self.f_used = line.friction(F / self.efficiency, D)
        rho2 = P2 * line.MW / (self.Z_avg * R_GAS * line.T)
        self.v_out = F / rho2 / (math.pi * D ** 2 / 4)
        set_port(self.Outlet, a.fluid, F, P2, prop('H', 'P', P2, 'T', line.T, a.fluid))
        self._publish()


def references():
    from ThermodynamicCycles.References import cite
    return [cite('menon_2004', chapter='7', page='423 à 433', note='éq. 7.72a à 7.74a, Examples 7.18 à 7.22'),
            cite('rennels_2022', page='50 et 51', note='isotherme, Weymouth, Panhandle A'),
            cite('peters_timmerhaus_1991', chapter='14', page='490 à 492', note='Example 4')]
