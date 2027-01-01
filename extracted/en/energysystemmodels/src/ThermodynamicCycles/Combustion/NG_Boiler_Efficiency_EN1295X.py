import logging
import warnings

import numpy as np
import pandas as pd
import re
from AHU.air_humide.air_humide import Air_Pv_sat
from ThermodynamicCycles.Combustion.NG_Heating_Value import NG_Heating_Value
from ThermodynamicCycles.FluidPort.FluidPort import FluidPort
from CoolProp.CoolProp import PropsSI
from ThermodynamicCycles.recalcul import oublier, publier, refuser
from ThermodynamicCycles.Combustion import FlueGasAnalysis as _fumees

try:
    from CoolProp.CoolProp import PropsSI as _CP_PropsSI
    _HAS_COOLPROP = True
except ImportError:
    _HAS_COOLPROP = False


class HumidGasMixturePort:
    """Port générique pour mélange gazeux humide (CO2, H2O, N2, O2, Ar, ...).

    Calcule les propriétés thermodynamiques du mélange à partir de la
    composition volumique et de la température, en utilisant CoolProp
    pour chaque composant individuel (le mélange complet n'est pas géré
    par CoolProp à pression atmosphérique).

    Conforme EN12952-15 : enthalpies par composant, point de rosée,
    chaleur latente de condensation.
    """

    # Molar masses (g/mol)
    M = {'CO2': 44.01, 'H2O': 18.015, 'N2': 28.013, 'O2': 32.0, 'Ar': 39.948}

    # CoolProp names for individual species. SO2, HCl et CO ajoutes pour les
    # fumees de combustibles solides (soufre, chlore) : avant, ils tombaient
    # sur le repli « ~N2 » de calculate_properties / enthalpy_at.
    _CP = {'CO2': 'CarbonDioxide', 'N2': 'Nitrogen', 'O2': 'Oxygen', 'Ar': 'Argon',
           'SO2': 'SulfurDioxide', 'HCl': 'HydrogenChloride', 'CO': 'CarbonMonoxide'}

    # Latent heat of water at 25°C (kJ/kg) — EN12952-15 §4.2
    LATENT_HEAT_25 = 2442.5

    def __init__(self):
        self.fluid = "flue_gas"
        self.F = None           # kg/s
        self.F_Nm3h = None      # Nm3/h total
        self.P = 101325         # Pa
        self.T = None           # K
        self.h = None           # J/kg (enthalpie massique mix, ref 25°C)
        self.S = None
        self.rho = None         # kg/m3 at T
        self.rho_Nm3 = None     # kg/Nm3 (at 0°C, 101325 Pa)
        self.cp = None          # J/kg/K
        self.composition = {}   # {'CO2': vol_frac, ...}
        self.T_condensation = None  # °C (dew point)
        self.df = pd.DataFrame()

    def set_composition(self, composition):
        """Set volumetric composition (fractions, must sum to ~1)."""
        total = sum(composition.values())
        self.composition = {sp: v / total for sp, v in composition.items()}

    def calculate_properties(self, T_ref_C=25.0):
        """Calculate all thermodynamic properties at self.T and self.P.

        Uses CoolProp for CO2, N2, O2, Ar individual enthalpies.
        Uses steam tables (CoolProp at low P) for H2O vapor.
        """
        if self.T is None or not self.composition:
            return

        T_K = self.T
        T_ref_K = T_ref_C + 273.15
        P = self.P

        # --- Molar mass and density of mix ---
        M_mix = sum(self.composition.get(sp, 0) * self.M.get(sp, 28) for sp in self.composition)
        self.rho_Nm3 = M_mix / 22.414  # kg/Nm3
        self.rho = M_mix * P / (8.314510 * T_K * 1000)  # kg/m3 ideal gas

        # --- Enthalpy of each component (J/kg_mix) ---
        h_mix = 0.0   # J/kg of mix
        cp_mix = 0.0  # J/kg/K of mix

        for sp, x_vol in self.composition.items():
            mass_frac = x_vol * self.M.get(sp, 28) / M_mix

            if sp == 'H2O':
                h_sp, cp_sp = self._h2o_vapor_props(T_K, T_ref_K)
            elif sp in self._CP:
                h_sp, cp_sp = self._coolprop_props(sp, T_K, T_ref_K, P)
            else:
                h_sp = 1300.0 * (T_K - T_ref_K)  # fallback ~N2
                cp_sp = 1300.0

            h_mix += mass_frac * h_sp
            cp_mix += mass_frac * cp_sp

        self.h = h_mix    # J/kg relative to T_ref
        self.cp = cp_mix  # J/kg/K at T

        # --- Flow conversion ---
        if self.F_Nm3h is not None and self.F is None:
            self.F = self.F_Nm3h * self.rho_Nm3 / 3600.0
        elif self.F is not None and self.F_Nm3h is None:
            self.F_Nm3h = self.F * 3600.0 / self.rho_Nm3

        # --- Dew point from H2O partial pressure ---
        x_H2O = self.composition.get('H2O', 0)
        if x_H2O > 0:
            P_H2O = x_H2O * P
            if P_H2O > 610.78:
                ln_r = np.log(P_H2O / 610.78)
                self.T_condensation = 237.29 * ln_r / (17.2694 - ln_r)
            else:
                self.T_condensation = 0.0
        else:
            self.T_condensation = 0.0

        # --- Build df ---
        self._build_df()

    def enthalpy_at(self, T_C, T_ref_C=25.0):
        """Enthalpy of the mix at T_C in kW per (Nm3/h of mix), ref T_ref_C."""
        T_K = T_C + 273.15
        T_ref_K = T_ref_C + 273.15
        h = 0.0  # kJ/Nm3_mix
        for sp, x_vol in self.composition.items():
            if sp == 'H2O':
                h_sp_kg, _ = self._h2o_vapor_props(T_K, T_ref_K)
            elif sp in self._CP:
                h_sp_kg, _ = self._coolprop_props(sp, T_K, T_ref_K, self.P)
            else:
                h_sp_kg = 1300.0 * (T_K - T_ref_K)
            rho_sp = self.M.get(sp, 28) / 22.414  # kg/Nm3 of species
            h += x_vol * h_sp_kg * rho_sp / 1000.0  # kJ/Nm3_mix
        return h / 3600.0  # kW per (Nm3/h)

    @classmethod
    def mixture_enthalpy_kWh_Nm3(cls, composition, T_C, T_ref_C=25.0, P=101325.0, ignore=()):
        """Enthalpie (kWh/Nm3 de melange) a T_C par rapport a T_ref_C, CoolProp par constituant.

        Contrairement a `enthalpy_at`, la composition n'est PAS renormalisee et
        un constituant sans propriete CoolProp leve une exception au lieu du
        repli « ~N2 » -- sauf s'il est nomme dans `ignore` (traces, ex. HF
        absent de CoolProp), choix alors explicite chez l'appelant.
        """
        T_K, T_ref_K = T_C + 273.15, T_ref_C + 273.15
        h = 0.0  # kJ/Nm3 de melange
        for sp, x_vol in composition.items():
            if sp in ignore or x_vol == 0:
                continue
            if sp == 'H2O':
                h_kg, _ = cls._h2o_vapor_props(T_K, T_ref_K)
            elif sp in cls._CP:
                name = cls._CP[sp]
                h_kg = PropsSI('H', 'T', T_K, 'P', P, name) - PropsSI('H', 'T', T_ref_K, 'P', P, name)
            else:
                raise ValueError(f"Constituant sans propriete CoolProp : {sp!r} (le nommer dans ignore=)")
            h += x_vol * h_kg * cls.molar_mass_g_mol(sp) / cls.VMOL_L / 1000.0
        return h / 3600.0

    #: Volume molaire normal (l/mol, 0 °C, 101 325 Pa) -- R * 273,15 / 101 325
    VMOL_L = 8.314462618 * 273.15 / 101325 * 1000

    # NOTE (audit des classeurs, A2, mesure du 2026-12-05) : la chaleur utile
    # publiee n'est PAS la meme en base PCI et en base PCS -- mesure a
    # 1 000 Nm3/h de CH4, fumees 50 °C, design 22 MW : 10 166,0 kW au PCI
    # contre 10 187,2 kW au PCS, soit -21,1 kW d'ecart (l'audit annoncait
    # -41,7 kW sur son propre cas). La cause est la base de la latente de
    # l'eau : ISO 6976 la prend a 15 °C, la norme a 25 °C. Ce n'est donc pas
    # une erreur de calcul mais deux conventions qui cohabitent : un lecteur
    # qui compare les deux rendements doit le savoir. Non corrige : changer
    # de base modifierait tous les cas publies.

    @classmethod
    def molar_mass_g_mol(cls, sp, extra=None):
        """Masse molaire (g/mol) : CoolProp si le corps y est, sinon `extra`, sinon M historique."""
        if extra and sp in extra:
            return extra[sp]
        if sp == 'H2O':
            return PropsSI('M', 'Water') * 1000.0
        if sp in cls._CP:
            return PropsSI('M', cls._CP[sp]) * 1000.0
        if sp in cls.M:
            return cls.M[sp]
        raise ValueError(f"Masse molaire inconnue : {sp!r} (la fournir dans extra=)")

    @classmethod
    def normal_density(cls, composition, extra_molar_mass=None):
        """Masse volumique normale (kg/Nm3, 0 °C, 101 325 Pa) d'un melange de gaz parfaits."""
        return sum(x * cls.molar_mass_g_mol(sp, extra_molar_mass) for sp, x in composition.items()) / cls.VMOL_L

    def condensation_heat(self, T_fg_C):
        """Heat recoverable by condensing water between T_condensation and T_fg.

        Returns (kW per Nm3/h of mix, kg_condensed per Nm3/h of mix).
        """
        if self.T_condensation is None or T_fg_C >= self.T_condensation:
            return 0.0, 0.0

        x_H2O = self.composition.get('H2O', 0)
        Psat_fg = 610.78 * np.exp(17.2694 * T_fg_C / (T_fg_C + 237.29))
        x_sat = Psat_fg / self.P
        fg_dry = 1.0 - x_H2O
        H2O_remaining = x_sat / (1 - x_sat) * fg_dry if x_sat < 1 else x_H2O
        H2O_condensed_Nm3 = max(0, x_H2O - H2O_remaining)
        kg_condensed = H2O_condensed_Nm3 * 18.015 / 22.414  # kg per Nm3 mix

        latent = kg_condensed * self.LATENT_HEAT_25 / 3600.0  # kW per Nm3/h
        sensible = kg_condensed * 4.18 * (self.T_condensation - T_fg_C) / 3600.0
        # ⚠️ ECART MESURE, NON CORRIGE (audit des classeurs, A1, 2026-12-05).
        #
        # `latent` prend la chaleur latente a 25 °C ; `sensible` y AJOUTE la
        # redescente du condensat de T_cond a T_fg. Or la latente a 25 °C
        # contient DEJA cette redescente : le gain reel est h_v(25 °C) -
        # h_l(T_fg), soit 2 378,9 kJ/kg au cas gaz de reference, contre
        # 2 442,5 + 75,0 = 2 517,5 kJ/kg ici. Les deux termes s'additionnent
        # alors qu'ils se recouvrent.
        #
        # Mesure du 2026-12-05 (CH4, 1 000 Nm3/h, fumees 40 °C, O2 3 %) :
        #   gain publie 2 437,7 kJ/kg (apres conversion Nm3 -> kg reelle)
        #   gain exact  2 378,9 kJ/kg
        #   ecart       +58,8 kJ/kg = +18,25 kW = +0,18 pt de rendement PCI
        # L'audit annoncait -15,1 kW : le SIGNE est inverse, la mesure fait foi.
        #
        # Non corrige volontairement : la valeur publiee est celle que les
        # classeurs de reference reproduisent, et la changer modifierait tous
        # les cas publies sans arbitrage. Voir item C15 du fichier de loop.
        return latent + sensible, kg_condensed

    @staticmethod
    def _coolprop_props(species, T_K, T_ref_K, P):
        """Enthalpy (J/kg) and Cp (J/kg/K) from CoolProp for a pure gas."""
        cp_name = HumidGasMixturePort._CP[species]
        try:
            h = PropsSI('H', 'T', T_K, 'P', P, cp_name) - PropsSI('H', 'T', T_ref_K, 'P', P, cp_name)
            cp = PropsSI('C', 'T', T_K, 'P', P, cp_name)
            return h, cp
        except Exception:
            # Fallback Cp
            fallback = {'CO2': 900, 'N2': 1040, 'O2': 920, 'Ar': 520}
            cp_fb = fallback.get(species, 1000)
            return cp_fb * (T_K - T_ref_K), cp_fb

    @staticmethod
    def _h2o_vapor_props(T_K, T_ref_K):
        """Sensible enthalpy (J/kg) and Cp (J/kg/K) of steam (vapor-vapor)."""
        try:
            P_low = 1000  # 1 kPa — well below saturation to stay vapor
            h = PropsSI('H', 'T', T_K, 'P', P_low, 'Water') - PropsSI('H', 'T', max(T_ref_K, 273.16), 'P', P_low, 'Water')
            cp = PropsSI('C', 'T', T_K, 'P', P_low, 'Water')
            return h, cp
        except Exception:
            return 1860.0 * (T_K - T_ref_K), 1860.0

    def _build_df(self):
        rows = [
            ('Fluid', self.fluid),
            ('F (kg/s)', round(self.F, 3) if self.F else 'N/A'),
            ('F (Nm3/h)', round(self.F_Nm3h, 1) if self.F_Nm3h else 'N/A'),
            ('T (C)', round(self.T - 273.15, 1)),
            ('P (Pa)', round(self.P, 0)),
            ('h (J/kg, ref 25C)', round(self.h, 1) if self.h else 'N/A'),
            ('Cp (J/kg/K)', round(self.cp, 1) if self.cp else 'N/A'),
            ('rho (kg/Nm3)', round(self.rho_Nm3, 4) if self.rho_Nm3 else 'N/A'),
            ('T_condensation (C)', round(self.T_condensation, 1) if self.T_condensation else 'N/A'),
        ]
        for sp, xv in self.composition.items():
            rows.append((f'{sp} (vol)', round(float(xv), 4)))
        self.df = pd.DataFrame(rows, columns=['Parameter', 'Value']).set_index('Parameter')


