# -*- coding: utf-8 -*-
"""Purge de déconcentration d'une chaudière : économie avant/après (BILAN).

    purge = b V             base 'vapeur' (b : part de la vapeur produite V)
    purge = b V/(1 - b)     base 'eau_alimentaire'
    combustible = purge (h_purge - h_appoint) durée/eta          h_purge : eau saturée à la pression de chaudière

Les taux viennent des champs, ou des salinités (``boiler_blowdown.tds_blowdown``) si ``tds_feedwater`` est donné.
Avec ``P_flash``, la purge APRÈS passe par un ballon de détente et un échangeur (``blowdown_heat_recovery``) : la
vapeur détendue et l'eau refroidie jusqu'à ``T_drain_degC`` réduisent la chaleur perdue.

SOURCES (``references()``) : BREF ENE 2009, § 3.2.5 et annexe 7.10.1 ; Taplin 2014, ch. 11 ; Turner 2005, ch. 5.

VALIDATION (test/Reference/test_vb154_steam_savings.py), calculé / publié
    BREF, p. 370 et 371, Example 1 (25 t/h à 25 bar eff., 8 -> 6 % de la vapeur, 5500 h, 82 %) : 500 / 500 kg/h ;
        2750 / 2750 t/an d'eau ; 2977,4 / 2978,7 GJ/an de combustible (enthalpies publiées 972,1 et 83,9 kJ/kg).
    BREF, p. 371, Example 2 (45 350 kg/h, 8 -> 6 % de l'eau alimentaire) : 1 048,8 / 1 049 kg/h.
    BREF, p. 162, Table 3.17 (10 t/h, eau à 20 °C, 88 % de la chaleur de purge), 1 % de purge à 2, 5, 10, 20 et 50 bar
        eff. : 42,1 51,6 61,4 73,6 94,8 / 42 52 61 74 95 MJ/h.
    Taplin, p. 217 (280 000 -> 160 000 lb/j, 100 psig, 60 °F, 80 %) : 42,1 / 42,1 MMBtu/j de combustible.
    Turner, p. 115 (150 -> 20 psig) : 11,8 / 12,5 % de vapeur de détente (écart : lecture d'abaque).

LIMITES
    * Débit de vapeur, pression et rendement de chaudière identiques avant et après.
    * BREF, Example 2 : son enthalpie de purge (787,4 kJ/kg) est celle de 10 bar et non de 1 bar comme imprimé.
"""
from ThermodynamicCycles._interface_model import SECONDS_PER_HOUR, T0, InterfaceModel, prop, set_port
from ThermodynamicCycles.FlashTank.boiler_blowdown import blowdown_heat_recovery, tds_blowdown
from ThermodynamicCycles.results_frame import vider_si_refus

P_ATM = 101325.0


