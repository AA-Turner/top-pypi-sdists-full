# -*- coding: utf-8 -*-
"""Vannes et brides nues : chaleur économisée par une housse isolante (BILAN).

    'table'                 économie (W) par vanne à brides, housse de 25 mm, ambiance à 20 °C : BREF, Table 3.11,
                            interpolée en température et en diamètre
    'longueur_equivalente'  n L_eq [q(tube nu) - q(tube calorifugé)] ; q en W/m par ``PipeInsulationAnalysis``

SOURCES (``references()``) : BREF ENE 2009, § 3.2.11, Table 3.11, p. 154 et annexe 7.10.2, p. 372 ; BEE 2016, ch. 3.

VALIDATION (test/Reference/test_vb154_steam_savings.py), calculé / publié
    BREF, p. 372 (vanne de 150 mm à 208 °C, 8760 h, 80 %) : 1751 / 1751 W ; 69,02 / 69,024 GJ/an de combustible.
    'longueur_equivalente' : aucun exemple publié exploitable. L'équivalence est une DONNÉE, sans défaut ; BEE 2016,
    p. 83, compte 0,6 m de tube nu par bride. Le calcul du tube est validé dans ``PipeInsulationAnalysis``.

LIMITES
    * Table : 95 à 315 °C et DN 75 à 305 ; refus au-delà, pas d'extrapolation.
    * Table établie à 20 °C d'ambiance, sans correction ici : prendre l'autre méthode pour l'extérieur.
"""
import numpy as np

from HeatTransfer import PipeInsulationAnalysis
from ThermodynamicCycles._interface_model import SECONDS_PER_HOUR, T0, InterfaceModel, prop
from ThermodynamicCycles.results_frame import vider_si_refus

#: BREF ENE 2009, Table 3.11, p. 154 : économie (W) par température (°C) et diamètre nominal (mm)
TABLE_DN = (75, 100, 150, 200, 255, 305)
TABLE_T = (95, 150, 205, 260, 315)
TABLE_W = ((230, 315, 450, 640, 840, 955), (495, 670, 970, 1405, 1815, 2110), (840, 985, 1700, 2430, 3165, 3660),
           (1305, 1800, 2635, 3805, 4950, 5770), (1945, 2640, 3895, 5625, 7380, 8580))


def cover_savings(T_degC, DN):
    """Économie (W) d'une housse sur une vanne, interpolation bilinéaire de la Table 3.11."""
    if not (TABLE_T[0] <= T_degC <= TABLE_T[-1] and TABLE_DN[0] <= DN <= TABLE_DN[-1]):
        raise ValueError("hors de la Table 3.11 (95 à 315 °C, DN 75 à 305) : %g °C, DN %g" % (T_degC, DN))
    return float(np.interp(T_degC, TABLE_T, [np.interp(DN, TABLE_DN, row) for row in TABLE_W]))


class Object(InterfaceModel):
    INTERFACE = {
        'titre': 'Vannes et brides nues',
        'entrees': ['Inlet'], 'sorties': [],
        'parametres': [
            {'k': 'T_fluid_degC', 'l': 'Température du fluide (sans raccord)', 'u': '°C', 'defaut': None},
            {'k': 'DN', 'l': 'Diamètre nominal', 'u': 'mm', 'defaut': 150},
            {'k': 'n_fittings', 'l': 'Nombre de vannes ou de brides', 'u': '', 'defaut': 1},
            {'k': 'L_equivalent', 'l': 'Longueur de tube nu équivalente à une pièce', 'u': 'm', 'defaut': None},
            {'k': 'insulation_thickness', 'l': "Épaisseur d'isolant (longueur_equivalente)", 'u': 'm', 'defaut': 0.025},
            {'k': 'emissivity', 'l': 'Émissivité de la surface nue (longueur_equivalente)', 'u': '', 'defaut': 0.9},
            {'k': 'T_amb_degC', 'l': 'Température ambiante (longueur_equivalente)', 'u': '°C', 'defaut': 20.0},
            {'k': 'eta_boiler', 'l': 'Rendement de la chaudière', 'u': '', 'defaut': None},
            {'k': 'hours', 'l': 'Durée annuelle', 'u': 'h', 'defaut': 8760.0},
        ],
        'choix': [{'k': 'method', 'l': 'Méthode', 'options': ['table', 'longueur_equivalente'], 'defaut': 'table'}],
        'resultats': [
            {'k': 'saved_each', 'l': 'Puissance économisée par pièce', 'u': 'W'},
            {'k': 'power_saved', 'l': 'Puissance économisée', 'u': 'W'},
            {'k': 'loss_bare', 'l': 'Perte par pièce nue (longueur_equivalente)', 'u': 'W'},
            {'k': 'loss_insulated', 'l': 'Perte par pièce isolée (longueur_equivalente)', 'u': 'W'},
            {'k': 'heat_saved', 'l': 'Chaleur économisée par an', 'u': 'GJ'},
            {'k': 'fuel_saved', 'l': 'Combustible économisé par an', 'u': 'GJ'},
        ],
        'exemple_entrees': [{'fluide': 'Water', 'debit_kg_s': 1.0, 't_c': 208.0, 'p_bar': 12.0}],
    }

    def _pipe_loss(self, T, fluid, P, F, insulation, thickness, emissivity):
        """Perte (W) de ``L_equivalent`` mètres de tube."""
        rho = prop('D', 'P', P, 'T', T + T0, fluid)
        m = PipeInsulationAnalysis.Object(fluid, T, F / rho * SECONDS_PER_HOUR, self.DN, insulation=insulation,
                                          insulation_thickness=thickness, emissivity=emissivity,
                                          Tamb=self.T_amb_degC, L_tube=self.L_equivalent, P_fluid=P)
        m.calculate()
        return float(m.q_total)

    @vider_si_refus
    def calculate(self):
        self._start()
        self._fraction('eta_boiler', zero=False)
        self._positive('DN', 'n_fittings')
        self._not_negative('hours')
        a = self.Inlet
        if a.F is None:
            self._positive('T_fluid_degC')
            T = self.T_fluid_degC
        else:
            T = prop('T', 'P', a.P, 'H', a.h, a.fluid) - T0
        if self.method == 'table':
            self.saved_each = cover_savings(T, self.DN)
        else:
            self._positive('L_equivalent', 'insulation_thickness')
            self._fraction('emissivity', zero=False)
            if a.F is None:
                raise ValueError("longueur_equivalente : relier le fluide (débit, pression, température)")
            self.loss_bare = self._pipe_loss(T, a.fluid, a.P, a.F, 'aucun isolant', 0.0, self.emissivity)
            self.loss_insulated = self._pipe_loss(T, a.fluid, a.P, a.F, 'laine minérale', self.insulation_thickness,
                                                  self.emissivity)
            self.saved_each = self.loss_bare - self.loss_insulated
        self.power_saved = self.n_fittings * self.saved_each
        self.heat_saved = self.power_saved * self.hours * SECONDS_PER_HOUR / 1e9
        self.fuel_saved = self.heat_saved / self.eta_boiler
        self._publish()


def references():
    from ThermodynamicCycles.References import cite
    return [cite('ec_bref_ene_2009', section='3.2.11 et 7.10.2', page='154 et 372', note='Table 3.11'),
            cite('bee_thermal_utilities_2016', chapter='3', page='83', note='bride nue : 0,6 m de tube nu')]
