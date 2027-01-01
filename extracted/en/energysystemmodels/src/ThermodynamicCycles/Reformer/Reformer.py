"""Reformer -- reformage vapeur du methane (steam methane reforming, SMR).

Produit l'HYDROGENE a partir d'un combustible (gaz naturel ~ methane) et de
vapeur d'eau, en amont d'une pile a combustible (SOFC, PEMFC) ou pour la
production d'H2. Reference : R. Gicquel, "Energy Systems", chap. 18
(Electrochemical converters), section Reforming, Eq. 18.7/18.14/18.16.

Reactions modelisees :
    (R1)  CH4 + H2O -> CO + 3 H2      dH0 = +206 140 kJ/kmol  (endothermique)  [Eq 18.7/18.14]
    (WGS) CO + H2O <-> CO2 + H2       dH0 =  -41 200 kJ/kmol  (exothermique)   [Eq 18.16]
Bilan global si WGS complet : CH4 + 2 H2O -> CO2 + 4 H2 (dH = +164 940 kJ/kmol).

Le reformage exige de l'eau (rapport molaire vapeur/carbone SC = H2O/CH4 > 1
pour tout convertir) et de la CHALEUR (endothermique) fournie par une chambre de
combustion en amont (via thermocoupleur dans Thermoptim -> ici Q_reform_W).

Modele de type BILAN (comme FuelCell / Electrolyzer / Combustion d'ESM) : on
resout la stoechiometrie et la thermochimie (conversion + chaleur de reaction),
sans la cinetique detaillee. Le taux de conversion du CH4 (X_reform) et la
fraction de CO deplacee par le water-gas shift (X_wgs) sont des parametres ; par
defaut, X_wgs peut etre lu sur l'equilibre WGS a la temperature du reacteur
(une SOFC tolere le CO -> X_wgs=0 est un choix courant ; un PEMFC exige X_wgs->1).

EQUILIBRE WGS (2026-12-01) : l'option historique (Kp/(1+Kp)) est une
APPROXIMATION, conservee par defaut au bit pres. ``wgs_method='exact'`` resout
l'avancement d'equilibre (Dn = 0, independant de P) ; ``wgs_Kp_method=
'cantera'`` prend Kp des donnees NASA au lieu de la correlation non sourcee.

VALIDATION (test/ThermodynamicCycles/Reformer/test_reformeur_wgs_exact.py)
-------------------------------------------------------------------------
* 'exact' + 'cantera' retombe sur ``GibbsReactor`` (minimisation de Gibbs,
  White, Johnson & Dantzig 1958, Cantera) restreint a CO/H2O/CO2/H2 : fraction
  de CO deplacee a 1e-6 (673 K et 1073 K) ;
* ecart de la correlation wgs_Kp a Cantera mesure (-3 % a 673 K, -13 % a
  1073 K) ; ecart de l'approximation Kp/(1+Kp) a l'equilibre mesure.

Convention Python (patron ThermodynamicCycles) :
    Fuel_Inlet  = gaz naturel / methane (port, fluid='methane')
    Steam_Inlet = vapeur d'eau           (port, fluid='water')
    Syngas_Outlet = gaz reforme (H2 + CO + CO2 + H2O)  (port)
    Q_reform_W  = chaleur nette a fournir au reacteur (scalaire, W) -- sortie
"""

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort
from math import exp
import pandas as pd

# -- Masses molaires (kg/mol) derivees des masses ATOMIQUES pour que la masse se
#    conserve EXACTEMENT au travers des reactions (atomes conserves -> masse conservee) --
_M_C = 12.011e-3
_M_H = 1.008e-3
_M_O = 15.999e-3
_M_CH4 = _M_C + 4 * _M_H       # 16.043e-3
_M_H2O = 2 * _M_H + _M_O       # 18.015e-3
_M_H2 = 2 * _M_H               # 2.016e-3
_M_CO = _M_C + _M_O            # 28.010e-3
_M_CO2 = _M_C + 2 * _M_O       # 44.009e-3

# -- Enthalpies standard de reaction (J/mol = kJ/kmol) --
_DH_REFORM = 206_140.0     # CH4 + H2O -> CO + 3H2  (endothermique)
_DH_WGS = -41_200.0        # CO + H2O -> CO2 + H2   (exothermique)


