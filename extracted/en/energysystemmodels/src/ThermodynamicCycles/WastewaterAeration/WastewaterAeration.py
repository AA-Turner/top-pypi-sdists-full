# -*- coding: utf-8 -*-
"""Aération biologique d'une station d'épuration à boues activées.

Chaîne de calcul : besoin en oxygène du bassin -> débit d'air soufflé par les
diffuseurs -> pression de refoulement -> puissance du surpresseur.

1. Besoin en O2 (kgO2/j), trois termes :
       O2_dbo         = a' x charge DBO5                     (synthèse / oxydation)
       O2_endogene    = b' x masse de boues (MVS)            (respiration endogène)
                        MVS = charge DBO5 / Cm
       O2_nitrification = nu x N nitrifié,  N nitrifié = taux x charge NTK
   nu = 2 M(O2) / M(N) = 4,569 kgO2/kgN : stœchiométrie de NH3 + 2 O2 -> NO3-
   (Templeton & Butler 2011, ch.6 §6.1 p.61), masses molaires de CoolProp.
2. Rendement de transfert en conditions de service :
       OTE = SOTE_par_m x profondeur x alpha
   puis air = O2 / (OTE x w_O2), w_O2 = fraction massique d'O2 dans l'air sec,
   déduite de la composition d'ASHRAE Fundamentals 2021 ch.1 p.1.1
   (O2 20,9476 % en volume, masse molaire de l'air sec 28,966).
3. Refoulement : P_atm + rho_eau(T) g x profondeur + pertes des diffuseurs,
   rho_eau par CoolProp, g = pesanteur normale (`scipy.constants.g`).
4. Compression : `ThermodynamicCycles.Compressor` (rendement isentropique,
   propriétés CoolProp de l'air), non réimplémentée ici.

CE QUI N'EST PAS CITÉ — DONC EST UNE ENTRÉE, SANS DÉFAUT
--------------------------------------------------------
Ni Metcalf & Eddy ni le BREF CWW ne sont détenus (vérifié le 23/11/2026). La
charge par équivalent-habitant, a', b', Cm, le taux de nitrification, le SOTE
par mètre, alpha et la perte de charge des diffuseurs sont donc **fournis par
l'appelant** ; un attribut laissé à `None` lève `ValueError`.

ÉCARTS ET SIMPLIFICATIONS — DOCUMENTÉS, NON CORRIGÉS
----------------------------------------------------
* Le transfert n'est corrigé que par alpha : ni bêta (salinité), ni déficit
  d'O2 dissous (C*_inf - C) / C*_20, ni correction de température theta^(T-20).
  C'est la forme employée par le cas de contrôle du handbook ; la forme
  AOR/SOR complète demanderait des données non détenues.
* La stœchiométrie 4,569 ignore la synthèse de biomasse nitrifiante (« + cells »
  de l'équation de Templeton) : elle majore légèrement le besoin. La
  dénitrification n'est pas créditée.
* La puissance est celle transmise à l'air (`Compressor.Q_comp`) : rendements du
  moteur et de la transmission non comptés.
* Cas de contrôle du handbook (100 000 EH) : refoulement **1,5427 bar** pour
  1,544 publié — le livre prend rho = 1 000 kg/m³ et g = 9,81 ; ici l'eau est à
  sa masse volumique CoolProp à `T_water_degC`. Effet sur la puissance : 0,1 kW
  sur 245.
"""
import contextlib
import io

from CoolProp.CoolProp import PropsSI
from scipy.constants import g as STANDARD_GRAVITY

#: Composition de l'air sec — ASHRAE Fundamentals 2021 ch.1 p.1.1 (Harrison 1965).
Y_O2_DRY_AIR = 0.209476          # fraction molaire d'O2
M_DRY_AIR_KG_KMOL = 28.966       # masse molaire de l'air sec, kg/kmol

