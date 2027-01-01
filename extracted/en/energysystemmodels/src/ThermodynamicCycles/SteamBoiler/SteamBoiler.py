# -*- coding: utf-8 -*-
"""Chaudière vapeur à tubes d'eau, à combustible gazeux -- modèle de BILAN (22/12/2026).

Bilan d'ensemble d'une chaudière vapeur industrielle (chaudières auxiliaires,
chaudière de récupération à brûleurs d'appoint) : débit de vapeur produite, ou
combustible nécessaire pour un débit de vapeur imposé, purge continue, pertes,
rendements direct et indirect.

Composition (aucune équation de combustion ni propriété de l'eau recodée) :

* côté fumées : ``Combustion.NG_Boiler_Efficiency_EN1295X.NG_Boiler_Efficiency``
  (méthode des pertes EN 12952-15 / EN 12953-11 : fumées, CO, rayonnement,
  condensation, air entrant, crédits), utilisé tel quel ;
* côté eau-vapeur, sections en série reliées par ``Fluid_connect`` :
  économiseur et vaporisation = ``HEX.SingleStreamBalanceSetpointHEX`` ;
  ballon = ``FlashTank.FlashTank`` (sépare la vapeur saturée de l'eau de
  chaudière, dont la purge) ; surchauffeur = ``HEX.SingleStreamBalanceSetpointHEX`` ;
* purge de déconcentration optionnelle par les TDS :
  ``FlashTank.boiler_blowdown.tds_blowdown`` (Frayne 2002, p. 78).

Le réchauffeur d'air alimenté par les fumées est INTERNE à la frontière du
bilan : seule la température des fumées à la cheminée (après économiseur et
réchauffeur d'air) compte, et l'air entre à la température ambiante (celle
de l'aspiration du ventilateur), sauf ``air_temperature_C`` (air préchauffé
par une source EXTÉRIEURE, compté en entrée par la classe de rendement).

Trois modes, choisis par les données :

* A -- vapeur connue (``steam_flow_kg_s``, ou débit d'eau alimentaire
  ``Inlet.F``) : combustible calculé ; rendement direct = indirect ;
* B -- combustible connu (``ng_flow_Nm3h``) : vapeur calculée ;
* C -- les deux connus (audit) : rendement direct (vapeur / combustible
  mesurés) ET rendement indirect (pertes), et leur écart ``efficiency_gap_pts``.

Puissance utile (frontière EN 12952-15) :
``Q = m_v (h_v - h_ea) + m_p (h_p - h_ea)``, m_p = purge (liquide saturé au
ballon), m_ea = m_v + m_p. Le rapport de purge ``blowdown_ratio`` est
rapporté au débit de VAPEUR (convention de Ganapathy et de Frayne
« % of evaporation »).

Écarts déclarés :

* ``unaccounted_loss_pct`` (défaut 0) : pertes non mesurées / marge, en % de
  l'énergie du combustible au PCS -- la « Margin » des tableaux de Ganapathy ;
  hors norme, à 0 le bilan est celui des normes EN ;
* le rayonnement suit la loi des normes C·Q^n avec ``design_useful_heat_kW``
  (puissance utile NOMINALE) ; à ``None`` la puissance du point calculé est
  prise comme nominale (cas d'une chaudière à pleine charge) ;
* le rendement au PCS de la classe de rendement prend l'humidité de l'air au
  PCS ; il n'est donc pas celui « au PCS du seul combustible » des ouvrages
  américains (``Q_useful_kW / Q_fuel_HHV_kW`` le donne).

VALIDATION (test/ThermodynamicCycles/SteamBoiler/test_steam_boiler_ganapathy_2003.py, 22/12/2026)
-------------------------------------------------------------------------------------------------
Ganapathy, *Industrial Boilers and Heat Recovery Steam Generators* (Marcel
Dekker, 2003), ch. 3 « Steam Generators », bibliothèque 400.21 (pagination
du PDF ; page imprimée ≈ PDF - 11) :

* Table 3.4 « Boiler Performance -- Gas Firing », PDF p. 123 (Example 4) :
  chaudière packagée à tubes d'eau, 500 psig, eau alimentaire 230 °F, purge
  1 %, gaz naturel standard (Table 6.7, PDF p. 273 : CH4 97, C2H6 2, C3H8 1 %
  vol.), air 80 °F, 60 % HR. À 100 % de charge, 100 000 lb/h à 750 °F :
  puissance utile 34,797 MW (118,733 MMBtu/h) pour 118,71 publiés (+0,02 %) ;
  O2 2,46 % sur humide -> excès d'air 15,01 % pour 15 % publiés. Méthode
  indirecte avec la marge de 0,5 % de la source, excès d'air publié imposé,
  rayonnement EN 12952-15 sur le nominal, aux charges 100/75/50/25 % :
  entrée au PCS 142,21/105,93/69,94/34,79 MMBtu/h pour 141,89/105,69/69,79/
  34,68 (+0,22 à +0,32 %) ; rendement au PCS du combustible 83,49/84,07/
  84,48/83,75 % pour 83,66/84,24/84,67/84,01 (-0,17 à -0,26 point) ; au PCI
  92,63/93,27/93,74/92,92 % pour 92,73/93,37/93,85/93,12 (-0,10 à -0,20 pt).
  Origine : rayonnement C·Q_N^0,7 = 135,6 kW contre « casing loss » publiée,
  enthalpies CoolProp contre la Table A8 de l'ouvrage. Mode B (141,89 MMBtu/h
  PCS imposés) : 99 772 lb/h de vapeur pour 100 000 (-0,23 %). Mode C (les
  deux publiés) : rendement direct au PCS du combustible 83,68 % pour 83,66,
  écart direct - indirect +0,21 point au PCI.
  Coquille de la source : 50,09 MMBtu/h imprimés à 50 % de charge pour 59,09
  (= 69,79 × 84,67 %) ; la classe donne 59,09.
* Example 2 + Table 3.2, PDF p. 115-116 : 100 000 lb/h de vapeur saturée à
  300 psig, eau 230 °F, purge 2 % -> 100,87 MMBtu/h pour 100,8 publiés
  (+0,07 %).
"""
import math
import warnings