def wgs_Kp(T_K):
    """Constante d'equilibre du water-gas shift CO + H2O <-> CO2 + H2.

    Correlation usuelle (sans dimension, gaz) : ln Kp = 4577.8/T - 4.33.
    WGS exothermique -> Kp decroit avec T (moins favorable a haute temperature).
    """
    return exp(4577.8 / T_K - 4.33)


def wgs_Kp_cantera(T_K):
    """Kp du water-gas shift par exp(-DG0/RT), enthalpies libres standard des
    donnees NASA de Cantera (``gri30.yaml``) -- donnees au lieu d'une
    correlation. ECART MESURE de :func:`wgs_Kp` (correlation non sourcee) :
    -3 % a 673 K, -5 % a 800 K, -13 % a 1073 K, -18 % a 1200 K."""
    import math
    import cantera as ct
    gaz = ct.Solution('gri30.yaml')
    mu = {s: gaz.species(s).thermo.h(T_K) - T_K * gaz.species(s).thermo.s(T_K)
          for s in ('CO', 'H2O', 'CO2', 'H2')}
    dG = mu['CO2'] + mu['H2'] - mu['CO'] - mu['H2O']
    return math.exp(-dG / (ct.gas_constant * T_K))


def wgs_extent_exact(Kp, n_CO, n_H2O, n_H2, n_CO2=0.0):
    """Avancement xi (mol/s) de CO + H2O <-> CO2 + H2 a l'equilibre, EXACT.

    Dn = 0 : Kp = (n_CO2 + xi)(n_H2 + xi) / ((n_CO - xi)(n_H2O - xi)),
    independant de P -> equation du second degre en xi, racine dans
    [0, min(n_CO, n_H2O)]."""
    import math
    a = 1.0 - Kp
    b = (n_CO2 + n_H2) + Kp * (n_CO + n_H2O)
    c = n_CO2 * n_H2 - Kp * n_CO * n_H2O
    if abs(a) < 1e-14:
        xi = -c / b
    else:
        d = math.sqrt(b * b - 4.0 * a * c)
        candidats = [(-b + d) / (2.0 * a), (-b - d) / (2.0 * a)]
        borne = min(n_CO, n_H2O)
        xi = next(x for x in candidats if -1e-12 <= x <= borne + 1e-12)
    return max(0.0, xi)


