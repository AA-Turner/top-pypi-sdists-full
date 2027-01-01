"""OxyCombustion -- oxy-combustion stoechiometrique avec recyclage de fumees.

Reproduit la brique commune des cycles a oxy-combustion decrits par R. Gicquel,
"Energy Systems", chap. 15 (Stirling, future nuclear, oxyfuel cycles), section
"Oxy-combustion cycles" (p. 424-434). L'oxy-combustion remplace l'air par de
l'OXYGENE PUR : les fumees sont alors composees quasi exclusivement de CO2 et
d'H2O, le CO2 est capturable par simple condensation de l'eau (emissions nettes
de GES nulles), et les NOx disparaissent.

Comme la combustion a l'O2 pur serait beaucoup trop chaude, on RECYCLE une partie
des fumees (CO2 et/ou H2O) comme diluant thermique de l'oxydant -- exactement le
role de l'azote dans une turbine a gaz classique. Le taux de recyclage fixe la
temperature de fin de combustion (~1350 C dans l'exemple Oxy-fuel du livre).

Quatre cycles oxyfuel « ASU » (unite de separation d'air cryogenique) sont
compares dans le livre (rendements BRUTS) :
    Oxy-fuel   : 35 MW,   60.6 %   (cycle combine, oxydant O2 + CO2)
    Water cycle: 47.8 MW, 56.5 %   (regeneratif, oxydant O2 + H2O, resurchauffe)
    Graz       : 396 MW,  56.4 %   (cycles gaz + vapeur integres)
    AZEP / CLC : 403/378 MW, 59/53.28 % (separation interne : membrane / boucle chimique)
Leurs excellentes performances brutes doivent etre corrigees du COUT de separation
de l'oxygene (~1335 kJ/kg O2, cf. `oxygen_separation_work`), soit une reduction de
10.5 a ~12 points de rendement (Table 15.3).

Modele (type BILAN, comme Combustion / Reformer d'ESM) : combustion
STOECHIOMETRIQUE d'un combustible C_x H_y O_z par l'O2 pur :

    C_x H_y O_z + (x + y/4 - z/2) O2 -> x CO2 + (y/2) H2O

- masses molaires derivees des masses ATOMIQUES -> masse conservee exacte ;
- chaleur de reaction = n_fuel * PCI (LHV) ;
- temperature adiabatique de fin de combustion resolue par bilan enthalpique
  (CoolProp) en tenant compte du diluant recycle (CO2 / H2O).

Convention Python (patron ThermodynamicCycles) :
    Fuel_Inlet    = combustible (methane par defaut)   (port, masse)
    Oxygen_Inlet  = oxygene pur                          (port, masse)
    Recycle_Inlet = fumees recyclees (CO2 + H2O)         (port, masse)
    FlueGas_Outlet= fumees (CO2 + H2O)                   (port, masse)
"""

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort
from CoolProp.CoolProp import PropsSI
from scipy.optimize import brentq
import pandas as pd

# -- Masses atomiques (kg/mol) -> conservation exacte de la masse --
_M_C = 12.011e-3
_M_H = 1.008e-3
_M_O = 15.999e-3
_M_O2 = 2 * _M_O            # 31.998e-3
_M_CO2 = _M_C + 2 * _M_O    # 44.009e-3
_M_H2O = 2 * _M_H + _M_O    # 18.015e-3

# -- PCI molaires (kJ/mol) de quelques combustibles courants --
_LHV_MOL = {
    'methane': 802.3e3,     # CH4  (J/mol)
    'hydrogen': 241.8e3,    # H2
    'carbon monoxide': 283.0e3,   # CO
}
# -- Formule elementaire (x C, y H, z O) par combustible --
_FORMULA = {
    'methane': (1, 4, 0),
    'hydrogen': (0, 2, 0),
    'carbon monoxide': (1, 0, 1),
}


def oxygen_separation_work(T_boil_K=85.0, T_amb_K=300.0, exergy_eff=0.40,
                           q_condense_kW_per_kg=211.0):
    """Estimation du travail de separation cryogenique de l'oxygene (kJ/kg O2).

    Methode simplifiee du livre (p.431-433) : le cout de production d'O2 est
    assimile a la puissance de CONDENSATION de l'oxygene a 85 K, evaluee comme :

      1) chaleur a evacuer pour condenser 1 kg/s d'O2 a 85 K : ~211 kW ;
      2) machine de Carnot inverse parfaite : COP_frigo = T_boil/(T_amb - T_boil)
         (= 85/(300-85) = 0.395) -> puissance mecanique ideale 211/0.395 = 534 kW ;
      3) rendement exergetique reel d'une machine frigorifique (~40 %) :
         534/0.40 = 1335 kW, soit 1335 kJ/kg d'O2.
    """
    cop_carnot = T_boil_K / (T_amb_K - T_boil_K)
    w_ideal = q_condense_kW_per_kg / cop_carnot          # kW par kg/s -> kJ/kg
    return w_ideal / exergy_eff                          # kJ/kg O2


