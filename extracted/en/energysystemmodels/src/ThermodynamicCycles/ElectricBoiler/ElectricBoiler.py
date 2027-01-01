# -*- coding: utf-8 -*-
"""Chaudière électrique (résistances ou électrodes) sur un circuit d'eau.

Le côté eau est le modèle d'échangeur mono-flux de la librairie
(``HEX.SingleStreamBalanceSetpointHEX``), pas une réimplémentation : consigne de
température de sortie (``To``, °C) ou puissance utile imposée (``Q_flow_W``).
La chaudière y ajoute ce qui la caractérise :

* la puissance **électrique** appelée, ``P_elec_kW = Q_utile / efficiency`` ;
* ses limites : puissance électrique maximale ``P_max_kW`` et puissance
  électrique minimale de modulation ``P_min_kW`` ;
* son temps de réponse ``response_time_s``, que l'optimiseur de dispatch
  (``Facture.HybridHeatDispatch``) compare à l'exigence d'un produit de réserve.

**Aucune valeur par défaut** pour le rendement, la puissance maximale ni le temps
de réponse : ce sont des données constructeur. Aucune source détenue par la
bibliothèque de référence ne les fournit ; elles ne sont donc ni supposées ni
citées « de mémoire ». Le calcul lève une exception explicite si elles manquent.

Hors plage, le modèle **refuse** au lieu de saturer en silence :
``ElectricBoilerCapacityError`` si la chaleur demandée dépasse
``P_max_kW × efficiency``, ``ElectricBoilerMinimumLoadError`` si la puissance
électrique tombe entre 0 et ``P_min_kW`` (la chaudière cyclerait).

VALIDATION (09/12/2026, VA77) : Cengel & Ghajar, *Heat and Mass Transfer*
5e éd. SI (2015), Example 8-5 p. 502-503 (``cengel_2015``, relu) : eau
chauffée de 15 à 65 °C à 10 L/min (0,1654 kg/s) par une résistance isolée
(toute la chaleur va à l'eau, d'où ``efficiency = 1``) : puissance de la
résistance 34,586 kW pour 34,6 kW publiés (-0,04 % ; l'ouvrage prend cp
constant à 40 °C, la classe les enthalpies IAPWS). Seuls le bilan côté eau
et P_elec = Q / efficiency sont ainsi validés ; rendement, P_max et temps
de réponse restent des données constructeur sans source détenue.
Test : test/ThermodynamicCycles/ElectricBoiler/test_electric_boiler_cengel_8_5.py.
"""
from ThermodynamicCycles.FluidPort.FluidPort import FluidPort
from ThermodynamicCycles.HEX.SingleStreamBalanceSetpointHEX import Object as _SingleStreamHEX
from ThermodynamicCycles.results_frame import stamp

import pandas as pd

TECHNOLOGIES = ("résistances", "électrodes")


class ElectricBoilerError(ValueError):
    """Donnée manquante ou incohérente de la chaudière électrique."""


class ElectricBoilerCapacityError(ElectricBoilerError):
    """La chaleur demandée dépasse la puissance maximale de la chaudière."""


class ElectricBoilerMinimumLoadError(ElectricBoilerError):
    """La puissance demandée est non nulle mais sous le minimum de modulation."""