class Object:
    INTERFACE = {'titre': 'Reformeur de méthane à la vapeur', 'entrees': ['Fuel_Inlet', 'Steam_Inlet'], 'sorties': ['Syngas_Outlet'], 'parametres': [{'k': 'mdot_CH4', 'l': 'Débit de méthane', 'u': 'kg/s', 'defaut': 0.01}, {'k': 'n_CH4_in', 'l': 'Débit molaire de méthane', 'u': 'mol/s', 'defaut': None}, {'k': 'steam_carbon_ratio', 'l': 'Rapport vapeur/carbone', 'u': 'mol/mol', 'defaut': 3.0}, {'k': 'X_reform', 'l': 'Taux de conversion du CH4', 'u': '-', 'defaut': 1.0}, {'k': 'X_wgs', 'l': 'Fraction de CO déplacée (WGS)', 'u': '-', 'defaut': 0.0}, {'k': 'T_reactor_degC', 'l': 'Température du réacteur', 'u': '°C', 'defaut': 800.0}], 'choix': [{'k': 'use_wgs_equilibrium', 'l': "WGS à l'équilibre", 'options': [False, True], 'defaut': False}, {'k': 'wgs_method', 'l': 'Méthode WGS', 'options': ['legacy', 'exact'], 'defaut': 'legacy'}, {'k': 'wgs_Kp_method', 'l': 'Constante d’équilibre WGS', 'options': ['correlation', 'cantera'], 'defaut': 'correlation'}], 'resultats': [{'k': 'mdot_H2', 'l': "Débit d'hydrogène", 'u': 'kg/s'}, {'k': 'H2_yield', 'l': 'Rendement en H2', 'u': 'mol/mol CH4'}, {'k': 'Q_reform_W', 'l': 'Chaleur de reformage requise', 'u': 'W'}, {'k': 'n_CO', 'l': 'Débit molaire de CO', 'u': 'mol/s'}, {'k': 'n_CO2', 'l': 'Débit molaire de CO2', 'u': 'mol/s'}, {'k': 'Kp_wgs', 'l': "Constante d'équilibre WGS", 'u': '-'}]}

    def __init__(self):
        self.Timestamp = None

        self.Fuel_Inlet = FluidPort(fluid='methane')
        self.Steam_Inlet = FluidPort(fluid='water')
        self.Syngas_Outlet = FluidPort(fluid='hydrogen')   # remplace par une composition au calcul

        # --- Entree : debit de methane (kg/s) OU flux molaire (mol/s) ---
        self.mdot_CH4 = None        # kg/s
        self.n_CH4_in = None        # mol/s (prioritaire si defini)

        # --- Parametres ---
        self.steam_carbon_ratio = 3.0   # SC = mol H2O / mol CH4 (industriel ~3 ; >1 requis)
        self.X_reform = 1.0             # taux de conversion du CH4 (1.0 = complet, hypothese SOFC HT)
        self.X_wgs = 0.0                # fraction de CO deplacee par WGS (0 = SOFC tolere CO)
        self.T_reactor_degC = 800.0     # temperature reacteur (info + equilibre WGS)
        self.use_wgs_equilibrium = False  # si True, X_wgs calcule depuis l'equilibre a T
        #: Methode de la conversion d'equilibre (si use_wgs_equilibrium) :
        #: 'legacy' (defaut, inchange) = Kp/(1+Kp), APPROXIMATION declaree ;
        #: 'exact' = avancement d'equilibre resolu (wgs_extent_exact).
        self.wgs_method = 'legacy'
        #: Kp : 'correlation' (defaut, wgs_Kp) ou 'cantera' (wgs_Kp_cantera).
        self.wgs_Kp_method = 'correlation'

        # --- Sorties (mol/s) ---
        self.n_CH4_out = None
        self.n_H2 = None
        self.n_CO = None
        self.n_CO2 = None
        self.n_H2O_out = None
        self.mdot_H2 = None
        self.H2_yield = None            # mol H2 / mol CH4 alimente
        self.Q_reform_W = None          # chaleur nette requise (endothermique > 0)
        self.Kp_wgs = None
        self.df = []

    def calculate(self):
        # --- Flux molaire de methane a l'entree ---
        if self.n_CH4_in is not None:
            n_CH4 = self.n_CH4_in
        elif self.mdot_CH4 is not None:
            n_CH4 = self.mdot_CH4 / _M_CH4
        else:
            raise ValueError("Reformer: definir mdot_CH4 (kg/s) ou n_CH4_in (mol/s)")

        SC = self.steam_carbon_ratio
        if SC < 1.0:
            raise ValueError("Reformer: rapport vapeur/carbone SC doit etre > 1 (tout convertir)")

        T_K = self.T_reactor_degC + 273.15
        if self.wgs_Kp_method not in ('correlation', 'cantera'):
            raise ValueError("Reformer: wgs_Kp_method 'correlation' ou 'cantera'")
        if self.wgs_method not in ('legacy', 'exact'):
            raise ValueError("Reformer: wgs_method 'legacy' ou 'exact'")
        self.Kp_wgs = wgs_Kp(T_K) if self.wgs_Kp_method == 'correlation' else wgs_Kp_cantera(T_K)

        # --- Reformage (R1) : X_reform du CH4 -> CO + 3 H2, consomme 1 H2O ---
        n_reform = self.X_reform * n_CH4
        self.n_CH4_out = n_CH4 - n_reform

        # --- Water-gas shift : fraction X_wgs du CO -> CO2 + H2, consomme 1 H2O ---
        if self.use_wgs_equilibrium:
            # approximation : conversion d'equilibre a partir de Kp (CO + H2O -> CO2 + H2),
            # bornee a [0,1] ; simple estimation Kp/(1+Kp) (ordre de grandeur, sans resoudre
            # le systeme complet des pressions partielles).
            if self.wgs_method == 'exact':
                xi = wgs_extent_exact(self.Kp_wgs, n_reform,
                                      SC * n_CH4 - n_reform, 3.0 * n_reform)
                x_wgs = xi / n_reform if n_reform > 0 else 0.0
            else:
                x_wgs = self.Kp_wgs / (1.0 + self.Kp_wgs)
        else:
            x_wgs = self.X_wgs
        x_wgs = max(0.0, min(1.0, x_wgs))
        n_shift = x_wgs * n_reform

        # --- Bilan molaire des especes en sortie ---
        self.n_H2 = 3.0 * n_reform + n_shift
        self.n_CO = n_reform - n_shift
        self.n_CO2 = n_shift
        self.n_H2O_out = SC * n_CH4 - n_reform - n_shift   # eau restante
        if self.n_H2O_out < 0:
            raise ValueError("Reformer: vapeur insuffisante (augmenter steam_carbon_ratio)")

        self.mdot_H2 = self.n_H2 * _M_H2
        self.H2_yield = self.n_H2 / n_CH4 if n_CH4 > 0 else 0.0

        # --- Chaleur nette de reaction (endothermique R1 - exothermique WGS) ---
        self.Q_reform_W = n_reform * _DH_REFORM + n_shift * _DH_WGS

        # --- Bilan atomique (verification interne, conservation C/H/O) ---
        C_in = n_CH4
        C_out = self.n_CH4_out + self.n_CO + self.n_CO2
        H_in = 4 * n_CH4 + 2 * (SC * n_CH4)                       # H de CH4 + H2O
        H_out = 4 * self.n_CH4_out + 2 * self.n_H2 + 2 * self.n_H2O_out
        O_in = SC * n_CH4                                          # O de H2O
        O_out = self.n_CO + 2 * self.n_CO2 + self.n_H2O_out
        self._atom_balance_ok = (
            abs(C_in - C_out) < 1e-9 and abs(H_in - H_out) < 1e-9 and abs(O_in - O_out) < 1e-9)

        # --- Peuplement du port de sortie (syngas) : debit massique total ---
        mdot_out = (self.n_CH4_out * _M_CH4 + self.n_H2 * _M_H2 + self.n_CO * _M_CO
                    + self.n_CO2 * _M_CO2 + self.n_H2O_out * _M_H2O)
        self.Fuel_Inlet.F = n_CH4 * _M_CH4
        self.Steam_Inlet.F = SC * n_CH4 * _M_H2O
        self.Syngas_Outlet.F = mdot_out
        # Port de sortie (item 16 lot 3, 2026-12-01) : il etait declare
        # fluid='hydrogen', ce qui est FAUX pour un gaz reforme. La composition
        # voyage comme DONNEE (base molaire), avec T du reacteur et P la plus
        # faible des pressions d'entree connues. h N'EST PAS CALCULEE, ecart
        # declare : CoolProp borne CO a 500 K et CH4 a 625 K, sous T reacteur.
        n_tot = self.n_CH4_out + self.n_H2 + self.n_CO + self.n_CO2 + self.n_H2O_out
        P_entrees = [p for p in (self.Fuel_Inlet.P, self.Steam_Inlet.P) if p is not None]
        self.Syngas_Outlet.set_composition(
            {'CH4': self.n_CH4_out / n_tot, 'H2': self.n_H2 / n_tot,
             'CO': self.n_CO / n_tot, 'CO2': self.n_CO2 / n_tot,
             'H2O': self.n_H2O_out / n_tot},
            basis='mole', P=min(P_entrees) if P_entrees else None, F=mdot_out)
        self.Syngas_Outlet.T = T_K

        self.df = pd.DataFrame(
            {'Reformer': [
                self.Timestamp,
                round(n_CH4 * 3600.0, 4),
                round(self.steam_carbon_ratio, 3),
                round(self.X_reform, 3),
                round(x_wgs, 3),
                round(self.H2_yield, 4),
                round(self.mdot_H2 * 3600.0, 4),
                round(self.Q_reform_W / 1000.0, 3),
                round(self.Kp_wgs, 4),
            ]},
            index=['Timestamp', 'CH4_in_mol_h', 'SC_ratio', 'X_reform', 'X_wgs',
                   'H2_yield_mol_per_CH4', 'H2_produit_kg_h', 'Q_reform_kW', 'Kp_wgs'])