class Object(InterfaceModel):
    INTERFACE = {
        'titre': 'Purge de chaudière : économie',
        'entrees': ['Steam_Inlet'], 'sorties': ['Blowdown_Outlet'],
        'parametres': [
            {'k': 'steam_flow', 'l': 'Vapeur produite (sans raccord)', 'u': 'kg/s', 'defaut': None},
            {'k': 'P_boiler', 'l': 'Pression absolue de chaudière (sans raccord)', 'u': 'Pa', 'defaut': None},
            {'k': 'rate_before', 'l': 'Taux de purge avant', 'u': '', 'defaut': None},
            {'k': 'rate_after', 'l': 'Taux de purge après', 'u': '', 'defaut': None},
            {'k': 'tds_feedwater', 'l': "Salinité de l'eau alimentaire (remplace les taux)", 'u': 'mg/l', 'defaut': None},
            {'k': 'tds_before', 'l': 'Salinité en chaudière avant', 'u': 'mg/l', 'defaut': None},
            {'k': 'tds_after', 'l': 'Salinité en chaudière après', 'u': 'mg/l', 'defaut': None},
            {'k': 'T_makeup_degC', 'l': "Température de l'eau d'appoint", 'u': '°C', 'defaut': 15.0},
            {'k': 'eta_boiler', 'l': 'Rendement de la chaudière', 'u': '', 'defaut': None},
            {'k': 'hours', 'l': 'Durée annuelle', 'u': 'h', 'defaut': 8760.0},
            {'k': 'P_flash', 'l': 'Pression absolue du ballon de détente après (vide : sans récupération)', 'u': 'Pa',
             'defaut': None},
            {'k': 'T_drain_degC', 'l': "Température de l'eau rejetée après récupération", 'u': '°C', 'defaut': None},
        ],
        'choix': [{'k': 'basis', 'l': 'Base des taux', 'options': ['vapeur', 'eau_alimentaire'], 'defaut': 'vapeur'}],
        'resultats': [
            {'k': 'blowdown_before', 'l': 'Purge avant', 'u': 'kg/h'},
            {'k': 'blowdown_after', 'l': 'Purge après', 'u': 'kg/h'},
            {'k': 'water_saved', 'l': 'Eau économisée par an', 'u': 't'},
            {'k': 'heat_before', 'l': 'Chaleur perdue par an avant', 'u': 'GJ'},
            {'k': 'heat_after', 'l': 'Chaleur perdue par an après, récupération déduite', 'u': 'GJ'},
            {'k': 'heat_recovered', 'l': 'Chaleur récupérée par an', 'u': 'GJ'},
            {'k': 'flash_fraction', 'l': 'Part de la purge détendue en vapeur', 'u': ''},
            {'k': 'fuel_saved', 'l': 'Combustible économisé par an', 'u': 'GJ'},
        ],
        'exemple_entrees': [{'fluide': 'Water', 'debit_kg_s': 2.0, 't_c': 200.0, 'p_bar': 11.0}],
    }

    def _blowdown(self, steam_kg_h, rate, tds):
        if self.tds_feedwater is not None:
            self._positive('tds_feedwater', tds)
            return tds_blowdown(steam_kg_h, self.tds_feedwater, getattr(self, tds))['blowdown_kg_h']
        self._fraction(rate)
        b = getattr(self, rate)
        if self.basis == 'vapeur':
            return b * steam_kg_h
        if b == 1:
            raise ValueError("taux de purge de 100 % de l'eau alimentaire : aucune vapeur produite")
        return b * steam_kg_h / (1 - b)

    @vider_si_refus
    def calculate(self):
        self._start()
        self._fraction('eta_boiler', zero=False)
        self._positive('hours')
        a = self.Steam_Inlet
        if a.F is None:
            self._positive('steam_flow', 'P_boiler')
            fluid, F, P = 'Water', self.steam_flow, self.P_boiler
        else:
            fluid, F, P = a.fluid, a.F, a.P
        steam = F * SECONDS_PER_HOUR
        before = self._blowdown(steam, 'rate_before', 'tds_before')
        after = self._blowdown(steam, 'rate_after', 'tds_after')
        h_b = prop('H', 'P', P, 'Q', 0, fluid)
        h_m = prop('H', 'P', P_ATM, 'T', self.T_makeup_degC + T0, fluid)
        if h_m >= h_b:
            raise ValueError("eau d'appoint plus chaude que l'eau de chaudière")

        def heat(kg_h):
            return kg_h * self.hours * (h_b - h_m) / 1e9

        recovered = 0.0
        if self.P_flash is not None and after > 0:
            self._positive('P_flash', 'T_drain_degC')
            if self.T_drain_degC < self.T_makeup_degC:
                raise ValueError("eau rejetée plus froide que l'eau d'appoint qui la refroidit")
            r = blowdown_heat_recovery((P - P_ATM) / 1e5, after, (self.P_flash - P_ATM) / 1e5, self.T_makeup_degC,
                                       self.T_drain_degC, self.hours, fluid=fluid)
            self.flash_fraction = r['flash_fraction']
            recovered = heat(after) - after * (1 - r['flash_fraction']) * self.hours * (
                prop('H', 'P', P_ATM, 'T', self.T_drain_degC + T0, fluid) - h_m) / 1e9
        self.blowdown_before, self.blowdown_after = before, after
        self.water_saved = (before - after) * self.hours / 1000
        self.heat_before, self.heat_recovered = heat(before), recovered
        self.heat_after = heat(after) - recovered
        self.fuel_saved = (self.heat_before - self.heat_after) / self.eta_boiler
        set_port(self.Blowdown_Outlet, fluid, after / SECONDS_PER_HOUR, P, h_b)
        self._publish()


def references():
    from ThermodynamicCycles.References import cite
    return [cite('ec_bref_ene_2009', section='3.2.5 et 7.10.1', page='162, 370 et 371', note='Table 3.17, Examples 1 et 2'),
            cite('taplin_2014', chapter='11', page='217', note='réduction de purge'),
            cite('turner_2005', chapter='5', page='115', note='récupération sur purge')]
