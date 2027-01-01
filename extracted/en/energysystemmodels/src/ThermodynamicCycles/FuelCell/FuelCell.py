"""FuelCell -- pile a combustible H2/O2 (hydrogen-to-power), bilan energie + masse.

Reaction inverse de l'electrolyse :
    H2(g) + 1/2 O2(g) -> H2O + electricite + chaleur

Modele de type BILAN (pendant de Electrolyzer / Combustion d'ESM) : on relie le
debit d'hydrogene a la puissance electrique par un rendement (ou une tension de
cellule), la chaleur fatale se deduisant par bilan d'energie. Convient au niveau
"systeme energetique" (cogeneration H2, stockage power-to-power).

Grandeurs de reference (standard) :
    HHV(H2)   = 141.80 MJ/kg ; LHV(H2) = 119.96 MJ/kg
    V_tn(HHV) = 1.481 V (tension thermoneutre HHV) ; V_rev ~ 1.229 V (25 C)
    rendement HHV = V_cell / V_tn(HHV) ; une pile PEM ~0.6-0.7 V/cellule
    stoech. : 1 kg H2 consomme 7.94 kg O2 -> 8.94 kg H2O (conservation de la masse)

Point de fonctionnement : eta_HHV impose, OU V_cell (rendement = V_cell/V_tn).
Entree : debit d'hydrogene H2_Inlet.F (kg/s), ou puissance electrique cible P_el_W.

Convention Python (patron ThermodynamicCycles) :
    H2_Inlet   = hydrogene (port, fluid='hydrogen')
    O2_Inlet   = oxygene / air (port, fluid='oxygen')
    H2O_Outlet = eau produite (port, fluid='water')
    P_el_W     = puissance electrique produite (scalaire, W) -- sortie

VALIDATION -- COHERENCE SEULEMENT (test/Reference/test_vb132_fuel_cell.py, 23/12/2026)
------------------------------------------------------------------------------------
Amphlett et al., J. Electrochem. Soc. 142 (1995) 9-15, Table II p. 11 (page 3 du
PDF) : 28 essais mesures d'une cellule Ballard Mark IV (328 a 358 K, 2,72 a
16,33 A, 0,662 a 0,910 V). Avec l'hydrogene de Faraday i M/(2F) et la tension
mesuree, la classe rend la puissance V i, a l'arrondi du calcul pres. C'est une identite :
elle verifie la chaine Faraday / PCS / tension thermoneutre, rien de plus.
NON VALIDE : la tension de cellule est une DONNEE. Les surtensions, objet de
l'article, sont hors du domaine de ce modele de bilan ; l'hydrogene non consomme
(l'article alimente a 1,73 fois le besoin) n'est pas represente non plus.
"""

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort
from CoolProp.CoolProp import PropsSI
import pandas as pd

_F = 96485.332
_M_H2 = 2.01588e-3
_M_O2 = 31.998e-3
_HHV_H2 = 141.80e6      # J/kg
_LHV_H2 = 119.96e6
_V_TN_HHV = _HHV_H2 * _M_H2 / (2.0 * _F)   # ~ 1.481 V

_KG_O2_PAR_KG_H2 = (0.5 * _M_O2) / _M_H2   # ~ 7.94