def net_efficiency(gross_eff, mO2_kg_s, Qfuel_MW, w_O2_kJ_per_kg=None):
    """Rendement NET d'un cycle oxyfuel = brut - penalite de separation O2.

    penalite (points) = (w_O2 [kW/kg/s] * mO2 [kg/s]) / (Qfuel [MW]).
    Retourne (eta_net, reduction_points).
    """
    if w_O2_kJ_per_kg is None:
        w_O2_kJ_per_kg = oxygen_separation_work()
    W_sep_MW = w_O2_kJ_per_kg * mO2_kg_s / 1000.0
    reduction = W_sep_MW / Qfuel_MW
    return gross_eff - reduction, reduction


class Object:
    """Oxy-combustion stœchiométrique avec recyclage des fumées (voir l'en-tête du module).

    VALIDATION (test/ThermodynamicCycles/OxyCombustion/test_OxyCombustion_Gicquel.py, 25/12/2026)
    R. Gicquel, Energy Systems: A New Approach to Engineering Thermodynamics, 2e éd., CRC Press, 2021
    (``gicquel_2021``), ch. 15, p. 424-425 et figure 15.41 p. 431 (cycle Oxy-fuel) : 4,4 kg/s d'O2,
    35 kg/s de CO2 recyclé, comburant à 347,22 °C, 40 bar, méthane stœchiométrique.
    Calculé / publié :
    * méthane 1,103 / 1,1 kg/s ; fumées 40,50 / 40,5 kg/s ;
    * puissance du combustible (PCI) 55 162 / 55 143 kW (+0,03 %) ;
    * cycle combiné assemblé (compresseur de CO2 mono-étagé, turbine à gaz, cycle à vapeur ; pas de
      compresseur d'oxygène, comme dans le bilan du livre) : 33 777 / 33 469 kW (+0,92 %), rendement
      brut 61,2 / 60,7 %.
    ÉCART CONNU, NON CORRIGÉ : fin de combustion à 1 370,2 °C pour 1 358,53 °C publiés (+11,7 K,
    +0,9 %). Le bilan chauffe les fumées de ``T_inlet_degC`` à la température de flamme avec
    n_fuel × PCI : il suppose le combustible entré à la température du comburant et le PCI pris à
    cette température. Le méthane du livre entre froid (20 bar, figure 15.41). À la température de
    flamme publiée, le cycle assemblé rend 33 533 kW (+0,19 %).
    """
    INTERFACE = {'titre': 'Oxy-combustion avec recyclage des fumées', 'entrees': ['Fuel_Inlet', 'Oxygen_Inlet', 'Recycle_Inlet'], 'sorties': ['FlueGas_Outlet'], 'parametres': [{'k': 'mdot_fuel', 'l': 'Débit de combustible', 'u': 'kg/s', 'defaut': None}, {'k': 'n_fuel_in', 'l': 'Débit molaire de combustible (prioritaire)', 'u': 'mol/s', 'defaut': None}, {'k': 'LHV_mol', 'l': 'PCI molaire', 'u': 'J/mol', 'defaut': None}, {'k': 'O2_excess', 'l': 'Excès d’O2', 'u': '', 'defaut': 0.0}, {'k': 'mdot_recycle_CO2', 'l': 'CO2 recyclé', 'u': 'kg/s', 'defaut': 0.0}, {'k': 'mdot_recycle_H2O', 'l': 'H2O recyclée', 'u': 'kg/s', 'defaut': 0.0}, {'k': 'T_inlet_degC', 'l': 'Température de l’oxydant en entrée', 'u': '°C', 'defaut': 300.0}, {'k': 'P_comb_bar', 'l': 'Pression de combustion', 'u': 'bar', 'defaut': 40.0}], 'choix': [{'k': 'fuel', 'l': 'Combustible', 'options': ['methane', 'hydrogen', 'carbon monoxide'], 'defaut': 'methane'}], 'resultats': [{'k': 'Q_comb_W', 'l': 'Chaleur de réaction', 'u': 'W'}, {'k': 'T_flame_degC', 'l': 'Température adiabatique de flamme', 'u': '°C'}, {'k': 'mdot_O2', 'l': 'Débit d’O2', 'u': 'kg/s'}, {'k': 'mdot_flue', 'l': 'Débit des fumées', 'u': 'kg/s'}, {'k': 'mdot_CO2_captured', 'l': 'CO2 capturable', 'u': 'kg/s'}, {'k': 'flue_CO2_mass_frac', 'l': 'Fraction massique de CO2 des fumées', 'u': ''}]}

    def __init__(self):
        self.Timestamp = None

        self.Fuel_Inlet = FluidPort(fluid='methane')
        self.Oxygen_Inlet = FluidPort(fluid='oxygen')
        self.Recycle_Inlet = FluidPort(fluid='CO2')
        self.FlueGas_Outlet = FluidPort(fluid='CO2')

        # --- Combustible ---
        self.fuel = 'methane'
        self.LHV_mol = None             # J/mol (deduit du combustible si None)
        self.fuel_formula = None        # (x, y, z) ; deduit du combustible si None
        self.mdot_fuel = None           # kg/s (OU n_fuel_in mol/s)
        self.n_fuel_in = None           # mol/s (prioritaire si defini)

        # --- Oxydant : O2 pur (stoechiometrique par defaut) ---
        self.O2_excess = 0.0            # exces d'O2 (0 = stoechiometrique, oxy-combustion)

        # --- Diluant recycle (fumees : CO2 + eventuellement H2O) ---
        self.mdot_recycle_CO2 = 0.0     # kg/s de CO2 recycle
        self.mdot_recycle_H2O = 0.0     # kg/s d'H2O recyclee
        self.T_inlet_degC = 300.0       # temperature de l'oxydant/diluant en entree chambre
        self.P_comb_bar = 40.0          # pression de combustion (info CoolProp)

        # --- Sorties ---
        self.n_fuel = None
        self.n_O2 = None
        self.mdot_O2 = None
        self.n_CO2 = None               # CO2 produit par la combustion (mol/s)
        self.n_H2O = None               # H2O produit par la combustion (mol/s)
        self.Q_comb_W = None            # chaleur de reaction (= n_fuel * PCI)
        self.T_flame_degC = None        # temperature adiabatique de fin de combustion
        self.mdot_flue = None           # debit total des fumees (kg/s)
        self.mdot_CO2_captured = None   # CO2 capturable (produit par la combustion)
        self.flue_CO2_mass_frac = None
        self.flue_H2O_mass_frac = None
        self.zero_emission = True       # oxy-combustion : fumees = CO2 + H2O uniquement
        self.df = []

    def calculate(self):
        # --- Combustible : formule et PCI ---
        if self.fuel_formula is not None:
            x, y, z = self.fuel_formula
        elif self.fuel in _FORMULA:
            x, y, z = _FORMULA[self.fuel]
        else:
            raise ValueError(f"OxyCombustion: formule inconnue pour '{self.fuel}' (definir fuel_formula)")
        if self.LHV_mol is not None:
            LHV = self.LHV_mol
        elif self.fuel in _LHV_MOL:
            LHV = _LHV_MOL[self.fuel]
        else:
            raise ValueError(f"OxyCombustion: PCI inconnu pour '{self.fuel}' (definir LHV_mol)")

        M_fuel = x * _M_C + y * _M_H + z * _M_O
        if M_fuel <= 0:
            raise ValueError("OxyCombustion: combustible invalide (masse molaire nulle)")

        # --- Flux molaire de combustible ---
        if self.n_fuel_in is not None:
            n_fuel = self.n_fuel_in
        elif self.mdot_fuel is not None:
            n_fuel = self.mdot_fuel / M_fuel
        else:
            n_fuel = 1.0
        self.n_fuel = n_fuel

        # --- Stoechiometrie : C_x H_y O_z + (x + y/4 - z/2) O2 -> x CO2 + y/2 H2O ---
        a_stoich = x + y / 4.0 - z / 2.0
        if a_stoich <= 0:
            raise ValueError("OxyCombustion: combustible trop oxygene (O2 stoechiometrique <= 0)")
        self.n_O2 = a_stoich * n_fuel * (1.0 + self.O2_excess)
        self.mdot_O2 = self.n_O2 * _M_O2
        self.n_CO2 = x * n_fuel
        self.n_H2O = (y / 2.0) * n_fuel

        # --- Chaleur de reaction ---
        self.Q_comb_W = n_fuel * LHV

        # --- Bilan matiere des fumees (produits + diluant recycle) ---
        m_CO2_comb = self.n_CO2 * _M_CO2
        m_H2O_comb = self.n_H2O * _M_H2O
        m_O2_excess = self.O2_excess * a_stoich * n_fuel * _M_O2
        m_CO2_tot = m_CO2_comb + self.mdot_recycle_CO2
        m_H2O_tot = m_H2O_comb + self.mdot_recycle_H2O
        self.mdot_flue = m_CO2_tot + m_H2O_tot + m_O2_excess
        self.mdot_CO2_captured = m_CO2_comb          # CO2 net produit, capturable
        self.flue_CO2_mass_frac = m_CO2_tot / self.mdot_flue
        self.flue_H2O_mass_frac = m_H2O_tot / self.mdot_flue
        self.zero_emission = (self.O2_excess >= 0.0)  # aucune espece azotee -> pas de NOx, CO2 capturable

        # --- Temperature adiabatique de fin de combustion (bilan enthalpique) ---
        #     Q + diluant/produits(T_in) = diluant/produits(T_flame). On chauffe
        #     [CO2 total + H2O total (+ O2 exces)] de T_in a T_flame avec Q.
        P = self.P_comb_bar * 1e5
        T_in = self.T_inlet_degC + 273.15

        def h_products(T):
            h = m_CO2_tot * PropsSI('H', 'T', T, 'P', P, 'CO2')
            h += m_H2O_tot * PropsSI('H', 'T', T, 'P', P, 'water')
            if m_O2_excess > 0:
                h += m_O2_excess * PropsSI('H', 'T', T, 'P', P, 'oxygen')
            return h

        h_in = h_products(T_in)
        try:
            # borne haute : eau reste gazeuse a P >> Psat ; CO2 sur-critique -> pas de singularite
            T_flame = brentq(lambda T: h_products(T) - h_in - self.Q_comb_W,
                             T_in + 1.0, 6000.0)
            self.T_flame_degC = T_flame - 273.15
        except ValueError:
            self.T_flame_degC = None      # pas de convergence (diluant insuffisant/excessif)

        # --- Bilan atomique interne (C / H / O) ---
        C_in = x * n_fuel
        C_out = self.n_CO2
        H_in = y * n_fuel
        H_out = 2.0 * self.n_H2O
        O_in = z * n_fuel + 2.0 * self.n_O2
        O_out = 2.0 * self.n_CO2 + self.n_H2O + 2.0 * (self.O2_excess * a_stoich * n_fuel)
        self._atom_balance_ok = (abs(C_in - C_out) < 1e-9 * max(1.0, n_fuel)
                                 and abs(H_in - H_out) < 1e-9 * max(1.0, n_fuel)
                                 and abs(O_in - O_out) < 1e-9 * max(1.0, n_fuel))

        # --- Peuplement des ports (masse) ; conservation entree = sortie ---
        m_fuel = n_fuel * M_fuel
        self.Fuel_Inlet.F = m_fuel
        self.Oxygen_Inlet.F = self.mdot_O2
        self.Recycle_Inlet.F = self.mdot_recycle_CO2 + self.mdot_recycle_H2O
        self.FlueGas_Outlet.F = self.mdot_flue
        # Port de sortie complet (item 16, 2026-12-01). Les fumees CO2 + H2O
        # (+ O2) ne sont PAS un fluide CoolProp, et le modele interne de gaz
        # humide (cp constants, 100-300 C, non cite) ne vaut pas a la flamme :
        # la composition voyage comme DONNEE (base massique), avec P, T et
        # h = somme massique des enthalpies CoolProp des corps purs (melange
        # ideal) -- le MEME bilan que celui qui fixe T_flame ci-dessus. Sans
        # T_flame (pas de convergence), T et h restent None.
        composition = {'CO2': m_CO2_tot, 'H2O': m_H2O_tot}
        if m_O2_excess > 0:
            composition['O2'] = m_O2_excess
        self.FlueGas_Outlet.set_composition(
            {k: v / self.mdot_flue for k, v in composition.items()},
            basis='mass', P=P, F=self.mdot_flue)
        if self.T_flame_degC is not None:
            T_out = self.T_flame_degC + 273.15
            self.FlueGas_Outlet.T = T_out
            self.FlueGas_Outlet.h = h_products(T_out) / self.mdot_flue
        m_in = m_fuel + self.mdot_O2 + self.mdot_recycle_CO2 + self.mdot_recycle_H2O
        self._mass_balance_ok = abs(m_in - self.mdot_flue) < 1e-9 * max(1.0, self.mdot_flue)

        self.df = pd.DataFrame(
            {'OxyCombustion': [
                self.Timestamp,
                self.fuel,
                round(m_fuel * 3600.0, 4),
                round(self.mdot_O2, 4),
                round(self.Q_comb_W / 1e6, 4),
                None if self.T_flame_degC is None else round(self.T_flame_degC, 1),
                round(self.mdot_flue, 4),
                round(self.mdot_CO2_captured, 4),
                round(100.0 * self.flue_CO2_mass_frac, 2),
                round(100.0 * self.flue_H2O_mass_frac, 2),
            ]},
            index=['Timestamp', 'fuel', 'fuel_kg_h', 'O2_kg_s', 'Q_comb_MW',
                   'T_flame_degC', 'flue_kg_s', 'CO2_captured_kg_s',
                   'flue_CO2_%mass', 'flue_H2O_%mass'])