#: Entrées obligatoires (aucune valeur par défaut : voir l'en-tête de module).
REQUIRED = (
    'population_equivalent', 'BOD5_g_per_PE_d', 'TKN_g_per_PE_d',
    'sludge_loading_kgBOD_per_kgMLVSS_d', 'a_prime', 'b_prime',
    'nitrified_fraction', 'SOTE_per_m', 'diffuser_depth_m', 'alpha',
    'diffuser_dp_kPa', 'eta_is', 'T_air_degC', 'T_water_degC',
)


def source_citation():
    """Citations des deux grandeurs physiques employées (import paresseux)."""
    from ThermodynamicCycles.References import cite
    return (
        cite('templeton_butler_2011', chapter='6', section='6.1', page='61',
             note="NH3 + 2 O2 -> NO3- + H+ + cellules : 2 mol O2 / mol N"),
        cite('ashrae_fundamentals_2021', chapter='1', page='1.1',
             note="air sec : O2 20,9476 % vol., M = 28,966 kg/kmol"),
    )


def nitrification_O2_per_N():
    """kgO2 par kgN nitrifié : 2 M(O2) / M(N), masses molaires CoolProp."""
    m_o2 = PropsSI('M', 'Oxygen')
    m_n = PropsSI('M', 'Nitrogen') / 2.0
    return 2.0 * m_o2 / m_n


def oxygen_mass_fraction_dry_air():
    """Fraction massique d'O2 dans l'air sec (ASHRAE ch.1, masse molaire CoolProp de l'O2)."""
    return Y_O2_DRY_AIR * PropsSI('M', 'Oxygen') * 1000.0 / M_DRY_AIR_KG_KMOL