class Object:
    INTERFACE = {'titre': 'Pile à combustible (H2)', 'entrees': ['H2_Inlet', 'O2_Inlet'], 'sorties': ['H2O_Outlet'], 'parametres': [{'k': 'mdot_H2_in', 'l': "Débit d'hydrogène", 'u': 'kg/s', 'defaut': None}, {'k': 'P_el_target_W', 'l': 'Puissance électrique visée', 'u': 'W', 'defaut': 10000.0}, {'k': 'eta_HHV', 'l': 'Rendement sur PCS', 'u': '-', 'defaut': 0.5}, {'k': 'V_cell', 'l': 'Tension de cellule', 'u': 'V', 'defaut': None}, {'k': 'T_out_degC', 'l': 'Température de sortie', 'u': '°C', 'defaut': 60.0}, {'k': 'P_out_bar', 'l': 'Pression de sortie', 'u': 'bar', 'defaut': 1.5}], 'choix': [], 'resultats': [{'k': 'P_el_W', 'l': 'Puissance électrique produite', 'u': 'W'}, {'k': 'Q_waste', 'l': 'Chaleur fatale', 'u': 'W'}, {'k': 'mdot_H2', 'l': "Débit d'hydrogène consommé", 'u': 'kg/s'}, {'k': 'mdot_H2O', 'l': "Débit d'eau produite", 'u': 'kg/s'}, {'k': 'eta_HHV_out', 'l': 'Rendement PCS effectif', 'u': '-'}, {'k': 'eta_LHV_out', 'l': 'Rendement PCI effectif', 'u': '-'}]}

    def __init__(self):
        self.Timestamp = None

        self.H2_Inlet = FluidPort(fluid='hydrogen')
        self.O2_Inlet = FluidPort(fluid='oxygen')
        self.H2O_Outlet = FluidPort(fluid='water')

        # --- Entree : debit H2 (kg/s) OU puissance electrique cible (W) ---
        self.mdot_H2_in = None      # kg/s ; si None, deduit de P_el_target_W
        self.P_el_target_W = None

        # --- Point de fonctionnement : eta_HHV OU V_cell ---
        self.eta_HHV = 0.50         # rendement PCS (defaut PEM ~0.5)
        self.V_cell = None          # tension de cellule (V) ; si defini, prioritaire

        # --- Conditions du flux d'eau produite ---
        self.T_out_degC = 60.0
        self.P_out_bar = 1.5

        # --- Sorties ---
        self.eta_HHV_out = None
        self.eta_LHV_out = None
        self.P_el_W = None          # puissance electrique produite (W)
        self.mdot_H2 = None
        self.mdot_O2 = None
        self.mdot_H2O = None
        self.Q_waste = None         # W chaleur fatale (cogeneration)
        self.df = []

    def calculate(self):
        # rendement HHV effectif
        if self.V_cell is not None:
            if self.V_cell <= 0:
                raise ValueError("FuelCell: V_cell doit etre > 0")
            eta = self.V_cell / _V_TN_HHV
        else:
            eta = self.eta_HHV
        self.eta_HHV_out = eta
        self.eta_LHV_out = eta * (_HHV_H2 / _LHV_H2)   # meme energie elec, rapportee au PCI

        # debit d'hydrogene : donne, ou deduit de la puissance cible
        if self.mdot_H2_in is not None:
            self.mdot_H2 = self.mdot_H2_in
            self.P_el_W = eta * self.mdot_H2 * _HHV_H2
        elif self.P_el_target_W is not None:
            self.P_el_W = self.P_el_target_W
            self.mdot_H2 = self.P_el_W / (eta * _HHV_H2)
        else:
            raise ValueError("FuelCell: definir mdot_H2_in (kg/s) ou P_el_target_W (W)")

        self.mdot_O2 = self.mdot_H2 * _KG_O2_PAR_KG_H2
        self.mdot_H2O = self.mdot_H2 + self.mdot_O2   # conservation de la masse
        # chaleur fatale = PCS de l'H2 consomme non converti en electricite
        self.Q_waste = self.mdot_H2 * _HHV_H2 - self.P_el_W

        # --- Peuplement des ports ---
        P_out = self.P_out_bar * 1e5
        T_out = self.T_out_degC + 273.15
        self.H2_Inlet.F = self.mdot_H2
        self.O2_Inlet.F = self.mdot_O2
        self.H2O_Outlet.P = P_out
        self.H2O_Outlet.F = self.mdot_H2O
        self.H2O_Outlet.h = PropsSI('H', 'T', T_out, 'P', P_out, 'water')

        self.df = pd.DataFrame(
            {'FuelCell': [
                self.Timestamp,
                round(self.mdot_H2 * 3600.0, 4),
                round(self.eta_HHV_out, 4),
                round(self.eta_LHV_out, 4),
                round(self.P_el_W / 1000.0, 3),
                round(self.Q_waste / 1000.0, 3),
                round(self.mdot_O2 * 3600.0, 4),
                round(self.mdot_H2O * 3600.0, 4),
            ]},
            index=['Timestamp', 'H2_consomme_kg_h', 'eta_HHV', 'eta_LHV',
                   'P_electrique_kW', 'Q_cogeneration_kW',
                   'O2_consomme_kg_h', 'H2O_produite_kg_h'])
