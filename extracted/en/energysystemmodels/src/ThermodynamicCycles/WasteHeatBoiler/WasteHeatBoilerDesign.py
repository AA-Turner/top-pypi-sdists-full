# -*- coding: utf-8 -*-
"""Chaudière de récupération : profil de températures et conductances à partir du pincement et de l'approche (DESIGN).

    pincement  = T gaz après vaporiseur - T saturation ; approche = T saturation - T eau en sortie d'économiseur
    vapeur     Fg (1 - pertes) (h_gaz,entrée - h_gaz,pincement) = Fv [(h_vapeur - h_eau) + purge (h_liq - h_eau)]
    surfaces   UA = Q/dTlm (contre-courant), pour le surchauffeur, le vaporiseur et l'économiseur

La production de vapeur, les puissances et la température des gaz à la cheminée sont des RÉSULTATS : la source (Q8.36)
montre qu'on ne peut pas imposer une température de cheminée. Les conductances et les valeurs de référence (débits, facteurs
de propriétés du gaz) se recopient dans ``WasteHeatBoiler``, qui rend le même point et calcule les autres régimes.

Valeurs usuelles (Ganapathy 1991, table 4-1 p. 211, en K) : gaz de turbine 400 à 650 °C, tubes à ailettes : pincement 6 à 17,
approche 6 à 22 ; gaz de 650 à 980 °C, tubes nus : pincement 72 à 83, approche 22 à 39. À choisir SANS combustion d'appoint.

PORTS et gaz : voir ``WasteHeatBoiler``. ``Inlet.F`` n'est pas lu, le débit d'eau est un résultat.

REFUS : pincement <= 0 ; approche négative (économiseur vaporisant) ; croisement de températures au surchauffeur, au
vaporiseur ou à l'économiseur, avec les deux températures en cause ; vapeur demandée sous la saturation.

SOURCES (``references()``) : Ganapathy 1991, ch. 4 p. 210 à 232 ; Ganapathy 2003, Q8.34 à Q8.36.

VALIDATION (test/Reference/test_vb125_waste_heat_boiler.py), calculé / publié
    Ganapathy 1991, exemple 1, figure 4-2 p. 215 (gaz 150 000 lb/h à 900 °F ; 450 psig, 650 °F ; pincement 20, approche
        10 °F ; purge 2 %) : vapeur 18 425 / 18 610 lb/h (-1,0 % ; 18 510 par le calcul à la main, p. 213) ; gaz 843, 481,
        372 / 843, 481, 372 °F ; surchauffeur 2,32 / 2,35, vaporiseur 14,26 / 14,38, économiseur 4,17 / 4,22 MMBtu/h.
    Exemple 2, figure 4-7 p. 232 (vapeur saturée 200 psig, purge 3 %) : 22 547 / 22 779 lb/h (-1,0 %), cheminée 327 / 327 °F,
        19,39 / 19,57 et 3,06 / 3,10 MMBtu/h.
    Exemple 3, figure 4-13 p. 239 (550 000 lb/h à 975 °F, 620 psig, 650 °F) : 79 540 / 80 085 lb/h (-0,7 %), gaz 915, 515,
        374 / 914, 515, 374 °F.
    Ganapathy 2003, Q8.34 (140 000 lb/h à 980 °F, 200 psig, purge 5 %) : 24 743 / 25 000 lb/h (-1,0 %), cheminée 300 / 299 °F.
    ÉCART DÉCLARÉ de -0,3 à -1,0 % sur la vapeur au dimensionnement : cp moyen des fumées de CoolProp de 0,265 à 0,267
    Btu/lb°F au vaporiseur contre 0,267 à 0,27 dans la source ; les températures, elles, sont retrouvées à 1 °F.

LIMITES : celles de ``WasteHeatBoiler`` ; la surface d'échange (m2) n'est pas calculée, seulement UA.
"""
from ThermodynamicCycles.FluidPort.FluidPort import FluidPort
from ThermodynamicCycles.results_frame import clear_results, vider_si_refus
from ThermodynamicCycles.WasteHeatBoiler.WasteHeatBoiler import (
    Gas, Water, WasteHeatBoilerError, check_common, lmtd, results_table, set_outlets)