import pandas as pd
from CoolProp.CoolProp import PropsSI
from scipy.optimize import brentq

from ThermodynamicCycles.Combustion.NG_Boiler_Efficiency_EN1295X import (
    NG_Boiler_Efficiency, HumidGasMixturePort)
from ThermodynamicCycles.Combustion.NG_Heating_Value import NG_Heating_Value
from ThermodynamicCycles.Connect import Fluid_connect
from ThermodynamicCycles.FlashTank import FlashTank
from ThermodynamicCycles.FlashTank.boiler_blowdown import tds_blowdown
from ThermodynamicCycles.FluidPort.FluidPort import FluidPort
from ThermodynamicCycles.HEX.SingleStreamBalanceSetpointHEX import Object as _SingleStreamHEX
from ThermodynamicCycles.results_frame import stamp, vider_si_refus


class SteamBoilerError(ValueError):
    """Donnée manquante ou incohérente de la chaudière vapeur."""


class Object:
    """Chaudière vapeur : ``Inlet`` (eau alimentaire), ``Outlet`` (vapeur),
    ``Outlet_blowdown`` (purge continue), ``FG_Outlet`` (fumées à la cheminée).
    Combustible : ``gas_composition`` (fractions molaires) et ``ng_flow_Nm3h``
    (ou ``fuel_Inlet.F`` en kg/s), facultatif selon le mode."""

    INTERFACE = {'titre': "Chaudière vapeur à tubes d'eau (gaz naturel)", 'entrees': ['Inlet'], 'sorties': ['Outlet', 'Outlet_blowdown', 'FG_Outlet'], 'exemple_entrees': [{'fluide': 'water', 'debit_kg_s': 10.2, 't_c': 105, 'p_bar': 45}], 'parametres': [{'k': 'P_drum_bar', 'l': 'Pression du ballon (absolue)', 'u': 'bar', 'defaut': 40.0}, {'k': 'dP_superheater_bar', 'l': 'Perte de charge du surchauffeur', 'u': 'bar', 'defaut': 0.0}, {'k': 'T_steam_C', 'l': 'Température de la vapeur (vide = saturée)', 'u': '°C', 'defaut': 400.0}, {'k': 'T_eco_out_C', 'l': "Température d'eau en sortie d'économiseur (vide = sans économiseur)", 'u': '°C', 'defaut': None}, {'k': 'steam_flow_kg_s', 'l': 'Débit de vapeur imposé (sinon débit d’eau alimentaire)', 'u': 'kg/s', 'defaut': None}, {'k': 'blowdown_ratio', 'l': 'Purge continue (fraction du débit de vapeur)', 'u': '', 'defaut': 0.02}, {'k': 'feedwater_tds_ppm', 'l': "TDS de l'eau alimentaire (purge calculée)", 'u': 'ppm', 'defaut': None}, {'k': 'boiler_water_tds_ppm', 'l': "TDS admis dans l'eau de chaudière", 'u': 'ppm', 'defaut': None}, {'k': 'gas_composition', 'l': 'Composition du gaz (fractions molaires)', 'u': '', 'defaut': {'CH4': 0.97, 'C2H6': 0.02, 'C3H8': 0.01}}, {'k': 'ng_flow_Nm3h', 'l': 'Débit de gaz imposé (sinon calculé)', 'u': 'Nm3/h', 'defaut': None}, {'k': 'flue_gas_temperature_C', 'l': 'Température des fumées à la cheminée', 'u': '°C', 'defaut': 150.0}, {'k': 'O2_measured', 'l': 'O2 des fumées', 'u': '', 'defaut': 0.03}, {'k': 'excess_air_pct', 'l': "Excès d'air (au lieu de l'O2)", 'u': '%', 'defaut': None}, {'k': 'CO_ppm', 'l': 'CO des fumées (sur sec)', 'u': 'ppm', 'defaut': 0.0}, {'k': 'ambient_temperature_C', 'l': 'Température ambiante', 'u': '°C', 'defaut': 25.0}, {'k': 'ambient_RH', 'l': 'Humidité relative ambiante', 'u': '', 'defaut': 0.5}, {'k': 'air_temperature_C', 'l': 'Air comburant préchauffé par une source extérieure', 'u': '°C', 'defaut': None}, {'k': 'design_useful_heat_kW', 'l': 'Puissance utile nominale (rayonnement)', 'u': 'kW', 'defaut': None}, {'k': 'electrical_credit_kW', 'l': 'Crédit électrique (ventilateur, pompe)', 'u': 'kW', 'defaut': 0.0}, {'k': 'unaccounted_loss_pct', 'l': 'Pertes non mesurées / marge (% du PCS)', 'u': '%', 'defaut': 0.0}], 'choix': [{'k': 'O2_basis', 'l': "Base de l'O2", 'options': ['dry', 'wet'], 'defaut': 'dry'}, {'k': 'boiler_type', 'l': 'Type de chaudière (loi de rayonnement)', 'options': ['water_tube', 'fire_tube'], 'defaut': 'water_tube'}], 'resultats': [{'k': 'mode', 'l': 'Mode de calcul (A vapeur, B combustible, C audit)', 'u': ''}, {'k': 'm_steam_kg_s', 'l': 'Débit de vapeur', 'u': 'kg/s'}, {'k': 'm_blowdown_kg_s', 'l': 'Débit de purge', 'u': 'kg/s'}, {'k': 'm_feedwater_kg_s', 'l': "Débit d'eau alimentaire", 'u': 'kg/s'}, {'k': 'Q_useful_kW', 'l': 'Puissance utile (vapeur + purge)', 'u': 'kW'}, {'k': 'Q_economiser_kW', 'l': 'Puissance économiseur', 'u': 'kW'}, {'k': 'Q_evaporator_kW', 'l': 'Puissance de vaporisation', 'u': 'kW'}, {'k': 'Q_superheater_kW', 'l': 'Puissance surchauffeur', 'u': 'kW'}, {'k': 'Q_blowdown_kW', 'l': 'Chaleur évacuée par la purge', 'u': 'kW'}, {'k': 'fuel_flow_Nm3h', 'l': 'Débit de gaz', 'u': 'Nm3/h'}, {'k': 'fuel_flow_kg_s', 'l': 'Débit de gaz', 'u': 'kg/s'}, {'k': 'Q_fuel_LHV_kW', 'l': 'Énergie du combustible (PCI)', 'u': 'kW'}, {'k': 'Q_fuel_HHV_kW', 'l': 'Énergie du combustible (PCS)', 'u': 'kW'}, {'k': 'flue_gas_loss_kW', 'l': 'Pertes par les fumées (PCI)', 'u': 'kW'}, {'k': 'radiation_loss_kW', 'l': 'Pertes par rayonnement', 'u': 'kW'}, {'k': 'unaccounted_loss_kW', 'l': 'Pertes non mesurées', 'u': 'kW'}, {'k': 'excess_air_calc_pct', 'l': "Excès d'air", 'u': '%'}, {'k': 'efficiency_direct_LHV', 'l': 'Rendement direct (PCI)', 'u': ''}, {'k': 'efficiency_indirect_LHV', 'l': 'Rendement indirect (PCI)', 'u': ''}, {'k': 'efficiency_direct_HHV', 'l': 'Rendement direct (PCS)', 'u': ''}, {'k': 'efficiency_indirect_HHV', 'l': 'Rendement indirect (PCS)', 'u': ''}, {'k': 'efficiency_gap_pts', 'l': 'Écart direct - indirect (PCI)', 'u': 'pt'}]}

    def __init__(self):
        self.Timestamp = None
        # --- ports ---
        self.Inlet = FluidPort(fluid='water')            # eau alimentaire
        self.Outlet = FluidPort(fluid='water')           # vapeur
        self.Outlet_blowdown = FluidPort(fluid='water')  # purge continue
        self.fuel_Inlet = FluidPort(fluid='methane')     # facultatif : débit de gaz en kg/s
        self.FG_Outlet = HumidGasMixturePort()           # fumées à la cheminée

        # --- côté eau-vapeur ---
        self.P_drum_bar = None           # pression ABSOLUE du ballon (bar)
        self.dP_superheater_bar = 0.0
        self.T_steam_C = None            # None = vapeur saturée (pas de surchauffeur)
        self.T_eco_out_C = None          # None = pas d'économiseur distingué
        self.steam_flow_kg_s = None
        self.blowdown_ratio = 0.0        # fraction du débit de vapeur
        self.feedwater_tds_ppm = None
        self.boiler_water_tds_ppm = None

        # --- côté combustion (transmis à NG_Boiler_Efficiency) ---
        self.gas_composition = {'CH4': 0.97, 'C2H6': 0.02, 'C3H8': 0.01}
        self.ng_flow_Nm3h = None
        self.flue_gas_temperature_C = 150.0
        self.O2_measured = 0.03
        self.O2_basis = 'dry'
        self.excess_air_pct = None
        self.CO_ppm = 0.0
        self.ambient_temperature_C = 25.0
        self.ambient_RH = 0.5
        self.ambient_pressure_mbar = 1013.25
        self.air_temperature_C = None
        self.boiler_type = 'water_tube'
        self.design_useful_heat_kW = None
        self.electrical_credit_kW = 0.0
        self.other_heat_credit_kW = 0.0
        self.unaccounted_loss_pct = 0.0

        # --- sous-briques (inspectables après calcul) ---
        self.economiser = _SingleStreamHEX()
        self.evaporator = _SingleStreamHEX()
        self.drum = FlashTank.Object()
        self.superheater = _SingleStreamHEX()
        self.combustion = None           # NG_Boiler_Efficiency du dernier calcul

        # --- résultats ---
        self.mode = None
        self.m_steam_kg_s = self.m_blowdown_kg_s = self.m_feedwater_kg_s = None
        self.blowdown_ratio_calc = None
        self.Q_useful_kW = self.Q_economiser_kW = self.Q_evaporator_kW = None
        self.Q_superheater_kW = self.Q_blowdown_kW = None
        self.fuel_flow_Nm3h = self.fuel_flow_kg_s = None
        self.Q_fuel_LHV_kW = self.Q_fuel_HHV_kW = None
        self.Q_in_LHV_kW = self.Q_in_HHV_kW = None
        self.flue_gas_loss_kW = self.radiation_loss_kW = self.CO_loss_kW = None
        self.unaccounted_loss_kW = None
        self.excess_air_calc_pct = None
        self.O2_used = None
        self.efficiency_direct_LHV = self.efficiency_indirect_LHV = None
        self.efficiency_direct_HHV = self.efficiency_indirect_HHV = None
        self.efficiency_gap_pts = None
        self.df = pd.DataFrame()

    # ------------------------------------------------------------------ eau
    def _blowdown_ratio(self):
        if self.feedwater_tds_ppm is not None or self.boiler_water_tds_ppm is not None:
            if self.feedwater_tds_ppm is None or self.boiler_water_tds_ppm is None:
                raise SteamBoilerError("Chaudière vapeur : donner les deux TDS (eau alimentaire "
                                       "et eau de chaudière) ou aucun.")
            # Frayne p. 78 : purge = vapeur / (COC - 1), soit FW / (BW - FW) de l'évaporation
            return tds_blowdown(1.0, self.feedwater_tds_ppm,
                                self.boiler_water_tds_ppm)['pct_of_evaporation'] / 100.0
        r = float(self.blowdown_ratio or 0.0)
        if r < 0:
            raise SteamBoilerError("Chaudière vapeur : blowdown_ratio >= 0 attendu.")
        return r

    def _water_side(self, m_steam, r_bd):
        """Économiseur -> vaporisation -> ballon -> surchauffeur, pour un débit
        de vapeur donné. Renvoie la puissance utile (W)."""
        P_drum = float(self.P_drum_bar) * 1e5
        fw = self.Inlet
        m_fw = m_steam * (1.0 + r_bd)
        if fw.P < P_drum:
            raise SteamBoilerError(
                "Chaudière vapeur : eau alimentaire à %.2f bar sous la pression du ballon "
                "(%.2f bar) ; placer une pompe alimentaire en amont." % (fw.P / 1e5, P_drum / 1e5))
        T_sat = PropsSI('T', 'P', P_drum, 'Q', 0, 'Water') - 273.15
        h_l = PropsSI('H', 'P', P_drum, 'Q', 0, 'Water')
        h_v = PropsSI('H', 'P', P_drum, 'Q', 1, 'Water')

        # Économiseur (ramène aussi l'eau à la pression du ballon)
        eco = self.economiser
        eco.Inlet = FluidPort(fluid='water', h=fw.h, F=m_fw)
        eco.Inlet.P = fw.P  # pression posée après création (aucun port préchargé en P)
        eco.P_drop = fw.P - P_drum
        eco.To = eco.Qth = eco.Q_flow_W = None
        eco._Qth_calcule = eco._To_calcule = None
        if self.T_eco_out_C is not None:
            if self.T_eco_out_C >= T_sat:
                raise SteamBoilerError(
                    "Chaudière vapeur : sortie d'économiseur %.1f °C >= saturation %.1f °C "
                    "(économiseur vaporisant non traité)." % (self.T_eco_out_C, T_sat))
            eco.To = float(self.T_eco_out_C)
        else:
            eco.Qth = 0.0
        eco.calculate()

        # Vaporisation : jusqu'au titre x = m_v / m_ea, que le ballon sépare
        evap = self.evaporator
        Fluid_connect(evap.Inlet, eco.Outlet)
        evap.P_drop = 0.0
        evap.To = evap.Q_flow_W = None
        evap._Qth_calcule = evap._To_calcule = None
        x = 1.0 / (1.0 + r_bd)
        h_mix = x * h_v + (1.0 - x) * h_l
        evap.Qth = m_fw * (h_mix - evap.Inlet.h)
        if evap.Qth < 0:
            raise SteamBoilerError("Chaudière vapeur : eau d'entrée de vaporisation au-delà du "
                                   "titre visé (économiseur trop chaud ?).")
        evap.calculate()

        drum = self.drum
        Fluid_connect(drum.Inlet, evap.Outlet)
        drum.Inlet.P = evap.Outlet.P
        drum.P_flash = P_drum
        drum.calculate()

        # Surchauffeur
        sh = self.superheater
        Fluid_connect(sh.Inlet, drum.Outlet_vapor)
        sh.Inlet.P = P_drum
        sh.P_drop = float(self.dP_superheater_bar or 0.0) * 1e5
        sh.Qth = sh.Q_flow_W = None
        sh._Qth_calcule = sh._To_calcule = None
        if self.T_steam_C is not None:
            if self.T_steam_C <= T_sat:
                raise SteamBoilerError("Chaudière vapeur : T vapeur %.1f °C <= saturation %.1f °C."
                                       % (self.T_steam_C, T_sat))
            sh.To = float(self.T_steam_C)
        else:
            sh.To = None
            sh.Qth = 0.0
        sh.calculate()

        # Ports de sortie
        for port, src in ((self.Outlet, sh.Outlet), (self.Outlet_blowdown, drum.Outlet_liquid)):
            port.fluid = 'water'
            port.P = src.P
            port.h = src.h
            port.F = src.F
            port.T = PropsSI('T', 'P', src.P, 'H', src.h, 'Water')
        self.Outlet.S = PropsSI('S', 'P', self.Outlet.P, 'H', self.Outlet.h, 'Water')
        self.Outlet_blowdown.S = PropsSI('S', 'P', P_drum, 'Q', 0, 'Water')

        self.Q_economiser_kW = eco.Qth / 1000.0
        self.Q_evaporator_kW = evap.Qth / 1000.0
        self.Q_superheater_kW = sh.Qth / 1000.0
        self.Q_blowdown_kW = drum.Outlet_liquid.F * (h_l - fw.h) / 1000.0
        self.m_steam_kg_s = drum.Outlet_vapor.F
        self.m_blowdown_kg_s = drum.Outlet_liquid.F
        self.m_feedwater_kg_s = m_fw
        return eco.Qth + evap.Qth + sh.Qth

    def _specific_useful_J_kg(self, r_bd):
        """Puissance utile par kg/s de vapeur (J/kg), sans calculer les sections."""
        P_drum = float(self.P_drum_bar) * 1e5
        h_l = PropsSI('H', 'P', P_drum, 'Q', 0, 'Water')
        if self.T_steam_C is None:
            h_s = PropsSI('H', 'P', P_drum, 'Q', 1, 'Water')
        else:
            P_s = P_drum - float(self.dP_superheater_bar or 0.0) * 1e5
            h_s = PropsSI('H', 'P', P_s, 'T', float(self.T_steam_C) + 273.15, 'Water')
        h_fw = self.Inlet.h
        return (h_s - h_fw) + r_bd * (h_l - h_fw)

    # ---------------------------------------------------------- combustion
    def _ng(self, flow, design_kW, O2):
        b = NG_Boiler_Efficiency(
            gas_composition=self.gas_composition, ng_flow_Nm3h=flow,
            flue_gas_temperature_C=self.flue_gas_temperature_C,
            O2_measured=O2, O2_basis=self.O2_basis, CO_ppm=self.CO_ppm,
            ambient_temperature_C=self.ambient_temperature_C, ambient_RH=self.ambient_RH,
            ambient_pressure_mbar=self.ambient_pressure_mbar,
            air_temperature_C=self.air_temperature_C, boiler_type=self.boiler_type,
            design_useful_heat_kW=design_kW, electrical_credit_kW=self.electrical_credit_kW,
            other_heat_credit_kW=self.other_heat_credit_kW)
        b.calculate()
        return b

    def _O2(self):
        """O2 des fumées : mesuré, ou déduit de l'excès d'air imposé (inversion
        de la classe de rendement, qui calcule l'excès d'air depuis l'O2)."""
        if self.excess_air_pct is None:
            return float(self.O2_measured)
        cible = float(self.excess_air_pct)
        if cible <= 0:
            raise SteamBoilerError("Chaudière vapeur : excès d'air > 0 attendu.")
        design = 1000.0
        f = lambda o2: self._ng(1.0, design, o2).excess_air_pct - cible
        return brentq(f, 1e-6, 0.20, xtol=1e-12)

    def _radiation_kW(self, Q_kW):
        k, n = NG_Boiler_Efficiency.RADIATION_LAW[self.boiler_type]
        return k * (Q_kW / 1000.0) ** n * 1000.0

    def _density_kg_Nm3(self):
        props = NG_Heating_Value([NG_Heating_Value.GasComponent(f, x)
                                  for f, x in self.gas_composition.items()]).df
        row = props[(props['Property'] == 'Density real') & (props['Unit'] == 'kg/Nm3')]
        return float(row['Value'].values[0])

    # -------------------------------------------------------------- calcul
    @vider_si_refus
    def calculate(self):
        stamp(self)
        if self.P_drum_bar is None or not float(self.P_drum_bar) > 0:
            raise SteamBoilerError("Chaudière vapeur : pression du ballon P_drum_bar (bar abs.) requise.")
        if self.Inlet.h is None or self.Inlet.P is None:
            raise SteamBoilerError("Chaudière vapeur : état de l'eau alimentaire (Inlet.P, Inlet.h) requis.")
        if self.boiler_type not in NG_Boiler_Efficiency.RADIATION_LAW:
            raise SteamBoilerError("Chaudière vapeur : boiler_type %r inconnu." % (self.boiler_type,))
        # Sans air préchauffé, l'eau alimentaire est le fluide le plus froid que les fumées rencontrent.
        T_eau = PropsSI('T', 'P', self.Inlet.P, 'H', self.Inlet.h, 'water') - 273.15
        prechauffe = (self.air_temperature_C is not None
                      and float(self.air_temperature_C) > float(self.ambient_temperature_C))
        if not prechauffe and float(self.flue_gas_temperature_C) <= T_eau:
            raise SteamBoilerError("Chaudière vapeur : fumées à %.1f °C, pas plus chaudes que l'eau alimentaire "
                                   "(%.1f °C) ; impossible sans préchauffage d'air (air_temperature_C)."
                                   % (float(self.flue_gas_temperature_C), T_eau))
        r_bd = self._blowdown_ratio()
        self.blowdown_ratio_calc = r_bd
        m_unaccounted = float(self.unaccounted_loss_pct or 0.0) / 100.0

        rho_N = None
        fuel = self.ng_flow_Nm3h
        if fuel is None and self.fuel_Inlet.F is not None:
            rho_N = self._density_kg_Nm3()
            fuel = float(self.fuel_Inlet.F) * 3600.0 / rho_N
        steam = self.steam_flow_kg_s
        if steam is None and self.Inlet.F is not None:
            steam = float(self.Inlet.F) / (1.0 + r_bd)
        elif steam is not None and self.Inlet.F is not None:
            eau = float(steam) * (1.0 + r_bd)
            if abs(float(self.Inlet.F) - eau) > 0.01 * eau:
                warnings.warn("Chaudière vapeur : steam_flow_kg_s fait foi ; Inlet.F = %.3f kg/s est ignoré "
                              "(le bilan demande %.3f kg/s d'eau alimentaire)." % (float(self.Inlet.F), eau))
        if steam is None and fuel is None:
            raise SteamBoilerError("Chaudière vapeur : imposer le débit de vapeur (steam_flow_kg_s "
                                   "ou Inlet.F) ou le débit de combustible (ng_flow_Nm3h).")
        self.mode = 'C' if (steam is not None and fuel is not None) else ('A' if steam is not None else 'B')

        O2 = self._O2()
        self.O2_used = O2
        credits = float(self.electrical_credit_kW or 0.0) + float(self.other_heat_credit_kW or 0.0)

        if self.mode in ('A', 'C'):
            Q_W = self._water_side(float(steam), r_bd)
            Q_kW = Q_W / 1000.0
            design = self.design_useful_heat_kW if self.design_useful_heat_kW is not None else Q_kW
            if self.mode == 'A':
                # Bilan linéaire en débit (classe de rendement) : une passe unitaire
                unit = self._ng(1.0, design, O2)
                a = unit.useful_heat_LHV - credits + unit.radiation_loss   # kW par Nm3/h
                b = unit.Q_ng_HHV                                           # kW par Nm3/h
                denom = a - m_unaccounted * b
                if not denom > 0:
                    raise SteamBoilerError("Chaudière vapeur : le bilan des fumées ne laisse "
                                           "aucune chaleur utile.")
                fuel = (Q_kW + unit.radiation_loss - credits) / denom
        else:  # mode B : combustible connu, vapeur cherchée
            design = self.design_useful_heat_kW
            unit = self._ng(1.0, design if design is not None else 1000.0, O2)
            a = unit.useful_heat_LHV - credits + unit.radiation_loss
            b = unit.Q_ng_HHV
            base = (a - m_unaccounted * b) * fuel + credits
            if design is not None:
                Q_kW = base - unit.radiation_loss
            else:
                # rayonnement sur la puissance du point : Q = base - C (Q/1000)^n 1000
                Q_kW = brentq(lambda q: q - base + self._radiation_kW(q), 1e-9, max(base, 1e-6))
                design = Q_kW
            if not Q_kW > 0:
                raise SteamBoilerError("Chaudière vapeur : débit de combustible insuffisant "
                                       "pour couvrir les pertes.")
            steam = Q_kW * 1000.0 / self._specific_useful_J_kg(r_bd)
            Q_kW = self._water_side(steam, r_bd) / 1000.0

        comb = self._ng(float(fuel), design, O2)
        self.combustion = comb
        self.FG_Outlet = comb.FG_Outlet
        self.Q_useful_kW = Q_kW
        self.fuel_flow_Nm3h = float(fuel)
        if rho_N is None:
            rho_N = self._density_kg_Nm3()
        self.fuel_flow_kg_s = self.fuel_flow_Nm3h * rho_N / 3600.0
        self.Q_fuel_LHV_kW = comb.Q_ng_LHV
        self.Q_fuel_HHV_kW = comb.Q_ng_HHV
        self.Q_in_LHV_kW = comb.Q_in_LHV
        self.Q_in_HHV_kW = comb.Q_in_HHV
        self.flue_gas_loss_kW = comb.flue_gas_loss
        self.radiation_loss_kW = comb.radiation_loss
        self.CO_loss_kW = comb.CO_loss
        self.unaccounted_loss_kW = m_unaccounted * comb.Q_ng_HHV
        self.excess_air_calc_pct = comb.excess_air_pct
        self.efficiency_indirect_LHV = (comb.useful_heat_LHV - self.unaccounted_loss_kW) / comb.Q_in_LHV
        self.efficiency_indirect_HHV = (comb.useful_heat_HHV - self.unaccounted_loss_kW) / comb.Q_in_HHV
        self.efficiency_direct_LHV = Q_kW / comb.Q_in_LHV
        self.efficiency_direct_HHV = Q_kW / comb.Q_in_HHV
        self.efficiency_gap_pts = 100.0 * (self.efficiency_direct_LHV - self.efficiency_indirect_LHV)
        if not all(math.isfinite(v) for v in (self.efficiency_direct_LHV, self.efficiency_indirect_LHV)):
            raise SteamBoilerError("Chaudière vapeur : rendement non fini.")

        self.df = pd.DataFrame(
            {'SteamBoiler': [self.Timestamp, self.mode, self.m_steam_kg_s, self.m_blowdown_kg_s,
                             self.m_feedwater_kg_s, self.Outlet.T - 273.15, self.Q_useful_kW,
                             self.Q_economiser_kW, self.Q_evaporator_kW, self.Q_superheater_kW,
                             self.Q_blowdown_kW, self.fuel_flow_Nm3h, self.Q_fuel_LHV_kW,
                             self.Q_fuel_HHV_kW, self.flue_gas_loss_kW, self.radiation_loss_kW,
                             self.CO_loss_kW, self.unaccounted_loss_kW, self.excess_air_calc_pct,
                             100 * self.efficiency_direct_LHV, 100 * self.efficiency_indirect_LHV,
                             100 * self.efficiency_direct_HHV, 100 * self.efficiency_indirect_HHV,
                             self.efficiency_gap_pts]},
            index=['Timestamp', 'mode', 'vapeur(kg/s)', 'purge(kg/s)', 'eau_alimentaire(kg/s)',
                   'T_vapeur(°C)', 'Q_utile(kW)', 'Q_economiseur(kW)', 'Q_vaporisation(kW)',
                   'Q_surchauffeur(kW)', 'Q_purge(kW)', 'gaz(Nm3/h)', 'Q_gaz_PCI(kW)',
                   'Q_gaz_PCS(kW)', 'pertes_fumees_PCI(kW)', 'pertes_rayonnement(kW)',
                   'pertes_CO(kW)', 'pertes_non_mesurees(kW)', 'exces_air(%)',
                   'rendement_direct_PCI(%)', 'rendement_indirect_PCI(%)',
                   'rendement_direct_PCS(%)', 'rendement_indirect_PCS(%)',
                   'ecart_direct_indirect(pt)'])
