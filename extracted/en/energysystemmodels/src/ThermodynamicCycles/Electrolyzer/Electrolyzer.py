"""Electrolyzer -- electrolyseur de l'eau (power-to-hydrogen), bilan energie + masse.

Convertit une puissance electrique en hydrogene (+ oxygene), par electrolyse :
    H2O(l) -> H2(g) + 1/2 O2(g)

Modele de type BILAN (comme Combustion / TransformerEnergyBalance d'ESM) : on ne
resout pas la courbe de polarisation detaillee (densites de courant d'echange,
diffusion), on relie la puissance electrique aux debits par la loi de Faraday et
un rendement, avec la chaleur fatale par bilan d'energie. Convient au niveau
"systeme energetique" (dimensionnement power-to-X, decarbonation).

Grandeurs de reference (standard, non specifiques a un produit) :
    F         = 96485.33 C/mol         (constante de Faraday)
    HHV(H2)   = 141.80 MJ/kg           (pouvoir calorifique superieur)
    LHV(H2)   = 119.96 MJ/kg           (inferieur)
    V_tn(HHV) = HHV*M_H2/(2F) ~ 1.481 V  (tension thermoneutre : au-dessus, la
                cellule degage de la chaleur ; c'est la reference du rendement HHV)
    stoech.   : 1 kg H2 <- 8.94 kg H2O, -> 7.94 kg O2 (conservation de la masse)

Deux facons de fixer le point de fonctionnement :
    - eta_HHV impose (rendement pouvoir calorifique superieur) ;
    - V_cell (+ n_cells, + eta_faraday) : rendement de tension V_tn/V_cell, le
      rendement HHV global = eta_tension * eta_faraday.

Convention Python (patron ThermodynamicCycles) :
    H2O_Inlet  = eau d'alimentation (port, fluid='water')
    H2_Outlet  = hydrogene produit  (port, fluid='hydrogen')
    O2_Outlet  = oxygene co-produit (port, fluid='oxygen')
    P_el_W     = puissance electrique absorbee (scalaire, W)

VALIDATION (test/Reference/test_vb132_electrolyzer.py, 23/12/2026)
-----------------------------------------------------------------
Ulleberg, Int. J. Hydrogen Energy 28 (2003) 21-33, electrolyseur alcalin
PHOEBUS (26 kW, 7 bar, 21 cellules de 0,25 m2) :
* production MESUREE, Fig. 9 p. 28 (page 8 du PDF, lue sur l'image a
  +/- 0,05 Nm3/h), rendement de Faraday par l'eq. (9) et la Table 3 p. 32
  (f1 = 250 mA2/cm4, f2 = 0,96). Calcule / mesure en Nm3/h (0 degC, 1 bar) :
  0,804 / 0,80 (107 A), 2,08 / 2,09 (250 A), 3,04 / 3,0 (360 A) ;
* tension thermoneutre : 1,4813 V pour 1,482 V (p. 25).
LIMITE : rendement PCS > 1 (V_cell sous 1,481 V) = chaleur absorbee de
l'exterieur (Q_waste < 0, electrolyse a haute temperature) : averti, non refuse.
LIMITE : la tension de cellule est une DONNEE ; la courbe I-U (eq. 8) n'est pas
calculee. Dans cette courbe, t1 = -1,002 (Table 2 p. 32) est une coquille :
l'argument du logarithme devient negatif a 80 degC. Avec -0,1002, le coefficient
t vaut 0,265 a 40 degC, soit la Fig. 13 de la meme page (environ 0,27).
"""

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort
from CoolProp.CoolProp import PropsSI
import warnings

import pandas as pd

from ThermodynamicCycles.recalcul import refuser

# -- Constantes standard --
_F = 96485.332          # C/mol
_M_H2 = 2.01588e-3      # kg/mol
_M_O2 = 31.998e-3
_M_H2O = 18.015e-3
_HHV_H2 = 141.80e6      # J/kg
_LHV_H2 = 119.96e6      # J/kg
_V_TN_HHV = _HHV_H2 * _M_H2 / (2.0 * _F)   # ~ 1.481 V (tension thermoneutre HHV)