class Object:
    """Aération d'un bassin à boues activées et son surpresseur.

    Entrées (toutes obligatoires sauf mention) :

    * ``population_equivalent`` : EH raccordés ;
    * ``BOD5_g_per_PE_d``, ``TKN_g_per_PE_d`` : charges par EH (g/EH/j) ;
    * ``sludge_loading_kgBOD_per_kgMLVSS_d`` : charge massique Cm ;
    * ``a_prime`` (kgO2/kgDBO5), ``b_prime`` (kgO2/kgMVS/j) ;
    * ``nitrified_fraction`` : part du NTK nitrifiée, dans [0, 1] ;
    * ``SOTE_per_m`` : rendement standard de transfert par mètre d'immersion
      (fraction, p. ex. 0,07) ; ``diffuser_depth_m`` ; ``alpha`` ;
    * ``diffuser_dp_kPa`` : pertes de charge diffuseurs et réseau ;
    * ``eta_is`` : rendement isentropique du surpresseur ;
    * ``T_air_degC`` (aspiration), ``T_water_degC`` (bassin) ;
    * ``P_atm_bar`` : 1,01325 par défaut (atmosphère normale, définition) ;
    * ``operating_hours`` (h/an, facultatif) et
      ``plant_reference_MWh_per_year`` (consommation de la STEP, facultatif).
    """

    INTERFACE = {'titre': 'Aération d’un bassin de boues activées', 'entrees': [], 'sorties': [], 'parametres': [{'k': 'population_equivalent', 'l': 'Équivalents-habitants', 'u': 'EH', 'defaut': 100000}, {'k': 'BOD5_g_per_PE_d', 'l': 'DBO5 par équivalent-habitant', 'u': 'g/EH/j', 'defaut': 60.0}, {'k': 'TKN_g_per_PE_d', 'l': 'NTK par équivalent-habitant', 'u': 'g/EH/j', 'defaut': 12.0}, {'k': 'sludge_loading_kgBOD_per_kgMLVSS_d', 'l': 'Charge massique', 'u': 'kgDBO5/kgMVS/j', 'defaut': 0.1}, {'k': 'a_prime', 'l': 'Coefficient a’', 'u': 'kgO2/kgDBO5', 'defaut': 0.6}, {'k': 'b_prime', 'l': 'Coefficient b’', 'u': 'kgO2/kgMVS/j', 'defaut': 0.08}, {'k': 'nitrified_fraction', 'l': 'Fraction nitrifiée', 'u': '', 'defaut': 0.8}, {'k': 'SOTE_per_m', 'l': 'SOTE par mètre d’immersion', 'u': '1/m', 'defaut': 0.07}, {'k': 'diffuser_depth_m', 'l': 'Profondeur des diffuseurs', 'u': 'm', 'defaut': 5.0}, {'k': 'alpha', 'l': 'Facteur alpha', 'u': '', 'defaut': 0.5}, {'k': 'diffuser_dp_kPa', 'l': 'Perte de charge des diffuseurs', 'u': 'kPa', 'defaut': 4.0}, {'k': 'eta_is', 'l': 'Rendement isentropique du surpresseur', 'u': '', 'defaut': 0.56}, {'k': 'T_air_degC', 'l': 'Température de l’air', 'u': '°C', 'defaut': 20.0}, {'k': 'T_water_degC', 'l': 'Température de l’eau', 'u': '°C', 'defaut': 20.0}, {'k': 'P_atm_bar', 'l': 'Pression atmosphérique', 'u': 'bar', 'defaut': 1.01325}, {'k': 'operating_hours', 'l': 'Heures de fonctionnement', 'u': 'h/an', 'defaut': 8760.0}, {'k': 'plant_reference_MWh_per_year', 'l': 'Consommation de référence de la station', 'u': 'MWh/an', 'defaut': None}], 'choix': [], 'resultats': [{'k': 'O2_total_kg_j', 'l': 'Besoin total en O2', 'u': 'kg/j'}, {'k': 'air_flow_kg_s', 'l': 'Débit d’air', 'u': 'kg/s'}, {'k': 'discharge_pressure_bar', 'l': 'Pression de refoulement', 'u': 'bar'}, {'k': 'T_discharge_degC', 'l': 'Température de refoulement', 'u': '°C'}, {'k': 'blower_power_kW', 'l': 'Puissance du surpresseur', 'u': 'kW'}, {'k': 'annual_MWh', 'l': 'Consommation annuelle', 'u': 'MWh/an'}, {'k': 'share_of_plant_pct', 'l': 'Part de la station', 'u': '%'}]}

    def __init__(self):
        self.Timestamp = None
        for name in REQUIRED:
            setattr(self, name, None)
        self.P_atm_bar = 1.01325
        self.operating_hours = None
        self.plant_reference_MWh_per_year = None

        # --- Sorties ---
        self.BOD5_load_kg_d = None
        self.MLVSS_kg = None
        self.nitrified_N_kg_d = None
        self.O2_per_N = None
        self.O2_dbo_kg_j = None
        self.O2_endogene_kg_j = None
        self.O2_nitrification_kg_j = None
        self.O2_total_kg_j = None
        self.O2_total_kg_h = None
        self.OTE_field = None
        self.O2_mass_fraction_air = None
        self.air_flow_kg_s = None
        self.discharge_pressure_bar = None
        self.T_discharge_degC = None
        self.blower_power_kW = None
        self.annual_MWh = None
        self.share_of_plant_pct = None
        self.compressor = None

    def _check(self):
        missing = [n for n in REQUIRED if getattr(self, n) is None]
        if missing:
            raise ValueError("Aération STEP : entrées non renseignées (aucune valeur "
                             "par défaut, sources non détenues) : " + ", ".join(missing))
        for name in ('population_equivalent', 'BOD5_g_per_PE_d',
                     'sludge_loading_kgBOD_per_kgMLVSS_d', 'SOTE_per_m',
                     'diffuser_depth_m', 'alpha', 'eta_is'):
            if not getattr(self, name) > 0:
                raise ValueError("Aération STEP : %s doit être > 0" % name)
        for name in ('TKN_g_per_PE_d', 'a_prime', 'b_prime', 'diffuser_dp_kPa'):
            if getattr(self, name) < 0:
                raise ValueError("Aération STEP : %s doit être >= 0" % name)
        if not 0.0 <= self.nitrified_fraction <= 1.0:
            raise ValueError("Aération STEP : nitrified_fraction doit être dans [0, 1]")
        if self.eta_is > 1.0:
            raise ValueError("Aération STEP : eta_is doit être <= 1")

    def calculate(self):
        self._check()
        from ThermodynamicCycles.Source import Source
        from ThermodynamicCycles.Compressor import Compressor
        from ThermodynamicCycles.Connect import Fluid_connect

        # 1. Besoin en oxygène (kgO2/j)
        pe = self.population_equivalent
        self.BOD5_load_kg_d = pe * self.BOD5_g_per_PE_d / 1000.0
        self.MLVSS_kg = self.BOD5_load_kg_d / self.sludge_loading_kgBOD_per_kgMLVSS_d
        self.nitrified_N_kg_d = pe * self.TKN_g_per_PE_d / 1000.0 * self.nitrified_fraction
        self.O2_per_N = nitrification_O2_per_N()
        self.O2_dbo_kg_j = self.a_prime * self.BOD5_load_kg_d
        self.O2_endogene_kg_j = self.b_prime * self.MLVSS_kg
        self.O2_nitrification_kg_j = self.O2_per_N * self.nitrified_N_kg_d
        self.O2_total_kg_j = self.O2_dbo_kg_j + self.O2_endogene_kg_j + self.O2_nitrification_kg_j
        self.O2_total_kg_h = self.O2_total_kg_j / 24.0

        # 2. Transfert et débit d'air
        self.OTE_field = self.SOTE_per_m * self.diffuser_depth_m * self.alpha
        if not 0.0 < self.OTE_field < 1.0:
            raise ValueError("Aération STEP : rendement de transfert en service "
                             "SOTE x profondeur x alpha = %.3f hors de ]0, 1[" % self.OTE_field)
        self.O2_mass_fraction_air = oxygen_mass_fraction_dry_air()
        o2_supplied_kg_s = self.O2_total_kg_h / 3600.0 / self.OTE_field
        self.air_flow_kg_s = o2_supplied_kg_s / self.O2_mass_fraction_air

        # 3. Pression de refoulement
        p_atm = self.P_atm_bar * 1e5
        rho_water = PropsSI('D', 'T', self.T_water_degC + 273.15, 'P', p_atm, 'Water')
        p_out = p_atm + rho_water * STANDARD_GRAVITY * self.diffuser_depth_m \
            + self.diffuser_dp_kPa * 1000.0
        self.discharge_pressure_bar = p_out / 1e5

        # 4. Surpresseur (modèle existant, pas de réimplémentation)
        self.annual_MWh = None
        self.share_of_plant_pct = None
        if self.air_flow_kg_s == 0.0:
            self.blower_power_kW = 0.0
            self.T_discharge_degC = self.T_air_degC
        else:
            src = Source.Object()
            src.fluid = 'air'
            src.Ti_degC = self.T_air_degC
            src.Pi_bar = self.P_atm_bar
            src.F = self.air_flow_kg_s
            comp = Compressor.Object()
            comp.eta_is = self.eta_is
            comp.HP = p_out
            with contextlib.redirect_stdout(io.StringIO()):
                src.calculate()
                Fluid_connect(comp.Inlet, src.Outlet)
                comp.calculate()
            self.compressor = comp
            self.blower_power_kW = comp.Q_comp / 1000.0
            self.T_discharge_degC = comp.To - 273.15
        if self.operating_hours:
            self.annual_MWh = self.blower_power_kW * self.operating_hours / 1000.0
            if self.plant_reference_MWh_per_year:
                self.share_of_plant_pct = 100.0 * self.annual_MWh / self.plant_reference_MWh_per_year
        return self