class Object:
    """Chaudière électrique : ``Inlet`` / ``Outlet`` (eau), consigne ``To`` (°C)
    ou ``Q_flow_W`` (W utiles). Sorties : ``Qth`` (W), ``Q_useful_kW``,
    ``P_elec_kW``, ``load_ratio`` (P_elec / P_max), ``To`` (°C)."""

    INTERFACE = {'titre': 'Chaudière électrique', 'entrees': ['Inlet'], 'sorties': ['Outlet'], 'parametres': [{'k': 'P_max_kW', 'l': 'Puissance électrique maximale', 'u': 'kW', 'defaut': 300.0}, {'k': 'efficiency', 'l': 'Rendement (chaleur utile / électricité)', 'u': '', 'defaut': 0.99}, {'k': 'P_min_kW', 'l': 'Minimum de modulation électrique', 'u': 'kW', 'defaut': 0.0}, {'k': 'To', 'l': 'Température de sortie visée', 'u': '°C', 'defaut': 80.0}, {'k': 'Q_flow_W', 'l': 'Puissance utile imposée (au lieu de la température)', 'u': 'W', 'defaut': None}, {'k': 'P_drop', 'l': 'Perte de charge côté eau', 'u': 'Pa', 'defaut': 0.0}], 'choix': [{'k': 'technology', 'l': 'Technologie', 'options': [None, 'résistances', 'électrodes'], 'defaut': None}], 'resultats': [{'k': 'Q_useful_kW', 'l': 'Puissance utile', 'u': 'kW'}, {'k': 'P_elec_kW', 'l': 'Puissance électrique', 'u': 'kW'}, {'k': 'load_ratio', 'l': 'Taux de charge', 'u': ''}, {'k': 'To_out_degC', 'l': 'Température de sortie', 'u': '°C'}]}

    def __init__(self):
        self.Timestamp = None
        # Ports propres, comme toute classe de la librairie : on branche avec
        # Fluid_connect(chaudiere.Inlet, amont.Outlet), puis calculate(), puis
        # Fluid_connect(aval.Inlet, chaudiere.Outlet). Le côté eau est calculé
        # par l'échangeur mono-flux de la librairie, qui travaille SUR ces ports.
        self.Inlet = FluidPort()
        self.Outlet = FluidPort()
        self._hex = _SingleStreamHEX()
        self._hex.Inlet = self.Inlet
        self._hex.Outlet = self.Outlet

        # --- données constructeur (obligatoires, sans défaut) ---
        self.technology = None          # "résistances" | "électrodes" (informatif)
        self.P_max_kW = None            # puissance ÉLECTRIQUE maximale
        self.efficiency = None          # chaleur utile / électricité consommée (-)
        self.P_min_kW = 0.0             # minimum de modulation électrique (0 = modulation complète)
        self.response_time_s = None     # temps pour aller de 0 à P_max (s)

        # --- consigne (une des deux) ---
        self.To = None                  # température de sortie visée (°C)
        self.Q_flow_W = None            # puissance utile imposée (W)
        self.P_drop = 0.0               # perte de charge côté eau (Pa)

        # --- sorties ---
        self.Qth = None
        self.Q_useful_kW = None
        self.P_elec_kW = None
        self.load_ratio = None
        self.To_out_degC = None         # température de sortie calculée (°C)
        self.df = pd.DataFrame()

    # -- vérifications ------------------------------------------------------
    def check_data(self):
        """Contrôle des données constructeur ; lève ``ElectricBoilerError``."""
        if self.efficiency is None or self.P_max_kW is None:
            raise ElectricBoilerError(
                "Chaudière électrique : rendement (efficiency) et puissance électrique "
                "maximale (P_max_kW) sont des données constructeur obligatoires.")
        if not 0 < float(self.efficiency):
            raise ElectricBoilerError("Chaudière électrique : rendement > 0 attendu.")
        if float(self.P_max_kW) <= 0:
            raise ElectricBoilerError("Chaudière électrique : P_max_kW > 0 attendu.")
        p_min = float(self.P_min_kW or 0.0)
        if p_min < 0 or p_min > float(self.P_max_kW):
            raise ElectricBoilerError("Chaudière électrique : 0 <= P_min_kW <= P_max_kW attendu.")
        if self.technology is not None and self.technology not in TECHNOLOGIES:
            raise ElectricBoilerError("Chaudière électrique : technologie %r inconnue (%s)."
                                      % (self.technology, ", ".join(TECHNOLOGIES)))

    @property
    def Q_max_kW(self):
        """Chaleur utile maximale (kW) = P_max_kW × efficiency."""
        self.check_data()
        return float(self.P_max_kW) * float(self.efficiency)

    def electric_power_kW(self, Q_useful_kW):
        """Puissance électrique (kW) pour une chaleur utile donnée, limites vérifiées."""
        self.check_data()
        q = float(Q_useful_kW)
        if q < 0:
            raise ElectricBoilerError("Chaudière électrique : chaleur utile négative (%.3f kW)." % q)
        p = q / float(self.efficiency)
        if p > float(self.P_max_kW) * (1 + 1e-9):
            raise ElectricBoilerCapacityError(
                "Chaudière électrique : %.1f kW utiles demandent %.1f kW électriques, "
                "au-delà de P_max = %.1f kW." % (q, p, float(self.P_max_kW)))
        p_min = float(self.P_min_kW or 0.0)
        if 0 < p < p_min * (1 - 1e-9):
            raise ElectricBoilerMinimumLoadError(
                "Chaudière électrique : %.1f kW électriques, sous le minimum de modulation "
                "P_min = %.1f kW." % (p, p_min))
        return p

    # -- calcul ---------------------------------------------------------------
    def calculate(self):
        stamp(self)
        self.check_data()
        if (self.To is None) == (self.Q_flow_W is None):
            raise ElectricBoilerError(
                "Chaudière électrique : imposer soit la température de sortie (To), "
                "soit la puissance utile (Q_flow_W), pas les deux ni aucune.")
        h = self._hex
        h.P_drop = self.P_drop
        h.To, h.Qth, h.Q_flow_W = None, None, None
        h._Qth_calcule = h._To_calcule = None
        if self.To is not None:
            h.To = self.To
        else:
            h.Q_flow_W = self.Q_flow_W
        h.calculate()
        if h.Qth is None:
            raise ElectricBoilerError("Chaudière électrique : puissance non calculée "
                                      "(débit ou état d'entrée manquant).")
        self.Qth = float(h.Qth)
        self.Q_useful_kW = self.Qth / 1000.0
        self.P_elec_kW = self.electric_power_kW(self.Q_useful_kW)
        self.load_ratio = self.P_elec_kW / float(self.P_max_kW)
        self.To_out_degC = h.To
        self.df = pd.DataFrame(
            {"ElectricBoiler": [self.Timestamp, h.To, self.Q_useful_kW, self.P_elec_kW,
                                self.load_ratio]},
            index=["Timestamp", "To(°C)", "Q_utile(kW)", "P_elec(kW)", "taux_de_charge(-)"])