# ratio stoechiometrique massique O2/H2 (l'eau consommee se deduit ensuite par
# conservation de la masse : mdot_H2O = mdot_H2 + mdot_O2).
_KG_O2_PAR_KG_H2 = (0.5 * _M_O2) / _M_H2   # ~ 7.94


class Object:
    INTERFACE = {'titre': "Électrolyseur d'eau", 'entrees': ['H2O_Inlet'], 'sorties': ['H2_Outlet', 'O2_Outlet'], 'parametres': [{'k': 'P_el_W', 'l': 'Puissance électrique absorbée', 'u': 'W', 'defaut': 1000000.0}, {'k': 'eta_HHV', 'l': 'Rendement sur PCS', 'u': '-', 'defaut': 0.7}, {'k': 'V_cell', 'l': 'Tension de cellule', 'u': 'V', 'defaut': None}, {'k': 'n_cells', 'l': 'Nombre de cellules', 'u': '-', 'defaut': 1}, {'k': 'eta_faraday', 'l': 'Rendement faradique', 'u': '-', 'defaut': 1.0}, {'k': 'T_out_degC', 'l': 'Température de sortie', 'u': '°C', 'defaut': 60.0}, {'k': 'P_out_bar', 'l': 'Pression de sortie', 'u': 'bar', 'defaut': 30.0}], 'choix': [], 'resultats': [{'k': 'mdot_H2', 'l': "Débit d'hydrogène produit", 'u': 'kg/s'}, {'k': 'mdot_H2O', 'l': "Débit d'eau consommé", 'u': 'kg/s'}, {'k': 'Q_waste', 'l': 'Chaleur fatale', 'u': 'W'}, {'k': 'eta_HHV_out', 'l': 'Rendement PCS effectif', 'u': '-'}, {'k': 'eta_LHV_out', 'l': 'Rendement PCI effectif', 'u': '-'}, {'k': 'I_stack', 'l': 'Courant du stack', 'u': 'A'}, {'k': 'spec_energy_kWh_per_kg', 'l': 'Consommation spécifique', 'u': 'kWh/kg'}]}

    def __init__(self):
        self.Timestamp = None

        self.H2O_Inlet = FluidPort(fluid='water')
        self.H2_Outlet = FluidPort(fluid='hydrogen')
        self.O2_Outlet = FluidPort(fluid='oxygen')

        # --- Entree electrique ---
        self.P_el_W = 1.0e6        # puissance electrique absorbee (W)

        # --- Point de fonctionnement : eta_HHV OU (V_cell [+ n_cells, eta_faraday]) ---
        self.eta_HHV = 0.70        # rendement pouvoir calorifique superieur (defaut)
        self.V_cell = None         # tension de cellule (V) ; si defini, prioritaire
        self.n_cells = 1
        self.eta_faraday = 1.0     # rendement faradique (0..1)

        # --- Conditions des flux produits ---
        self.T_out_degC = 60.0
        self.P_out_bar = 30.0      # H2 souvent produit sous pression (PEM)

        # --- Sorties ---
        self.eta_HHV_out = None    # rendement HHV effectif
        self.eta_LHV_out = None
        self.mdot_H2 = None        # kg/s
        self.mdot_O2 = None
        self.mdot_H2O = None
        self.Q_waste = None        # W (chaleur fatale)
        self.I_stack = None        # A (si V_cell fourni)
        self.spec_energy_kWh_per_kg = None
        self.df = []

    def _refuser(self, message):
        self.mdot_O2 = None
        refuser(self, "Electrolyzer : " + message, sorties=('H2_Outlet', 'O2_Outlet'))

    def calculate(self):
        if self.P_el_W is None or self.P_el_W < 0:
            raise ValueError("Electrolyzer: P_el_W (puissance electrique >= 0) requis")

        # rendement HHV effectif
        if self.V_cell is not None:
            if self.V_cell <= 0:
                self._refuser("V_cell doit etre > 0")
            if not 0 < self.eta_faraday <= 1:
                self._refuser("eta_faraday = %r, fraction dans ]0 ; 1] attendue" % (self.eta_faraday,))
            if not self.n_cells >= 1:
                self._refuser("n_cells = %r, au moins une cellule attendue" % (self.n_cells,))
            eta = (_V_TN_HHV / self.V_cell) * self.eta_faraday
        else:
            eta = self.eta_HHV
            if not eta >= 0:
                self._refuser("eta_HHV = %r, valeur >= 0 attendue" % (eta,))
        if eta > 1:
            warnings.warn("Electrolyzer : rendement PCS %.3f > 1 (%s) : l'electrolyse absorbe de la chaleur "
                          "exterieure (Q_waste < 0), possible a haute temperature seulement (SOEC), pas en "
                          "electrolyse alcaline ou PEM"
                          % (eta, "eta_HHV" if self.V_cell is None else "V_cell = %g V, sous la tension "
                             "thermoneutre de %.3f V" % (self.V_cell, _V_TN_HHV)), stacklevel=2)
        self.eta_HHV_out = eta
        self.eta_LHV_out = eta * (_LHV_H2 / _HHV_H2)

        # loi de definition du rendement HHV : eta = HHV * mdot_H2 / P_el
        self.mdot_H2 = eta * self.P_el_W / _HHV_H2
        self.mdot_O2 = self.mdot_H2 * _KG_O2_PAR_KG_H2
        # eau consommee par CONSERVATION DE LA MASSE (H2O -> H2 + 1/2 O2), exact
        # par construction (evite l'ecart de fermeture du aux masses molaires arrondies).
        self.mdot_H2O = self.mdot_H2 + self.mdot_O2

        # chaleur fatale = puissance electrique non convertie en PCS d'hydrogene
        self.Q_waste = self.P_el_W - self.mdot_H2 * _HHV_H2

        if self.V_cell is not None:
            self.I_stack = self.P_el_W / (self.V_cell * self.n_cells)

        self.spec_energy_kWh_per_kg = (
            (self.P_el_W / self.mdot_H2) / 3.6e6 if self.mdot_H2 > 0 else None)

        # --- Peuplement des ports (debits + enthalpies CoolProp) ---
        P_out = self.P_out_bar * 1e5
        T_out = self.T_out_degC + 273.15
        self.H2_Outlet.P = P_out
        self.H2_Outlet.F = self.mdot_H2
        self.H2_Outlet.h = PropsSI('H', 'T', T_out, 'P', P_out, 'hydrogen')
        self.O2_Outlet.P = P_out
        self.O2_Outlet.F = self.mdot_O2
        self.O2_Outlet.h = PropsSI('H', 'T', T_out, 'P', P_out, 'oxygen')
        # eau consommee : debit d'entree = debit stoechiometrique (bilan de masse)
        self.H2O_Inlet.F = self.mdot_H2O

        self.df = pd.DataFrame(
            {'Electrolyzer': [
                self.Timestamp,
                round(self.P_el_W / 1000.0, 3),
                round(self.eta_HHV_out, 4),
                round(self.eta_LHV_out, 4),
                round(self.mdot_H2 * 3600.0, 4),
                round(self.mdot_O2 * 3600.0, 4),
                round(self.mdot_H2O * 3600.0, 4),
                round(self.Q_waste / 1000.0, 3),
                round(self.spec_energy_kWh_per_kg, 3) if self.spec_energy_kWh_per_kg else None,
                round(self.I_stack, 2) if self.I_stack is not None else None,
            ]},
            index=['Timestamp', 'P_electrique_kW', 'eta_HHV', 'eta_LHV',
                   'H2_produit_kg_h', 'O2_coproduit_kg_h', 'H2O_consommee_kg_h',
                   'Q_fatale_kW', 'Conso_kWh_par_kg_H2', 'I_stack_A'])