class Object:
    INTERFACE = {
        'titre': 'Chaudière de récupération (dimensionnement)',
        'entrees': ['FG_Inlet', 'Inlet'], 'sorties': ['FG_Outlet', 'Outlet', 'Outlet_blowdown'],
        'parametres': [
            {'k': 'P_drum', 'l': 'Pression du ballon (absolue)', 'u': 'Pa', 'defaut': None},
            {'k': 'pinch_design', 'l': 'Pincement', 'u': 'K', 'defaut': None},
            {'k': 'approach_design', 'l': 'Approche (vide = sans économiseur)', 'u': 'K', 'defaut': None},
            {'k': 'T_steam_design', 'l': 'Température de vapeur (vide = saturée, sans surchauffeur)', 'u': 'K', 'defaut': None},
            {'k': 'blowdown_ratio', 'l': 'Purge continue / débit de vapeur', 'u': '', 'defaut': 0.02},
            {'k': 'heat_loss', 'l': 'Pertes / chaleur cédée par le gaz', 'u': '', 'defaut': 0.01},
            {'k': 'dP_superheater', 'l': 'Perte de charge du surchauffeur', 'u': 'Pa', 'defaut': 0.0},
            {'k': 'dP_gas', 'l': 'Perte de charge côté gaz', 'u': 'Pa', 'defaut': 0.0}],
        'choix': [],
        'resultats': [
            {'k': 'steam_flow', 'l': 'Vapeur produite', 'u': 'kg/s'},
            {'k': 'UA_superheater', 'l': 'Conductance du surchauffeur', 'u': 'W/K'},
            {'k': 'UA_evaporator', 'l': 'Conductance du vaporiseur', 'u': 'W/K'},
            {'k': 'UA_economizer', 'l': 'Conductance de l’économiseur', 'u': 'W/K'},
            {'k': 'T_steam', 'l': 'Température de la vapeur', 'u': 'K'},
            {'k': 'feedwater_flow', 'l': 'Eau alimentaire', 'u': 'kg/s'},
            {'k': 'blowdown_flow', 'l': 'Purge continue', 'u': 'kg/s'},
            {'k': 'Q_total', 'l': 'Puissance récupérée', 'u': 'W'},
            {'k': 'Q_superheater', 'l': 'Puissance du surchauffeur', 'u': 'W'},
            {'k': 'Q_evaporator', 'l': 'Puissance du vaporiseur', 'u': 'W'},
            {'k': 'Q_economizer', 'l': 'Puissance de l’économiseur', 'u': 'W'},
            {'k': 'Q_loss', 'l': 'Pertes', 'u': 'W'},
            {'k': 'T_gas_superheater', 'l': 'Gaz après surchauffeur', 'u': 'K'},
            {'k': 'T_gas_evaporator', 'l': 'Gaz après vaporiseur', 'u': 'K'},
            {'k': 'T_gas_out', 'l': 'Gaz à la cheminée', 'u': 'K'},
            {'k': 'T_water_economizer', 'l': 'Eau en sortie d’économiseur', 'u': 'K'},
            {'k': 'T_sat', 'l': 'Saturation au ballon', 'u': 'K'},
            {'k': 'gas_factor_superheater', 'l': 'Facteur de propriétés du gaz, surchauffeur', 'u': ''},
            {'k': 'gas_factor_evaporator', 'l': 'Facteur de propriétés du gaz, vaporiseur', 'u': ''},
            {'k': 'gas_factor_economizer', 'l': 'Facteur de propriétés du gaz, économiseur', 'u': ''}],
        'exemple_entrees': [
            {'fluide': 'HEOS::Nitrogen[0.75]&Oxygen[0.15]&Water[0.07]&CarbonDioxide[0.03]', 'debit_kg_s': 18.9, 't_c': 482.0,
             'p_bar': 1.013},
            {'fluide': 'Water', 'debit_kg_s': 2.4, 't_c': 115.6, 'p_bar': 33.0}]}

    def __init__(self):
        self.Timestamp = None
        self.FG_Inlet, self.Inlet = FluidPort(), FluidPort()
        self.FG_Outlet, self.Outlet, self.Outlet_blowdown = FluidPort(), FluidPort(), FluidPort()
        self.P_drum = self.pinch_design = self.approach_design = self.T_steam_design = None
        self.blowdown_ratio, self.heat_loss = 0.02, 0.01
        self.dP_superheater = self.dP_gas = 0.0
        clear_results(self)

    @staticmethod
    def _conductance(name, Q, hot_1, hot_2, cold_1, cold_2):
        """UA = Q/dTlm ; (hot_1, cold_1) et (hot_2, cold_2) : les deux extrémités de la surface."""
        for hot, cold in ((hot_1, cold_1), (hot_2, cold_2)):
            if hot <= cold:
                raise WasteHeatBoilerError("croisement de températures %s : gaz à %.1f °C contre eau ou vapeur à %.1f °C"
                                           % (name, hot - 273.15, cold - 273.15))
        return Q / lmtd(hot_1 - cold_1, hot_2 - cold_2)

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        check_common(self)
        if self.pinch_design is None or not self.pinch_design > 0:
            raise WasteHeatBoilerError("pincement : valeur > 0 exigée (reçu %r) ; à 0, la surface serait infinie"
                                       % (self.pinch_design,))
        water = Water(self)
        h_w, T_w = water.h_in, water.T_in
        if self.approach_design is not None:
            if self.approach_design < 0:
                raise WasteHeatBoilerError("économiseur vaporisant : approche négative (%g K)" % self.approach_design)
            T_w = water.T_sat - self.approach_design
            if T_w <= water.T_in:
                raise WasteHeatBoilerError("approche de %.1f K : l'eau sortirait de l'économiseur à %.1f °C, sous son entrée "
                                           "(%.1f °C)" % (self.approach_design, T_w - 273.15, water.T_in - 273.15))
            h_w = water.h(T_w) if self.approach_design > 0 else water.h_f
        P_steam = self.P_drum - self.dP_superheater
        T_steam, h_steam = water.T(water.h_g, P_steam), water.h_g
        if self.T_steam_design is not None:
            if self.T_steam_design <= water.T_sat:
                raise WasteHeatBoilerError("vapeur demandée à %.1f °C, pas au-dessus de la saturation (%.1f °C) : laisser vide "
                                           "pour de la vapeur saturée" % (self.T_steam_design - 273.15, water.T_sat - 273.15))
            T_steam = self.T_steam_design
            h_steam = water.h(T_steam, P_steam)
        gas = Gas(self.FG_Inlet, water.T_in, self.heat_loss)
        T3 = water.T_sat + self.pinch_design
        if gas.T_in <= T3:
            raise WasteHeatBoilerError("croisement de températures au vaporiseur : gaz à %.1f °C à l'entrée, %.1f °C exigés "
                                       "après le vaporiseur" % (gas.T_in - 273.15, T3 - 273.15))
        h3 = float(gas.h(T3))
        F = gas.F * (gas.h_in - h3) / ((h_steam - h_w) + self.blowdown_ratio * (water.h_f - h_w))
        self.Q_superheater = F * (h_steam - water.h_g)
        self.Q_evaporator = gas.F * (gas.h_in - h3) - self.Q_superheater
        self.Q_economizer = F * (1 + self.blowdown_ratio) * (h_w - water.h_in)
        T2 = float(gas.T(gas.h_in - self.Q_superheater / gas.F))
        h4 = h3 - self.Q_economizer / gas.F
        if h4 <= float(gas.h(water.T_in)):
            raise WasteHeatBoilerError("croisement de températures à l'économiseur : le gaz sortirait sous la température de "
                                       "l'eau alimentaire (%.1f °C)" % (water.T_in - 273.15))
        T4 = float(gas.T(h4))
        if self.Q_superheater > 0:
            self.UA_superheater = self._conductance("au surchauffeur", self.Q_superheater, gas.T_in, T2, T_steam, water.T_sat)
        self.UA_evaporator = self._conductance("au vaporiseur", self.Q_evaporator, T2, T3, water.T_sat, water.T_sat)
        if self.Q_economizer > 0:
            self.UA_economizer = self._conductance("à l'économiseur", self.Q_economizer, T3, T4, T_w, water.T_in)
        self.T_steam, self.T_water_economizer = T_steam, T_w
        self.T_gas_superheater, self.T_gas_evaporator, self.T_gas_out = T2, T3, T4
        try:
            self.gas_factor_superheater = gas.factor(0.5 * (gas.T_in + T2)) if self.UA_superheater else None
            self.gas_factor_evaporator = gas.factor(0.5 * (T2 + T3))
            self.gas_factor_economizer = gas.factor(0.5 * (T3 + T4)) if self.UA_economizer else None
        except WasteHeatBoilerError:      # propriétés de transport absentes : UA valables, facteurs laissés vides
            self.gas_factor_superheater = self.gas_factor_evaporator = self.gas_factor_economizer = None
        set_outlets(self, water, F, h_steam, h4)
        self.df = results_table(self)

    def behaviour(self):
        """``WasteHeatBoiler`` réglé sur ce dimensionnement (ports d'entrée à raccorder)."""
        from ThermodynamicCycles.WasteHeatBoiler import WasteHeatBoiler
        if self.steam_flow is None:
            raise WasteHeatBoilerError("dimensionnement non calculé")
        b = WasteHeatBoiler.Object()
        for name in ('P_drum', 'UA_superheater', 'UA_evaporator', 'UA_economizer', 'blowdown_ratio', 'heat_loss',
                     'dP_superheater', 'dP_gas', 'gas_factor_superheater', 'gas_factor_evaporator', 'gas_factor_economizer'):
            setattr(b, name, getattr(self, name))
        b.F_gas_ref, b.F_steam_ref = self.FG_Inlet.F, self.steam_flow
        return b


def references():
    from ThermodynamicCycles.References import cite
    return [cite('ganapathy_1991', chapter='4', page='210 à 232', note='table 4-1, exemples 1 à 3, figures 4-2, 4-7 et 4-13'),
            cite('ganapathy_2003', chapter='8', note='Q8.34 et Q8.36')]