class NG_Boiler_Efficiency:
    """
    EN12952-15 / EN12953-11 indirect method boiler efficiency calculator.
    Computes heat losses (flue gas sensible, CO, radiation, condensation)
    and derives LHV/HHV efficiencies for natural gas boilers.
    Uses CoolProp for precise gas enthalpies when available.

    Source : classeur de calcul « Natural gas boiler efficiency EN1295X -
    rev20190717 » (registre `en12952_15_boiler_excel_ng_2019`), equations reprises de
    BOILER_HMB ; proprietes CoolProp (HumidGasMixturePort), Air_Pv_sat, IF97.

    VALIDATION (09/12/2026, VA73) -- statut PARTIEL : regles des normes,
    aucun exemple chiffre publie (les deux normes n'en donnent pas).
    * Pertes par rayonnement relues sur les normes (registre ``en12953_11``,
      ``en_12952_15``) : NF EN 12953-11:2003 eq. (8.5-4) p. 20,
      Q_RC = C Q_E^0,6, C = 0,0072 fioul et gaz naturel ; NF EN 12952-15:2003
      eq. (8.3-42) p. 40, Q_RC = C Q_N^0,7, C = 0,0113 fioul et gaz naturel.
      ``RADIATION_LAW`` les reprend a l'identique.
    * Ecart declare : Q_E nominale (tubes de fumees) et Q_N utile maximale
      (tubes d'eau) sont remplacees par ``design_useful_heat_kW``.
    * Le bilan complet reste confronte au seul classeur interne
      (test_NG_Boiler_Efficiency_EN1295X.py).
    Test : test/Combustion/test_ng_boiler_rayonnement_normes_en1295x.py.

    VALIDATION du bilan des fumées sur le PCS (25/12/2026, VB179 ;
    test/Reference/test_vb179_pertes_fumees_jayamaha.py), calculé / publié :
    * L. Jayamaha, *Energy-Efficient Building Systems* (McGraw-Hill, 2007 ;
      ``jayamaha_2007``), Example 3.1 p. 82 : chaudière de 1 471 kW à 75 %
      d'allure, fumées à 200 °C, CO2 de 5 %, chaufferie à 35 °C : pertes
      par les fumées 22,23 / 22,2 % du PCS, rendement 77,13 / 77,1 % ; parois
      (EN 12953-11) 0,63 / 0,7 % (Table 3.1 du constructeur).
    * Même ouvrage, Table A.1 p. 275 (Cleaver Brooks, gaz naturel), lignes 5 %
      et 10 % de CO2, écarts de 200 à 300 °F : 12 cellules. ÉCART CONNU : la
      classe est de 0,03 à 0,34 point au-dessus de la table (moyenne + 0,18) ;
      pentes retrouvées (0,0421 / 0,042 et 0,0235 / 0,024 % par °F).
    Hypothèses du test : méthane pur, air sec, air et gaz à ``T_ref`` = 35 °C,
    excès d'air fixé par le seul CO2 (``O2_measured=None``), ``fire_tube``.

    ANALYSE DES FUMEES, en option (24/12/2026 ; formules, sources et cas publies : ``FlueGasAnalysis``) :
    * ``CO2_measured`` controle l'O2 ; seul (``O2_measured=None``), il fixe l'exces d'air ;
    * ``siegert_fuel`` : pertes par les fumees et rendement de Siegert, a cote du bilan complet ;
    * ``CO_in_excess_air`` : O2 corrige du CO, qui peut encore bruler ;
    * ``excess_air_entered_pct`` : exces d'air releve par ailleurs (debits d'air et de gaz), compare au CO2.
    ``message`` signale les mesures qui se contredisent. Le bilan suppose toujours une combustion complete.

    ``efficiency_LHV`` divise par le PCI PLUS la chaleur de l'air et du gaz : prechauffer l'air n'y apparait pas.
    ``efficiency_fuel_LHV`` divise par le PCI du gaz seul : air de 10 a 30 degC, +0,8 point. Les credits
    thermiques eventuels y sont comptes dans la chaleur utile.
    """

    # Interface déclarée (22/12/2026, descriptive : aucune incidence sur le calcul). Sans port d'eau raccordé, le
    # rendement se calcule seul (débit de gaz donné, sinon 1 Nm3/h unitaire) ; raccordé, avec ``To``, le débit
    # de gaz est recalé sur la chaleur demandée côté eau (ng_flow_Nm3h vide).
    INTERFACE = {
        'titre': 'Rendement d’une chaudière gaz naturel (EN 12952-15 / EN 12953-11)',
        'entrees': ['Inlet'], 'sorties': ['Outlet'],
        'exemple_entrees': [{'fluide': 'water', 'debit_kg_s': 10.0, 't_c': 70.0, 'p_bar': 5.0}],
        'constructeur': {'gas_composition': {'CH4': 0.9489, 'C2H6': 0.01235, 'C3H8': 0.00935, 'n-C4H10': 0.00614,
                                             'i-C5H12': 0.00162, 'n-C6H14': 0.00056, 'N2': 0.00839,
                                             'CO2': 0.01269}},
        'parametres': [
            {'k': 'gas_composition', 'l': 'Composition du gaz (fractions molaires)', 'u': '', 'defaut': None},
            {'k': 'ng_flow_Nm3h', 'l': 'Débit de gaz (vide : recalé sur la demande côté eau, sinon 1 Nm3/h)',
             'u': 'Nm3/h', 'defaut': None},
            {'k': 'To', 'l': 'Température de sortie d’eau (vide : côté eau non calculé)', 'u': '°C',
             'defaut': 90.0},
            {'k': 'flue_gas_temperature_C', 'l': 'Température des fumées', 'u': '°C', 'defaut': 180.0},
            {'k': 'O2_measured', 'l': 'O2 mesuré dans les fumées', 'u': '', 'defaut': 0.035},
            {'k': 'CO_ppm', 'l': 'CO des fumées', 'u': 'ppm', 'defaut': 0.0},
            {'k': 'ng_temperature_C', 'l': 'Température du gaz', 'u': '°C', 'defaut': 25.0},
            {'k': 'ambient_temperature_C', 'l': 'Température ambiante', 'u': '°C', 'defaut': 25.0},
            {'k': 'ambient_RH', 'l': 'Humidité relative ambiante', 'u': '', 'defaut': 0.5},
            {'k': 'air_temperature_C', 'l': 'Température de l’air comburant (vide : ambiante)', 'u': '°C',
             'defaut': None},
            {'k': 'design_useful_heat_kW', 'l': 'Puissance utile nominale (pertes par rayonnement)', 'u': 'kW',
             'defaut': 1000.0},
            {'k': 'CO2_measured', 'l': 'CO2 mesuré dans les fumées sèches (vide : non mesuré)', 'u': '', 'defaut': None},
            {'k': 'CO2_tolerance', 'l': 'Écart de CO2 signalé (fraction ; seuil au choix)', 'u': '', 'defaut': 0.005},
            {'k': 'excess_air_entered_pct', 'l': 'Excès d’air relevé par ailleurs, à contrôler', 'u': '%',
             'defaut': None},
            {'k': 'siegert_coefficient', 'l': 'Coefficient de Siegert saisi', 'u': '', 'defaut': None},
        ],
        'choix': [
            {'k': 'boiler_type', 'l': 'Type de chaudière', 'options': ['water_tube', 'fire_tube'],
             'defaut': 'water_tube'},
            {'k': 'O2_basis', 'l': 'Base de la mesure d’O2', 'options': ['dry', 'wet'], 'defaut': 'dry'},
            {'k': 'siegert_fuel', 'l': 'Pertes de Siegert', 'options': [
                'Aucun', 'Gaz naturel à haut pouvoir calorifique', 'Gaz naturel à bas pouvoir calorifique',
                'Coefficient saisi'], 'defaut': 'Aucun'},
            {'k': 'CO_in_excess_air', 'l': 'Excès d’air tenant compte du CO', 'options': [False, True], 'defaut': False},
        ],
        'resultats': [
            {'k': 'ng_flow', 'l': 'Débit de gaz retenu', 'u': 'Nm3/h'},
            {'k': 'Qth', 'l': 'Chaleur demandée côté eau', 'u': 'kW'},
            {'k': 'efficiency_LHV', 'l': 'Rendement sur PCI', 'u': '-'},
            {'k': 'efficiency_HHV', 'l': 'Rendement sur PCS', 'u': '-'},
            {'k': 'efficiency_LHV_hors_condensation', 'l': 'Rendement sur PCI hors condensation', 'u': '-'},
            {'k': 'Q_ng_LHV', 'l': 'Puissance du gaz sur PCI', 'u': 'kW'},
            {'k': 'Q_ng_HHV', 'l': 'Puissance du gaz sur PCS', 'u': 'kW'},
            {'k': 'useful_heat_LHV', 'l': 'Chaleur utile', 'u': 'kW'},
            {'k': 'flue_gas_loss', 'l': 'Pertes par les fumées (PCI)', 'u': 'kW'},
            {'k': 'radiation_loss', 'l': 'Pertes par rayonnement', 'u': 'kW'},
            {'k': 'CO_loss', 'l': 'Pertes par imbrûlés (CO)', 'u': 'kW'},
            {'k': 'total_losses_LHV', 'l': 'Pertes totales (PCI)', 'u': 'kW'},
            {'k': 'excess_air_pct', 'l': 'Excès d’air', 'u': '%'},
            {'k': 'fg_flow_Nm3h', 'l': 'Débit de fumées humides', 'u': 'Nm3/h'},
            {'k': 'T_condensation', 'l': 'Point de rosée des fumées', 'u': '°C'},
            {'k': 'condensate_kg_h', 'l': 'Condensats des fumées', 'u': 'kg/h'},
            {'k': 'LHV_kWh_Nm3', 'l': 'PCI du gaz', 'u': 'kWh/Nm3'},
            {'k': 'efficiency_fuel_LHV', 'l': 'Rendement sur le PCI du combustible seul', 'u': '-'},
            {'k': 'efficiency_fuel_HHV', 'l': 'Rendement sur le PCS du combustible seul', 'u': '-'},
            {'k': 'CO2_dry_pct', 'l': 'CO2 des fumées sèches, calculé', 'u': '%'},
            {'k': 'CO2_max_pct', 'l': 'CO2 maximal du combustible', 'u': '%'},
            {'k': 'excess_air_from_CO2_pct', 'l': 'Excès d’air d’après le CO2 mesuré', 'u': '%'},
            {'k': 'siegert_c', 'l': 'Coefficient de Siegert retenu', 'u': ''},
            {'k': 'siegert_loss_pct', 'l': 'Pertes par les fumées selon Siegert', 'u': '% du PCI'},
            {'k': 'siegert_efficiency_pct', 'l': 'Rendement de combustion selon Siegert', 'u': '%'},
            {'k': 'message', 'l': 'À retenir', 'u': ''},
        ],
    }

    R = 8.314510          # J/mol/K
    VMOL = 22.414e-3      # m3/mol at 0C, 101.325 kPa
    T_NTP = 273.15        # K (Normal Temperature 0C)
    P_NTP = 101.325       # kPa

    # Dry air molar composition
    DRY_AIR = {'CO2': 0.00033, 'O2': 0.20946, 'N2': 0.78102, 'Ar': 0.00919}

    # CoolProp fluid names
    _CP_NAMES = {'CO2': 'CarbonDioxide', 'N2': 'Nitrogen', 'O2': 'Oxygen', 'Ar': 'Argon'}

    # Fallback Cp in kJ/Nm3/K (if CoolProp unavailable)
    FG_CP_FALLBACK = {'CO2': 1.7, 'H2O': 1.5, 'N2': 1.3, 'O2': 1.3, 'Ar': 0.93}

    # Radiation loss constants (Data!K5) et loi C * Q^n, Q en MW (Data!K7)
    RADIATION_CONSTANT = {'water_tube': 0.0113, 'fire_tube': 0.0072}
    RADIATION_LAW = {'water_tube': (0.0113, 0.7), 'fire_tube': (0.0072, 0.6)}
    # Marge du refus de rendement au PCS : 1e-9 absorbe le bruit flottant d'un
    # cas exactement a 100 %, sans laisser passer un 100,0000001 % reel.
    TOLERANCE_PCS = 1e-9

    # CO net calorific value kJ/Nm3
    NCV_CO = 12633.0

    @staticmethod
    def _enthalpy_Nm3(species, T_K):
        """Enthalpy of gas species at T_K in kJ/Nm3, relative to 0 kJ at 0°C.

        Uses CoolProp if available, otherwise Cp fallback.
        For H2O: uses CoolProp at 1 kPa (superheated vapor) to avoid phase change.
        """
        rho_map = {'CO2': 1.977, 'H2O': 0.8034, 'N2': 1.250, 'O2': 1.429, 'Ar': 1.784}
        rho = rho_map.get(species, 1.3)

        if _HAS_COOLPROP and species != 'H2O':
            cp_name = NG_Boiler_Efficiency._CP_NAMES.get(species)
            if cp_name:
                try:
                    h = PropsSI('H', 'T', T_K, 'P', 101325, cp_name)
                    h0 = PropsSI('H', 'T', 273.15, 'P', 101325, cp_name)
                    return (h - h0) * rho / 1000.0  # J/kg * kg/Nm3 / 1000 -> kJ/Nm3
                except Exception:
                    logging.getLogger(__name__).info("Erreur contournée : enthalpie des fumées : CoolProp refuse, Cp constant utilisé", exc_info=True)

        if _HAS_COOLPROP and species == 'H2O':
            try:
                h = PropsSI('H', 'T', T_K, 'P', 1000, 'Water')
                h0 = PropsSI('H', 'T', 273.16, 'P', 1000, 'Water')
                return (h - h0) * rho / 1000.0
            except Exception:
                logging.getLogger(__name__).info("Erreur contournée : enthalpie de l'eau : CoolProp refuse, Cp constant utilisé", exc_info=True)

        # Fallback: constant Cp
        Cp = NG_Boiler_Efficiency.FG_CP_FALLBACK.get(species, 1.3)
        return Cp * (T_K - 273.15)

    # Latent heat of water vaporization kJ/kg at 25C
    LATENT_HEAT_WATER = 2442.5

    @staticmethod
    def _psat_water_pa(T_C):
        """Water saturation pressure in Pa (Magnus form, valid for HVAC range)."""
        return 610.78 * np.exp(17.2694 * T_C / (T_C + 237.29))

    def _build_cooling_segments(self, fg, step_C=5.0, T_target_C=None):
        """Segmented cooling model with constant Cp per segment + condensation.

        Returns:
            (summary_dict, segments_df)
        where summary_dict contains kW totals for the current self.ng_flow.
        """
        if T_target_C is None:
            T_target_C = self.T_amb

        T_in = float(self.T_fg)
        T_out = float(T_target_C)
        if self.ng_flow is None or self.ng_flow <= 0 or T_in <= T_out:
            empty = pd.DataFrame(
                columns=[
                    'segment', 'T_in_C', 'T_out_C', 'cp_dry_kJ_Nm3K', 'cp_H2O_v_kJ_Nm3K',
                    'cp_eff_kJ_Nm3K', 'H2O_v_in_Nm3_Nm3fuel', 'H2O_v_out_Nm3_Nm3fuel',
                    'H2O_condensed_kg_h', 'Q_sensible_kW', 'Q_latent_kW', 'Q_total_kW'
                ]
            )
            return {
                'Q_sensible_kW': 0.0,
                'Q_latent_kW': 0.0,
                'Q_total_kW': 0.0,
                'T_target_C': T_out,
            }, empty

        fg_dry = sum(v for sp, v in fg.items() if sp != 'H2O')
        h2o_in = fg.get('H2O', 0.0)

        # Segment edges from hot to cold
        edges = [T_in]
        while edges[-1] - step_C > T_out:
            edges.append(edges[-1] - step_C)
        if edges[-1] != T_out:
            edges.append(T_out)

        rows = []
        q_sensible_kW = 0.0
        q_latent_kW = 0.0

        for i in range(len(edges) - 1):
            T_seg_in = edges[i]
            T_seg_out = edges[i + 1]
            dT = T_seg_in - T_seg_out
            if dT <= 0:
                continue

            # Dry-gas Cp in this segment (kJ/Nm3_fuel/K)
            cp_dry_seg = 0.0
            for sp, vol in fg.items():
                if sp == 'H2O' or vol <= 0:
                    continue
                h_in = self._enthalpy_Nm3(sp, T_seg_in + 273.15)
                h_out = self._enthalpy_Nm3(sp, T_seg_out + 273.15)
                cp_sp = (h_in - h_out) / dT
                cp_dry_seg += vol * cp_sp

            # Steam sensible Cp (kJ/Nm3_species/K)
            h_h2o_in = self._enthalpy_Nm3('H2O', T_seg_in + 273.15)
            h_h2o_out = self._enthalpy_Nm3('H2O', T_seg_out + 273.15)
            cp_h2o_seg = (h_h2o_in - h_h2o_out) / dT

            # Vapor that can remain without condensation at each endpoint
            y_sat_in = min(0.999, self._psat_water_pa(T_seg_in) / self.P_atm)
            y_sat_out = min(0.999, self._psat_water_pa(T_seg_out) / self.P_atm)
            h2o_sat_in = y_sat_in / (1.0 - y_sat_in) * fg_dry
            h2o_sat_out = y_sat_out / (1.0 - y_sat_out) * fg_dry

            h2o_v_in = min(h2o_in, h2o_sat_in)
            h2o_v_out = min(h2o_in, h2o_sat_out)
            h2o_v_mid = 0.5 * (h2o_v_in + h2o_v_out)

            # Condensation in this segment
            h2o_cond_Nm3_Nm3fuel = max(0.0, h2o_v_in - h2o_v_out)
            h2o_cond_kg_h = h2o_cond_Nm3_Nm3fuel * 18.015 / 22.414 * self.ng_flow

            q_sens_seg_kW = (cp_dry_seg + h2o_v_mid * cp_h2o_seg) * dT * self.ng_flow / 3600.0
            q_lat_seg_kW = h2o_cond_kg_h * self.LATENT_HEAT_WATER / 3600.0
            q_tot_seg_kW = q_sens_seg_kW + q_lat_seg_kW
            cp_eff_seg = q_tot_seg_kW * 3600.0 / (self.ng_flow * dT) if self.ng_flow > 0 else 0.0

            q_sensible_kW += q_sens_seg_kW
            q_latent_kW += q_lat_seg_kW

            rows.append({
                'segment': i + 1,
                'T_in_C': T_seg_in,
                'T_out_C': T_seg_out,
                'cp_dry_kJ_Nm3K': cp_dry_seg,
                'cp_H2O_v_kJ_Nm3K': cp_h2o_seg,
                'cp_eff_kJ_Nm3K': cp_eff_seg,
                'H2O_v_in_Nm3_Nm3fuel': h2o_v_in,
                'H2O_v_out_Nm3_Nm3fuel': h2o_v_out,
                'H2O_condensed_kg_h': h2o_cond_kg_h,
                'Q_sensible_kW': q_sens_seg_kW,
                'Q_latent_kW': q_lat_seg_kW,
                'Q_total_kW': q_tot_seg_kW,
            })

        segments_df = pd.DataFrame(rows)
        segments_df = self._compress_cooling_segments(
            segments_df,
            cp_rel_tol=self.fg_segment_cp_rel_tol,
            ng_flow=self.ng_flow,
        )
        if self.fg_two_slope_approx:
            segments_df = self._compress_to_two_slopes(
                segments_df,
                ng_flow=self.ng_flow,
            )

        summary = {
            'Q_sensible_kW': q_sensible_kW,
            'Q_latent_kW': q_latent_kW,
            'Q_total_kW': q_sensible_kW + q_latent_kW,
            'T_target_C': T_out,
        }
        return summary, segments_df

    def economiser(self, T_out_C):
        """Chaleur récupérée en refroidissant les fumées de ``T_fg`` à ``T_out_C``.

        Réutilise le refroidissement segmenté du modèle (Cp par segment, eau des
        fumées qui se condense sous le point de rosée) : mêmes hypothèses que
        ``flue_gas_*_to_ambient_kW``, mais jusqu'à une température de sortie
        LIBRE — celle d'un économiseur, pas l'ambiante. À appeler après
        ``calculate()``.

        Rend ``{'T_out_C', 'sensible_kW', 'latent_kW', 'condensate_cooling_kW',
        'total_kW', 'condensate_kg_h', 'T_dew_C'}``. ``latent_kW`` = chaleur latente
        de condensation + refroidissement du condensat jusqu'à ``T_out_C``
        (``condensate_cooling_kW``, déjà inclus). Au-dessus du point de rosée il n'y a pas de condensat et la
        chaleur latente est nulle ; une sortie supérieure à ``T_fg`` ne récupère
        rien (zéros), sans erreur.

        Le débit de condensat est tiré de l'eau réellement condensée par
        segment, pas déduit de la chaleur latente.

        Contrôle (chaudière 22 MW, gaz Hassi R'Mel, 2 000 Nm3/h, O2 3,5 %, fumées
        180 °C) : sorties 140/80/50 °C → sensible 396/984/1 273 kW, latent
        0/0/815 kW, condensat 1 187 kg/h à 50 °C, rosée 57,2 °C. Écart connu :
        le total à 50 °C est 2 088 kW pour 2 090 relevés au livre (le livre
        additionne des valeurs arrondies, 1 274 + 815).
        """
        fg = getattr(self, '_fg_before_condensation', None)
        if fg is None:
            raise RuntimeError("economiser() : appeler calculate() d'abord")
        T_out = float(T_out_C)
        # Pas fin (1 °C au plus) : à 10 °C le sensible est sous-estimé de 0,7 kW.
        summary, segments = self._build_cooling_segments(
            fg=fg, step_C=min(self.fg_segment_step_C, 1.0), T_target_C=T_out)
        if segments is None or len(segments) == 0:
            condensate = 0.0
        else:
            condensate = float(segments['H2O_condensed_kg_h'].sum())
        latent = float(summary['Q_latent_kW'])
        # Le condensat formé au point de rosée est ensuite refroidi jusqu'à T_out :
        # sa chaleur sensible est comptée avec le latent (convention de
        # `condensation_heat`), cp de l'eau liquide par CoolProp à la T moyenne.
        cooling = 0.0
        T_dew = self.T_condensation
        if condensate > 0.0 and T_dew is not None and T_dew > T_out:
            from CoolProp.CoolProp import PropsSI
            cp = PropsSI('CPMASS', 'T', 273.15 + 0.5 * (T_dew + T_out), 'P', self.P_atm, 'Water')
            cooling = condensate * cp * (T_dew - T_out) / 3.6e6
        return {
            'T_out_C': T_out,
            'sensible_kW': float(summary['Q_sensible_kW']),
            'latent_kW': latent + cooling,
            'condensate_cooling_kW': cooling,
            'total_kW': float(summary['Q_sensible_kW']) + latent + cooling,
            'condensate_kg_h': condensate,
            'T_dew_C': float(T_dew) if T_dew is not None else None,
        }

    @staticmethod
    def _compress_cooling_segments(segments_df, cp_rel_tol=0.08, ng_flow=1.0):
        """Merge consecutive FG segments when Cp change is small.

        Keeps important slope changes by preventing merge when latent state changes
        or when relative Cp variation exceeds cp_rel_tol.
        """
        if segments_df is None or segments_df.empty:
            return segments_df

        cp_rel_tol = max(0.0, float(cp_rel_tol))
        latent_eps = 1e-9

        def _is_condensing(row):
            return abs(float(row['Q_latent_kW'])) > latent_eps

        def _can_merge(acc, row):
            if _is_condensing(acc) != _is_condensing(row):
                return False
            cp_a = float(acc['cp_eff_kJ_Nm3K'])
            cp_b = float(row['cp_eff_kJ_Nm3K'])
            denom = max(abs(cp_a), 1e-12)
            rel = abs(cp_b - cp_a) / denom
            return rel <= cp_rel_tol

        def _merge(acc, row):
            t_in = float(acc['T_in_C'])
            t_out = float(row['T_out_C'])
            dt = max(t_in - t_out, 1e-12)
            q_s = float(acc['Q_sensible_kW']) + float(row['Q_sensible_kW'])
            q_l = float(acc['Q_latent_kW']) + float(row['Q_latent_kW'])
            q_t = q_s + q_l
            cp_eff = q_t * 3600.0 / (ng_flow * dt) if ng_flow > 0 else 0.0

            acc['T_out_C'] = t_out
            acc['Q_sensible_kW'] = q_s
            acc['Q_latent_kW'] = q_l
            acc['Q_total_kW'] = q_t
            acc['cp_eff_kJ_Nm3K'] = cp_eff
            acc['H2O_v_out_Nm3_Nm3fuel'] = float(row['H2O_v_out_Nm3_Nm3fuel'])
            acc['H2O_condensed_kg_h'] = float(acc['H2O_condensed_kg_h']) + float(row['H2O_condensed_kg_h'])

            # Keep representative averages for diagnostic Cp columns.
            acc['cp_dry_kJ_Nm3K'] = 0.5 * (float(acc['cp_dry_kJ_Nm3K']) + float(row['cp_dry_kJ_Nm3K']))
            acc['cp_H2O_v_kJ_Nm3K'] = 0.5 * (float(acc['cp_H2O_v_kJ_Nm3K']) + float(row['cp_H2O_v_kJ_Nm3K']))
            return acc

        merged = []
        acc = segments_df.iloc[0].to_dict()

        for i in range(1, len(segments_df)):
            row = segments_df.iloc[i].to_dict()
            if _can_merge(acc, row):
                acc = _merge(acc, row)
            else:
                merged.append(acc)
                acc = row
        merged.append(acc)

        out = pd.DataFrame(merged)
        out = out.reset_index(drop=True)
        out['segment'] = np.arange(1, len(out) + 1)
        return out

    @staticmethod
    def _compress_to_two_slopes(segments_df, ng_flow=1.0):
        """Reduce FG cooling profile to two linear regimes:
        one before condensation onset, one after.
        """
        if segments_df is None or segments_df.empty:
            return segments_df

        df = segments_df.reset_index(drop=True).copy()
        latent_eps = 1e-9
        cond_mask = df['Q_latent_kW'].abs() > latent_eps

        if not cond_mask.any():
            split_idx = len(df)
        else:
            split_idx = int(cond_mask.idxmax())

        groups = []
        if split_idx > 0:
            groups.append(df.iloc[:split_idx].copy())
        if split_idx < len(df):
            groups.append(df.iloc[split_idx:].copy())

        def _aggregate(group):
            t_in = float(group.iloc[0]['T_in_C'])
            t_out = float(group.iloc[-1]['T_out_C'])
            dt = max(t_in - t_out, 1e-12)
            q_s = float(group['Q_sensible_kW'].sum())
            q_l = float(group['Q_latent_kW'].sum())
            q_t = q_s + q_l
            cp_eff = q_t * 3600.0 / (ng_flow * dt) if ng_flow > 0 else 0.0
            return {
                'T_in_C': t_in,
                'T_out_C': t_out,
                'cp_dry_kJ_Nm3K': float(group['cp_dry_kJ_Nm3K'].mean()),
                'cp_H2O_v_kJ_Nm3K': float(group['cp_H2O_v_kJ_Nm3K'].mean()),
                'cp_eff_kJ_Nm3K': cp_eff,
                'H2O_v_in_Nm3_Nm3fuel': float(group.iloc[0]['H2O_v_in_Nm3_Nm3fuel']),
                'H2O_v_out_Nm3_Nm3fuel': float(group.iloc[-1]['H2O_v_out_Nm3_Nm3fuel']),
                'H2O_condensed_kg_h': float(group['H2O_condensed_kg_h'].sum()),
                'Q_sensible_kW': q_s,
                'Q_latent_kW': q_l,
                'Q_total_kW': q_t,
            }

        out_rows = [_aggregate(g) for g in groups if len(g) > 0]
        out = pd.DataFrame(out_rows)
        if out.empty:
            return out
        out['segment'] = np.arange(1, len(out) + 1)
        cols = [
            'segment', 'T_in_C', 'T_out_C', 'cp_dry_kJ_Nm3K', 'cp_H2O_v_kJ_Nm3K',
            'cp_eff_kJ_Nm3K', 'H2O_v_in_Nm3_Nm3fuel', 'H2O_v_out_Nm3_Nm3fuel',
            'H2O_condensed_kg_h', 'Q_sensible_kW', 'Q_latent_kW', 'Q_total_kW'
        ]
        return out[cols]

    def __init__(
        self,
        gas_composition: dict,
        ng_flow_Nm3h: float = None,
        ng_temperature_C: float = 25.0,
        ng_LHV_kWh_Nm3: float = None,
        flue_gas_temperature_C: float = 180.0,
        O2_measured: float = 0.035,
        O2_basis: str = 'dry',
        CO_ppm: float = 0.0,
        ambient_temperature_C: float = 25.0,
        ambient_RH: float = 0.5,
        ambient_pressure_mbar: float = 1013.25,
        air_temperature_C: float = None,
        boiler_type: str = 'water_tube',
        design_useful_heat_kW: float = 1000.0,
        electrical_credit_kW: float = 0.0,
        other_heat_credit_kW: float = 0.0,
        T_ref: float = 25.0,
        fg_segment_step_C: float = 10.0,
        fg_segment_cp_rel_tol: float = 0.08,
        fg_two_slope_approx: bool = True,
        # --- OPTION : pertes de cycle (balayages et arrets) -------------
        # Defauts = regime permanent strictement inchange : rien n'est ajoute
        # tant que pertes_cycle n'est pas demande. `cycles_par_heure = None`
        # laisse le module deduire la frequence ; une valeur, meme 0, fait foi.
        pertes_cycle: bool = False,
        cycles_par_heure: float = None,
        profil_demande: list = None,
        pas_profil_s: float = 60.0,
        regulation_pid: bool = True,
        Kp_pid: float = None,
        Ki_pid: float = None,
        duree_balayage_s: float = None,
        volume_foyer_m3: float = None,
        debit_air_balayage_m3s: float = None,
        tau_refroidissement_s: float = 60.0,
        q1_fraction: float = 0.045,
        qs_fraction: float = 0.015,
        # --- OPTION : analyse des fumees (FlueGasAnalysis) ---------------
        CO2_measured: float = None,
        CO2_tolerance: float = 0.005,
        excess_air_entered_pct: float = None,
        CO_in_excess_air: bool = False,
        siegert_fuel: str = 'Aucun',
        siegert_coefficient: float = None,
    ):
        self.gas_composition = gas_composition
        self.ng_flow = ng_flow_Nm3h
        self.ng_temperature = ng_temperature_C
        self.ng_LHV_kWh_Nm3_input = ng_LHV_kWh_Nm3
        self.T_fg = flue_gas_temperature_C
        self.O2_measured = O2_measured
        self.O2_basis = O2_basis
        self.CO_ppm = CO_ppm
        self.T_amb = ambient_temperature_C
        self.RH = ambient_RH
        self.P_atm = ambient_pressure_mbar * 100.0  # Pa
        self.T_air = air_temperature_C if air_temperature_C is not None else ambient_temperature_C
        self.boiler_type = boiler_type
        self.design_useful_heat_kW = design_useful_heat_kW
        self.electrical_credit = electrical_credit_kW
        self.other_heat_credit = other_heat_credit_kW
        self.T_ref = T_ref
        self.fg_segment_step_C = max(0.5, float(fg_segment_step_C))
        self.fg_segment_cp_rel_tol = max(0.0, float(fg_segment_cp_rel_tol))
        self.fg_two_slope_approx = bool(fg_two_slope_approx)
        # Option pertes de cycle : stockee sans effet tant que non demandee.
        self.pertes_cycle = bool(pertes_cycle)
        self.cycles_par_heure = (None if cycles_par_heure is None
                                 else float(cycles_par_heure))
        # Mode simulation de profil (Tognoli 2018) : profil a pas constant, en
        # FRACTION du nominal. Il n'a d'effet que si `pertes_cycle` est demande
        # ET qu'aucune frequence n'est imposee (une valeur, meme 0, fait foi).
        self.profil_demande = (None if profil_demande is None
                               else [float(x) for x in profil_demande])
        self.pas_profil_s = float(pas_profil_s)
        self.regulation_pid = bool(regulation_pid)
        self.Kp_pid = None if Kp_pid is None else float(Kp_pid)
        self.Ki_pid = None if Ki_pid is None else float(Ki_pid)
        self.duree_balayage_s_opt = duree_balayage_s
        self.volume_foyer_m3 = volume_foyer_m3
        self.debit_air_balayage_m3s = debit_air_balayage_m3s
        self.tau_refroidissement_s = float(tau_refroidissement_s or 60.0)
        self.q1_fraction = float(q1_fraction)
        self.qs_fraction = float(qs_fraction)
        self.pertes_cycle_resume = None
        self.CO2_measured, self.CO2_tolerance = CO2_measured, CO2_tolerance
        self.excess_air_entered_pct = excess_air_entered_pct
        self.CO_in_excess_air = CO_in_excess_air
        self.siegert_fuel, self.siegert_coefficient = siegert_fuel, siegert_coefficient
        for nom in _fumees.RESULTATS:
            setattr(self, nom, None)
        self.df = None

        # Water side (like Simple_HEX)
        self.Inlet = FluidPort()
        self.Inlet.fluid = "water"
        self.Outlet = FluidPort()
        self.Outlet.fluid = "water"
        self.To = None  # Target outlet water temperature (°C)

        # Flue gas outlet port
        self.FG_Outlet = HumidGasMixturePort()

    def calculate(self):
        oublier(self)           # debit de gaz deduit au tour precedent (VB61)
        for nom in _fumees.RESULTATS:
            setattr(self, nom, None)
        try:
            _fumees.controler_saisies(self)
        except ValueError as e:
            refuser(self, 'NG_Boiler_Efficiency : %s' % e, sorties=('Outlet', 'FG_Outlet'), sauf=('ng_flow',))
        # --- 0. Water side: compute Qth needed if To is set ---
        self.Qth = None
        if self.To is not None and self.Inlet.F is not None and self.Inlet.h is not None:
            self.Outlet.P = self.Inlet.P
            self.Outlet.F = self.Inlet.F
            self.Outlet.fluid = self.Inlet.fluid
            self.Outlet.T = self.To + 273.15
            self.Outlet.h = PropsSI('H', 'P', self.Outlet.P, 'T', self.Outlet.T, self.Outlet.fluid)
            self.Outlet.S = PropsSI('S', 'P', self.Outlet.P, 'T', self.Outlet.T, self.Outlet.fluid)
            self.Qth = self.Inlet.F * (self.Outlet.h - self.Inlet.h) / 1000.0  # kW

        # Use ng_flow=1 for efficiency calculation if not provided (unitaire)
        if self.ng_flow is None:
            publier(self, 'ng_flow', 1.0)
            self._auto_flow = True
        else:
            self._auto_flow = False

        # --- 1. NG properties via NG_Heating_Value ---
        somme = sum(self.gas_composition.values())
        if abs(somme - 1.0) > 0.01:
            warnings.warn("NG_Boiler_Efficiency : la composition du gaz fait %g au lieu de 1 ; le PCI et l'air sont calcules "
                          "sur cette somme, resultats a ne pas utiliser." % somme, UserWarning, stacklevel=2)
        comps = [
            NG_Heating_Value.GasComponent(formula, x)
            for formula, x in self.gas_composition.items()
        ]
        ng_props = NG_Heating_Value(comps)
        props_df = ng_props.df

        def get_prop(name, unit):
            row = props_df[(props_df['Property'] == name) & (props_df['Unit'] == unit)]
            return row['Value'].values[0] if not row.empty else None

        LHV_kWh = get_prop('LHV vol', 'kWh/Nm3') if self.ng_LHV_kWh_Nm3_input is None else self.ng_LHV_kWh_Nm3_input
        HHV_kWh = get_prop('HHV vol', 'kWh/Nm3')
        density = get_prop('Density real', 'kg/Nm3')
        Cp_mass = ng_props.Cp_mix()  # J/kg/K

        # --- 2. NG heat power ---
        Cp_kWh_Nm3_K = (Cp_mass * density) / 3.6e6  # J/kg/K * kg/Nm3 -> J/Nm3/K -> kWh/Nm3/K
        sensible_heat = Cp_kWh_Nm3_K * (self.ng_temperature - self.T_ref)
        Q_ng_LHV = (LHV_kWh + sensible_heat) * self.ng_flow  # kW
        Q_ng_HHV = (HHV_kWh + sensible_heat) * self.ng_flow  # kW

        # --- 3. Ambient air moisture (Hyland-Wexler, comme le classeur : Air2_xH2O) ---
        x_H2O_air = self.RH * Air_Pv_sat(self.T_amb) / self.P_atm  # molar fraction

        # --- 4-5. Wet air composition ---
        wet_air = {}
        for species, xi in self.DRY_AIR.items():
            wet_air[species] = xi * (1 - x_H2O_air)
        wet_air['H2O'] = x_H2O_air

        # --- 6. Stoichiometric combustion ---
        stoich_O2 = 0.0    # Nm3 O2 per Nm3 fuel
        stoich_CO2 = 0.0   # Nm3 CO2 produced per Nm3 fuel
        stoich_H2O = 0.0   # Nm3 H2O produced per Nm3 fuel
        stoich_N2_fuel = 0.0

        for formula, x in self.gas_composition.items():
            if formula == 'N2':
                stoich_N2_fuel += x
                continue
            if formula == 'CO2':
                stoich_CO2 += x
                continue
            if formula == 'H2':
                stoich_O2 += x * 0.5
                stoich_H2O += x * 1.0
                continue

            # Parse CnHm
            clean = formula.replace("n-", "").replace("i-", "").replace("neo-", "")
            matches = re.findall(r'([CHON])(\d*)', clean)
            atoms = {elem: int(num) if num else 1 for elem, num in matches}
            n_C = atoms.get('C', 0)
            n_H = atoms.get('H', 0)

            if n_C == 0 and n_H == 0:
                continue

            O2_needed = n_C + n_H / 4.0
            stoich_O2 += x * O2_needed
            stoich_CO2 += x * n_C
            stoich_H2O += x * n_H / 2.0

        # --- 7. Exces d'air depuis l'O2 mesure (classeur, BOILER_HMB F252-F271) ---
        # Air stoechiometrique HUMIDE (Vpa0) et SEC (Va0) ; ea = O2 / (O2air - O2) * Vf0 / Va0
        # sur sec. Avant le 27/10/2026, le modele prenait 20,946 / (20,946 - O2) applique a
        # l'air sec stoechiometrique, sans le rapport Vf0/Va0 : +2 points d'exces d'air.
        Vpa0 = stoich_O2 / wet_air['O2']
        Va0 = Vpa0 * (1 - x_H2O_air)
        V0 = {
            'CO2': wet_air['CO2'] * Vpa0 + stoich_CO2,
            'H2O': x_H2O_air * Vpa0 + stoich_H2O,
            'N2': wet_air['N2'] * Vpa0 + stoich_N2_fuel,
            'Ar': wet_air['Ar'] * Vpa0,
        }
        Vf0 = V0['CO2'] + V0['N2'] + V0['Ar']
        Vpf0 = Vf0 + V0['H2O']
        O2_air = wet_air['O2'] if self.O2_basis == 'wet' else self.DRY_AIR['O2']
        if self.O2_measured is not None and not 0 <= self.O2_measured < O2_air:       # VB49
            refuser(self, "NG_Boiler_Efficiency : O2_measured = %r, fraction entre 0 et %.4f (teneur de "
                    "l'air) attendue ; 0.035 pour 3,5 %%" % (self.O2_measured, O2_air),
                    sorties=('Outlet', 'FG_Outlet'), sauf=('ng_flow',))
        if self.T_fg < self.T_amb:
            warnings.warn("NG_Boiler_Efficiency : fumees a %g degC, plus froides que l'air ambiant (%g degC) ; "
                          "il faut un retour d'eau encore plus froid" % (self.T_fg, self.T_amb), stacklevel=2)
        fumees_seches = _fumees.DryFlueGas(V0['CO2'], Vf0, wet_air['CO2'] * Vpa0, Va0)
        CO = self.CO_ppm * 1e-6
        try:
            if self.O2_measured is None:                 # option : exces d'air par le CO2
                ea = fumees_seches.excess_air(_fumees.CO2_sans_CO(self.CO2_measured, CO) if self.CO_in_excess_air
                                              else self.CO2_measured)
            elif self.O2_basis == 'wet':
                ea = self.O2_measured / (wet_air['O2'] - self.O2_measured) * Vpf0 / Vpa0
            else:
                O2 = _fumees.oxygene_sans_CO(self.O2_measured, CO) if self.CO_in_excess_air else self.O2_measured
                ea = O2 / (self.DRY_AIR['O2'] - O2) * Vf0 / Va0
        except ValueError as e:
            refuser(self, 'NG_Boiler_Efficiency : %s' % e, sorties=('Outlet', 'FG_Outlet'), sauf=('ng_flow',))
        total_air = (1 + ea) * Vpa0  # Nm3 air humide / Nm3 gaz
        excess_air_pct = ea * 100.0

        # --- 8. Flue gas composition (Nm3 per Nm3 fuel), avant condensation ---
        fg = {
            'CO2': V0['CO2'] + ea * wet_air['CO2'] * Vpa0,
            'H2O': V0['H2O'] + ea * x_H2O_air * Vpa0,
            'O2': ea * stoich_O2,
            'N2': V0['N2'] + ea * wet_air['N2'] * Vpa0,
            'Ar': V0['Ar'] + ea * wet_air['Ar'] * Vpa0,
        }
        fg_total = sum(fg.values())
        fg_dry = fg_total - fg['H2O']
        O2_dry_pct = fg['O2'] / fg_dry * 100.0
        x_H2O_fg = fg['H2O'] / fg_total

        # --- 9. Air entrant : chaleur par rapport a T_ref (classeur E54, E57) ---
        # Avant le 27/10/2026 elle n'etait pas comptee dans les entrees.
        M_H2O = HumidGasMixturePort.molar_mass_g_mol('H2O')
        VMOL = HumidGasMixturePort.VMOL_L
        air_LHV_Nm3 = HumidGasMixturePort.mixture_enthalpy_kWh_Nm3(
            wet_air, self.T_air, self.T_ref, P=self.P_atm) * total_air       # kW par Nm3/h de gaz
        air_HHV_Nm3 = air_LHV_Nm3 + x_H2O_air * total_air * M_H2O / VMOL * self.LATENT_HEAT_WATER / 3600.0

        # --- 10-11. Condensation (IF97 et Hyland-Wexler, comme le classeur E89-E130) ---
        T_condensation = PropsSI('T', 'P', x_H2O_fg * self.P_atm, 'Q', 1, 'IF97::Water') - 273.15
        if self.T_fg < T_condensation:
            x_after = Air_Pv_sat(self.T_fg) / self.P_atm
            H2O_remaining_vapor = fg_dry * x_after / (1 - x_after)
        else:
            H2O_remaining_vapor = fg['H2O']
        H2O_condensed = fg['H2O'] - H2O_remaining_vapor           # Nm3 / Nm3 gaz
        cond_kg_Nm3 = H2O_condensed * M_H2O / VMOL                 # kg / Nm3 gaz
        vapor_kg_Nm3 = H2O_remaining_vapor * M_H2O / VMOL
        if cond_kg_Nm3 > 0:
            Tc_K, Tfg_K = T_condensation + 273.15, self.T_fg + 273.15

            def h_liq(T_K):
                return PropsSI('H', 'P', self.P_atm, 'T', T_K, 'IF97::Water')

            latent = PropsSI('H', 'T', Tc_K, 'Q', 1, 'IF97::Water') - PropsSI('H', 'T', Tc_K, 'Q', 0, 'IF97::Water')
            recovery_Nm3 = cond_kg_Nm3 * (latent + h_liq(Tc_K) - h_liq(Tfg_K)) / 1000.0 / 3600.0
            condensate_Nm3 = cond_kg_Nm3 * (h_liq(Tfg_K) - h_liq(self.T_ref + 273.15)) / 1000.0 / 3600.0
        else:
            recovery_Nm3 = condensate_Nm3 = 0.0

        # Pertes fumees : fumees APRES condensation (classeur E112), CoolProp par constituant
        fg_after = {sp: v for sp, v in fg.items() if sp != 'H2O'}
        fg_after['H2O'] = H2O_remaining_vapor
        fg_loss_Nm3 = HumidGasMixturePort.mixture_enthalpy_kWh_Nm3(fg_after, self.T_fg, self.T_ref, P=self.P_atm)
        latent_vapor_Nm3 = vapor_kg_Nm3 * self.LATENT_HEAT_WATER / 3600.0
        CO_loss_Nm3 = self.CO_ppm * 1e-6 * fg_dry * self.NCV_CO / 3600.0

        # Radiation loss : C * Q^n, Q en MW (classeur Data!K7) -- n = 0,7 tubes d'eau
        # (EN 12952-15), 0,6 tubes de fumees (EN 12953-11).
        if self.boiler_type not in self.RADIATION_LAW:
            raise ValueError(f"boiler_type inconnu : {self.boiler_type!r} (choix : {sorted(self.RADIATION_LAW)})")
        k_rad, n_rad = self.RADIATION_LAW[self.boiler_type]
        radiation_loss = k_rad * (self.design_useful_heat_kW / 1000.0) ** n_rad * 1000.0  # kW

        # --- 12-14. Bilan, debit sur la demande eau, rendements ---
        heat_credits = self.electrical_credit + self.other_heat_credit
        # EN 12953-11 § 8.4.3 (lu sur le texte le 2026-12-05) : en TUBES DE
        # FUMEE, « les credits thermiques ... doivent etre negliges ». En tubes
        # d'eau, EN 12952-15 § 8.3.2.3 les ADMET.
        if heat_credits and self.boiler_type == 'fire_tube':
            from ThermodynamicCycles.Combustion.CyclingLosses import (
                CreditThermiqueHorsNormeWarning)
            warnings.warn(
                "credits thermiques (%.1f kW) sur une chaudiere a tubes de "
                "fumee : EN 12953-11 § 8.4.3 demande de les NEGLIGER. Le "
                "rendement publie les inclut donc, et n'est pas au sens de "
                "cette norme (EN 12952-15, tubes d'eau, les admet)."
                % heat_credits, CreditThermiqueHorsNormeWarning, stacklevel=2)
        fuel_LHV_Nm3 = LHV_kWh + sensible_heat
        fuel_HHV_Nm3 = HHV_kWh + sensible_heat
        # Chaleur utile par Nm3/h, hors rayonnement et credits (lineaire en debit)
        useful_LHV_Nm3 = (fuel_LHV_Nm3 + air_LHV_Nm3 - fg_loss_Nm3 - CO_loss_Nm3
                          - condensate_Nm3 + recovery_Nm3)
        if self._auto_flow and self.Qth is not None and LHV_kWh > 0:
            if useful_LHV_Nm3 <= 0:
                raise ValueError("Le bilan chaudière ne permet pas de fournir de chaleur utile")
            publier(self, 'ng_flow',
                    max(0.0, (self.Qth - heat_credits + radiation_loss) / useful_LHV_Nm3))
        flow = self.ng_flow

        Q_ng_LHV = fuel_LHV_Nm3 * flow
        Q_ng_HHV = fuel_HHV_Nm3 * flow
        Q_air_LHV = air_LHV_Nm3 * flow
        Q_air_HHV = air_HHV_Nm3 * flow
        fg_flow = fg_total * flow
        fg_flow_dry = fg_dry * flow
        flue_gas_loss = fg_loss_Nm3 * flow
        latent_vapor = latent_vapor_Nm3 * flow
        flue_gas_loss_HHV = flue_gas_loss + latent_vapor
        CO_loss = CO_loss_Nm3 * flow
        condensation_recovery = recovery_Nm3 * flow
        condensate_loss = condensate_Nm3 * flow
        H2O_vapor_kg_h = vapor_kg_Nm3 * flow
        total_losses_LHV = flue_gas_loss + CO_loss + radiation_loss + condensate_loss - condensation_recovery
        total_losses_HHV = flue_gas_loss_HHV + CO_loss + radiation_loss + condensate_loss
        Q_in_LHV = Q_ng_LHV + Q_air_LHV + heat_credits
        Q_in_HHV = Q_ng_HHV + Q_air_HHV + heat_credits
        useful_heat_LHV = Q_in_LHV - total_losses_LHV
        useful_heat_HHV = Q_in_HHV - total_losses_HHV
        efficiency_LHV = useful_heat_LHV / Q_in_LHV if Q_in_LHV > 0 else 0.0
        efficiency_HHV = useful_heat_HHV / Q_in_HHV if Q_in_HHV > 0 else 0.0
        self.Q_air_LHV, self.Q_air_HHV = Q_air_LHV, Q_air_HHV
        self.Q_in_LHV, self.Q_in_HHV = Q_in_LHV, Q_in_HHV
        self.fg_flow_after_condensation_Nm3h = (fg_dry + H2O_remaining_vapor) * flow
        self.condensate_kg_h = cond_kg_Nm3 * flow

        # Fumées avant condensation (Nm3/Nm3 gaz) : réutilisées par `economiser`.
        self._fg_before_condensation = dict(fg)

        # --- 15. Segmented flue-gas cooling down to ambient ---
        cooling_summary, self.flue_gas_cooling_segments = self._build_cooling_segments(
            fg=fg,
            step_C=self.fg_segment_step_C,
            T_target_C=self.T_amb,
        )

        # User-facing cooling table: Power, Ti, To, flow*Cp.
        # Here flow*Cp is expressed as kW/K so that Q_segment = (flow*Cp) * (Ti-To).
        if self.flue_gas_cooling_segments.empty:
            self.flue_gas_cooling_power_table = pd.DataFrame(
                columns=['Puissance (kW)', 'Ti (C)', 'To (C)', 'debit*Cp (kW/K)']
            )
        else:
            cooling_power = self.flue_gas_cooling_segments.copy()
            cooling_power['debit*Cp (kW/K)'] = cooling_power['cp_eff_kJ_Nm3K'] * self.ng_flow / 3600.0
            cooling_power['Puissance (kW)'] = cooling_power['Q_total_kW']
            cooling_power['Ti (C)'] = cooling_power['T_in_C']
            cooling_power['To (C)'] = cooling_power['T_out_C']
            self.flue_gas_cooling_power_table = cooling_power[
                ['Puissance (kW)', 'Ti (C)', 'To (C)', 'debit*Cp (kW/K)']
            ]

        # --- Build output DataFrame ---
        rows = [
            ('--- INPUTS ---', ''),
            ('NG flow (Nm3/h)', round(self.ng_flow, 2)),
            ('LHV (kWh/Nm3)', round(LHV_kWh, 4)),
            ('HHV (kWh/Nm3)', round(HHV_kWh, 4)),
            ('T flue gas (C)', round(self.T_fg, 1)),
            ('O2 dry (%)', round(O2_dry_pct, 2)),
            ('Boiler type', self.boiler_type),
            ('--- COMBUSTION ---', ''),
            ('Air/fuel ratio (Nm3/Nm3)', round(total_air, 3)),
            ('Excess air (%)', round(excess_air_pct, 1)),
            ('Flue gas flow (Nm3/h)', round(fg_flow, 1)),
            ('Condensation T (C)', round(T_condensation, 1)),
            ('--- HEAT BALANCE (LHV) ---', ''),
            ('NG heat input (kW)', round(Q_ng_LHV, 1)),
            ('Flue gas loss (kW)', round(flue_gas_loss, 1)),
            ('CO loss (kW)', round(CO_loss, 2)),
            ('Radiation loss (kW)', round(radiation_loss, 2)),
            ('Condensation recovery (kW)', round(condensation_recovery, 2)),
            ('FG sensible to amb (kW)', round(cooling_summary['Q_sensible_kW'], 2)),
            ('FG latent to amb (kW)', round(cooling_summary['Q_latent_kW'], 2)),
            ('FG total to amb (kW)', round(cooling_summary['Q_total_kW'], 2)),
            ('Total losses (kW)', round(total_losses_LHV, 1)),
            ('Heat credits (kW)', round(heat_credits, 1)),
            ('Useful heat (kW)', round(useful_heat_LHV, 1)),
            ('Efficiency LHV (%)', round(efficiency_LHV * 100, 2)),
            ('--- HEAT BALANCE (HHV) ---', ''),
            ('Efficiency HHV (%)', round(efficiency_HHV * 100, 2)),
        ]

        if self.To is not None:
            rows += [
                ('--- WATER SIDE ---', ''),
                ('Water inlet T (C)', round(PropsSI('T', 'P', self.Inlet.P, 'H', self.Inlet.h, self.Inlet.fluid) - 273.15, 1) if self.Inlet.h else 'N/A'),
                ('Water outlet T (C)', round(self.To, 1)),
                ('Water flow (kg/s)', round(self.Inlet.F, 3) if self.Inlet.F else 'N/A'),
                ('Qth demand (kW)', round(self.Qth, 1) if self.Qth else 'N/A'),
            ]

        # Include full segmented cooling table inside boiler.df (Parameter/Value format)
        rows += [('--- FG COOLING SEGMENTS (to ambient) ---', '')]
        if self.flue_gas_cooling_power_table.empty:
            rows += [('FG cooling segments', 'N/A')]
        else:
            for i, r in self.flue_gas_cooling_power_table.reset_index(drop=True).iterrows():
                seg = i + 1
                rows += [
                    (f'FG seg {seg:02d} Ti (C)', round(float(r['Ti (C)']), 2)),
                    (f'FG seg {seg:02d} To (C)', round(float(r['To (C)']), 2)),
                    (f'FG seg {seg:02d} debit*Cp (kW/K)', round(float(r['debit*Cp (kW/K)']), 4)),
                    (f'FG seg {seg:02d} Puissance (kW)', round(float(r['Puissance (kW)']), 4)),
                ]

        # ---- OPTION : pertes de cycle (balayages et arrets) --------------
        # Bloc purement ADDITIF : tant que `pertes_cycle` est faux (defaut),
        # aucune ligne n'est ajoutee et le regime permanent est inchange.
        if self.pertes_cycle:
            from ThermodynamicCycles.Combustion.CyclingLosses import (
                Object as _Cycle)
            _c = _Cycle()
            # Puissance nominale = ENERGIE D'ENTREE (Q_in_LHV), pas le seul
            # PCI du combustible : c'est le denominateur du rendement etabli
            # (`efficiency_LHV`), donc la seule reference coherente pour une
            # charge relative. Les credit et le rayonnement en font partie.
            _c.puissance_nominale_kW = max(self.Q_in_LHV, 1e-9)
            _c.charge_moyenne_kW = max(useful_heat_LHV, 0.0)
            _c.rendement_etabli = efficiency_LHV if efficiency_LHV > 0 else 0.8
            _c.cycles_par_heure = self.cycles_par_heure
            if _c.cycles_par_heure is None:
                # Mode simulation de profil (Tognoli 2018) : le nombre de cycles
                # se MESURE sur le profil au lieu de se deduire de la moyenne.
                # Sans profil, `calculate()` refuse (aucune frequence connue).
                # La regulation est alors un tout-ou-rien : la premiere allure
                # est le seuil tenable, que le profil doit connaitre.
                _c.type_bruteur = '2_allures'
                _c.p_min_fraction = 0.6
                _c.profil_demande = self.profil_demande
                _c.pas_profil_s = self.pas_profil_s
                _c.regulation_pid = self.regulation_pid
                _c.Kp_pid = self.Kp_pid
                _c.Ki_pid = self.Ki_pid
            if self.duree_balayage_s_opt is not None:
                _c.t_purge_s = self.duree_balayage_s_opt
            _c.volume_foyer_m3 = self.volume_foyer_m3
            _c.debit_air_balayage_m3s = self.debit_air_balayage_m3s
            _c.tau_refroidissement_s = self.tau_refroidissement_s
            _c.q1_fraction = self.q1_fraction
            _c.qs_fraction = self.qs_fraction
            if _c.cycles_par_heure is not None and _c.cycles_par_heure > 0:
                _c.duree_cycle_s = 3600.0 / _c.cycles_par_heure
            _c.calculate()
            _r = _c.df
            _res = {
                'cycles_par_heure': float(_r.loc['cycles / h', 'Pertes de cycle']),
                'cycles_par_jour': float(_r.loc['cycles / jour', 'Pertes de cycle']),
                'duree_balayage_min': float(_r.loc['duree balayage (min)', 'Pertes de cycle']),
                'perte_balayages_kWh_j': float(_r.loc['perte balayages (kWh/j)', 'Pertes de cycle']),
                'perte_refroidissement_kWh_j': float(_r.loc['perte refroidissement (kWh/j)', 'Pertes de cycle']),
                'rendement_corrige': float(_r.loc['rendement corrige (%)', 'Pertes de cycle']) / 100.0,
            }
            self.pertes_cycle_resume = _res
            rows += [
                ('--- CYCLE (option) ---', ''),
                ('Cycles / h', round(_res['cycles_par_heure'], 3)),
                ('Cycles / jour', round(_res['cycles_par_jour'], 1)),
                ('Duree balayage (min)', round(_res['duree_balayage_min'], 1)),
                ('Perte balayages (kWh/j)', round(_res['perte_balayages_kWh_j'], 1)),
                ('Perte refroidissement (kWh/j)',
                 round(_res['perte_refroidissement_kWh_j'], 1)),
                ('Pertes cycle totales (kWh/j)',
                 round(_res['perte_balayages_kWh_j']
                       + _res['perte_refroidissement_kWh_j'], 1)),
                ('Rendement corrige cycle (%)',
                 round(_res['rendement_corrige'] * 100, 2)),
            ]

        self.T_condensation = T_condensation
        rows += _fumees.publier_analyse(self, fumees_seches, ea, CO, self.T_air, useful_heat_LHV, useful_heat_HHV,
                                        LHV_kWh * flow, HHV_kWh * flow)

        self.df = pd.DataFrame(rows, columns=['Parameter', 'Value'])
        self.df = self.df.set_index('Parameter')

        # Store key results as attributes for programmatic access
        self.LHV_kWh_Nm3 = LHV_kWh
        self.HHV_kWh_Nm3 = HHV_kWh
        self.Q_ng_LHV = Q_ng_LHV
        self.Q_ng_HHV = Q_ng_HHV
        self.efficiency_LHV = efficiency_LHV
        self.efficiency_HHV = efficiency_HHV
        self.useful_heat_LHV = useful_heat_LHV
        self.useful_heat_HHV = useful_heat_HHV
        # ---- ECART DECLARE : rendement au PCI > 100 % ---------------------
        # Meme motif que la chaudiere a combustible solide, verifie le
        # 2026-12-05 en lisant les deux classeurs. La condensation est
        # recuperee : `useful = Q_in - (pertes - condensation)`. Alge-
        # briquement, cela l'AJOUTE a la chaleur utile, sans l'ajouter a
        # l'energie d'entree. Des que la condensation depasse les pertes, le
        # rapport depasse 1 -- mesure : 102,4 % a 50 °C, 107,6 % a 35 °C.
        #
        # Le classeur gaz publie la meme chose, et davantage : F169 = 1,0188
        # (rendement PCI), F172 = 1,0365. Il publie aussi, correctement,
        # F171 = 0,9824, le rendement HORS condensation -- et son rendement
        # au PCS H169 = 0,9143, qui reste sous 1.
        #
        # On ne change pas le bilan (il reproduit la source) ; on publie le
        # rendement hors condensation a cote.
        #
        # NOTE (corrigee le 2026-12-05 apres remarque de Zoheir) : un rendement
        # au PCI superieur a 100 % n'est PAS une anomalie -- le PCI ignore la
        # chaleur latente des fumees, que le condenseur recupere. C'est ainsi
        # que se presentent les chaudieres « 109 % PCI ». Le chiffre ne
        # declenche donc plus d'avertissement. Seul le rendement au PCS est
        # borne par le premier principe.
        from ThermodynamicCycles.Combustion.CyclingLosses import (
            RendementPCSImpossibleError)
        self.rendement_inclut_condensation = condensation_recovery > 0.0
        self.efficiency_LHV_hors_condensation = (
            (useful_heat_LHV - condensation_recovery) / Q_in_LHV
            if Q_in_LHV > 0 else 0.0)
        if efficiency_HHV > 1.0 + self.TOLERANCE_PCS:
            raise RendementPCSImpossibleError(
                "rendement au PCS de %.4f %% > 100 %% : la chaleur utile "
                "(%.1f kW) depasse l'energie d'entree au PCS (%.1f kW). Le "
                "PCS contient deja toute la chaleur recuperable du "
                "combustible, condensation comprise. Un rendement au PCI "
                "superieur a 100 %% est, lui, normal pour une chaudiere a "
                "condensation : c'est le PCS qui signale une erreur d'entree."
                % (efficiency_HHV * 100.0, useful_heat_HHV, Q_in_HHV))
        self.excess_air_pct = excess_air_pct
        self.air_fuel_ratio = total_air
        self.fg_flow_Nm3h = fg_flow
        self.fg_flow_dry_Nm3h = fg_flow_dry
        self.T_condensation = T_condensation
        self.condensation_recovery = condensation_recovery
        self.flue_gas_loss = flue_gas_loss
        self.flue_gas_sensible_to_ambient_kW = cooling_summary['Q_sensible_kW']
        self.flue_gas_latent_to_ambient_kW = cooling_summary['Q_latent_kW']
        self.flue_gas_total_to_ambient_kW = cooling_summary['Q_total_kW']
        self.H2O_vapor_kg_h = H2O_vapor_kg_h
        self.latent_vapor_HHV = latent_vapor
        self.flue_gas_loss_HHV = flue_gas_loss_HHV
        self.radiation_loss = radiation_loss
        self.CO_loss = CO_loss
        self.total_losses_LHV = total_losses_LHV
        self.total_losses_HHV = total_losses_HHV
        self.condensate_loss = condensate_loss

        # --- Populate flue gas outlet port ---
        # Fumees a T_fg : composition et debit APRES condensation eventuelle
        fg_after_total = sum(fg_after.values())
        self.FG_Outlet.set_composition({sp: v / fg_after_total for sp, v in fg_after.items()})
        self.FG_Outlet.T = self.T_fg + 273.15
        self.FG_Outlet.P = self.P_atm
        self.FG_Outlet.F_Nm3h = self.fg_flow_after_condensation_Nm3h
        self.FG_Outlet.F = None  # recalculated in calculate_properties
        self.FG_Outlet.calculate_properties(T_ref_C=self.T_ref)

        return self.df

    def plot(self, basis='HHV', ax=None, show=True, rounding_tol_kW=0.05):
        """Plot boiler energy balance (useful heat and losses).

        Parameters
        ----------
        basis : str
            'HHV'/'PCS' (default) or 'LHV'/'PCI'.
        ax : matplotlib.axes.Axes, optional
            Existing axis to draw on. If None, a new figure is created.
        show : bool
            If True, calls plt.show().
        rounding_tol_kW : float
            Tolerance below which the closure gap is treated as numerical rounding
            and displayed as 0.0 kW.

        Returns
        -------
        (fig, ax)
            Matplotlib figure and axis.
        """
        if self.df is None:
            self.calculate()

        try:
            import matplotlib.pyplot as plt
        except ImportError as exc:
            raise ImportError("matplotlib est requis pour boiler.plot(). Installez-le avec: pip install matplotlib") from exc

        basis_u = str(basis).upper()
        basis_map = {'PCS': 'HHV', 'PCI': 'LHV'}
        basis_u = basis_map.get(basis_u, basis_u)
        if basis_u not in ('LHV', 'HHV'):
            raise ValueError("basis must be 'HHV'/'PCS' or 'LHV'/'PCI'")

        if basis_u == 'LHV':
            # Entree = gaz + air + credits (classeur E161), comme le rendement
            q_fuel = getattr(self, 'Q_in_LHV', self.Q_ng_LHV)
            useful = max(0.0, self.useful_heat_LHV)
            flue_loss = max(0.0, self.flue_gas_loss)
            # LHV: split flue loss using ambient-cooling latent/sensible ratio (visual decomposition).
            q_fg_tot_amb = max(0.0, getattr(self, 'flue_gas_total_to_ambient_kW', 0.0))
            q_fg_lat_amb = max(0.0, getattr(self, 'flue_gas_latent_to_ambient_kW', 0.0))
            lat_ratio = (q_fg_lat_amb / q_fg_tot_amb) if q_fg_tot_amb > 0 else 0.0
            flue_latent = flue_loss * lat_ratio
            flue_sensible = flue_loss - flue_latent
            co_loss = max(0.0, self.CO_loss)
            wall_loss = max(0.0, self.radiation_loss)
            cond_rec = max(0.0, self.condensation_recovery)
            cond_loss = max(0.0, getattr(self, 'condensate_loss', 0.0))
            closure_gap_raw = q_fuel - (useful + flue_sensible + flue_latent + co_loss + wall_loss + cond_loss - cond_rec)
            tol_kW = max(float(rounding_tol_kW), 1e-6 * max(1.0, abs(q_fuel)))
            closure_gap = 0.0 if abs(closure_gap_raw) <= tol_kW else closure_gap_raw
            labels = [
                'Chaleur utile',
                'Perte fumee sensible',
                'Perte fumee latente',
                'Perte CO',
                'Perte paroi',
                'Perte condensat',
                'Recuperation condensation',
                'Ecart fermeture',
            ]
            values = [
                useful,
                flue_sensible,
                flue_latent,
                co_loss,
                wall_loss,
                cond_loss,
                -cond_rec,
                closure_gap,
            ]
            q_in = q_fuel
        else:
            # PCS/HHV view: bars are forced to close exactly to GN_PCS consumed.
            q_fuel = getattr(self, 'Q_in_HHV', self.Q_ng_HHV)
            useful = max(0.0, self.useful_heat_HHV)
            flue_vapor_loss = max(0.0, getattr(self, 'flue_gas_loss_HHV', self.flue_gas_loss))
            # HHV: exact decomposition with latent vapor term already computed by model.
            flue_latent = max(0.0, getattr(self, 'latent_vapor_HHV', 0.0))
            flue_latent = min(flue_latent, flue_vapor_loss)
            flue_sensible = flue_vapor_loss - flue_latent
            co_loss = max(0.0, self.CO_loss)
            wall_loss = max(0.0, self.radiation_loss)
            cond_loss = max(0.0, getattr(self, 'condensate_loss', 0.0))
            closure_gap_raw = q_fuel - (useful + flue_sensible + flue_latent + co_loss + wall_loss + cond_loss)
            tol_kW = max(float(rounding_tol_kW), 1e-6 * max(1.0, abs(q_fuel)))
            closure_gap = 0.0 if abs(closure_gap_raw) <= tol_kW else closure_gap_raw
            labels = [
                'Chaleur utile',
                'Perte fumee sensible',
                'Perte fumee latente',
                'Perte CO',
                'Perte paroi',
                'Perte condensat',
                'Ecart fermeture',
            ]
            values = [
                useful,
                flue_sensible,
                flue_latent,
                co_loss,
                wall_loss,
                cond_loss,
                closure_gap,
            ]
            q_in = q_fuel

        # Clean tiny residual values
        values = [0.0 if abs(v) < 1e-9 else v for v in values]

        created_fig = False
        if ax is None:
            fig, ax = plt.subplots(figsize=(11, 6))
            created_fig = True
        else:
            fig = ax.figure

        # Waterfall (barres decalees): input -> pertes/recuperation -> utile modele
        input_label = f'GN {"PCS" if basis_u == "HHV" else "PCI"}'
        term_labels = labels
        term_values = values
        effects = [-v for v in term_values]

        categories = [input_label] + term_labels + ['Chaleur utile modele']
        x = np.arange(len(categories))

        # First bar: fuel input
        bottoms = [0.0]
        heights = [max(0.0, q_in)]
        colors = ['#264653']

        running = q_in
        running_after_terms = q_in
        for eff in effects:
            next_running = running + eff
            bottoms.append(min(running, next_running))
            heights.append(abs(eff))
            colors.append('#e76f51' if eff < 0 else '#2a9d8f')
            running = next_running
            running_after_terms = running

        # Final bar: useful heat from model (absolute reference)
        bottoms.append(0.0)
        heights.append(max(0.0, useful))
        colors.append('#1d3557')

        bars = ax.bar(x, heights, bottom=bottoms, color=colors, edgecolor='black', linewidth=0.6)

        ax.set_xticks(x)
        ax.set_xticklabels(categories, rotation=20, ha='right')
        ax.set_ylabel('Puissance (kW)')
        ax.set_title(f'Bilan energetique chaudiere gaz naturel ({basis_u}) - Barres cumulees decalees')
        ax.grid(axis='y', linestyle='--', alpha=0.35)

        # Connector lines to emphasize the cumulative offset logic
        connector_x = x[1:-1]
        for i, xi in enumerate(connector_x, start=1):
            y_ref = bottoms[i] + heights[i] if effects[i - 1] >= 0 else bottoms[i]
            if i < len(connector_x):
                ax.plot([xi + 0.38, xi + 0.62], [y_ref, y_ref], color='#6c757d', linewidth=1.0)

        y_span = max(1.0, max(bottoms[i] + heights[i] for i in range(len(bottoms))))
        for i, b in enumerate(bars):
            h = heights[i]
            if h <= 0:
                continue
            y_txt = bottoms[i] + h + 0.01 * y_span
            signed_val = q_in if i == 0 else (useful if i == len(bars) - 1 else effects[i - 1])
            ax.text(b.get_x() + b.get_width() / 2, y_txt, f'{signed_val:+.1f}', ha='center', va='bottom', fontsize=9)

        if q_in > 0:
            eta = (useful / q_in) * 100.0
            gap_visu = running_after_terms - useful
            ax.text(
                0.99,
                0.02,
                f'GN {"PCS" if basis_u == "HHV" else "PCI"}: {q_in:.1f} kW\\n'
                f'Cumul apres termes: {running_after_terms:.1f} kW\\n'
                f'Utile modele: {useful:.1f} kW\\n'
                f'Ecart cumul-utile: {gap_visu:.2f} kW\\n'
                f'Rendement utile: {eta:.2f}%',
                transform=ax.transAxes,
                ha='right',
                va='bottom',
                bbox=dict(boxstyle='round,pad=0.3', facecolor='white', alpha=0.85, edgecolor='#999999'),
            )

        if created_fig:
            fig.tight_layout()
        if show:
            plt.show()
        return fig, ax


# Compatibilité ascendante : ancien nom métier gardé comme alias.
FlueGasPort = HumidGasMixturePort
