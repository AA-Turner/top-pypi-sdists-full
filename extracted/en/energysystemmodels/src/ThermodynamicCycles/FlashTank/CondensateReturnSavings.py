# -*- coding: utf-8 -*-
"""Retour de condensats et vapeur de détente : économie avant/après (BILAN).

Les condensats saturés à la pression du procédé se détendent dans la bâche :

    x = (h_l(P_procédé) - h_l(P_bâche))/(h_v - h_l)(P_bâche)                  part revaporisée
    chaleur évitée = [x r_v (h_v - h_appoint) + (1 - x) r_c (h_retour - h_appoint)] F durée
    combustible = chaleur évitée/eta

r_c : part des condensats rendue à la chaudière ; r_v : part de la vapeur de détente utilisée ; chacune avant et
après. ``T_return_degC`` : température d'arrivée à la chaudière (vide : saturation de la bâche).

SOURCES (``references()``) : BREF ENE 2009, § 3.2.14, § 3.2.15 et annexe 7.10.3 ; BEE 2016, ch. 3 ; Taplin 2014, ch. 11.

VALIDATION (test/Reference/test_vb154_steam_savings.py), calculé / publié
    BEE 2016, p. 84 (7 -> 0 bar eff.) : 13,4 / 13,4 % de vapeur de détente.
    BREF, p. 375, Table 7.14 (15, 10, 7 et 5 bar eff. -> 3,4, 2, 1 et 0,34) : lignes 10, 7 et 5 bar à moins de 0,3
        point ; ligne 15 bar, 0,8 à 0,9 point au-dessus de l'imprimé (écart déclaré, sans explication dans la source).
    BREF, p. 374 et 375, Example 2 (2268 kg/h, 10 -> 2 bar eff., 8760 h) : 10,13 / 10,3 % ; 229,8 / 233,6 kg/h ;
        5308 / 5397 GJ/an (-1,6 %, dû au taux lu dans la table).
    Taplin, p. 217 (700 000 gal/mois rendus à 180 °F, appoint à 50 °F, 80 %) : 948 / 944 MMBtu/mois (la source
        arrondit la masse à 5,81 Mlb ; 700 000 x 8,34 = 5,84).
    Desai 2015, pages du PDF (test/Reference/test_vb164_desai_vapeur.py) :
        Example 7.5 p. 159 (5000 kg/h rendus à 82 °C, 12 % revaporisés, 8000 h, 0,05 roupie/L) : 35 200 t/an d'eau,
            1 760 000 / 1 760 000 roupies/an ; combustible 10 239 GJ/an, annoncé par le livre sans être chiffré.
        Tableau 7.9 p. 157 (vapeur de détente perdue par un évent de 2 à 10 pouces, 1 à 3 m/s, appoint à 25 °C) :
            18 cases sur 20 à moins de 1,6 % ; 95 (2 pouces, 1 m/s) et 6 198 (10 pouces, 2,5 m/s) sortent de la loi
            en v D² des autres (+3,4 % et -1,0 %).
        Example 7.4 p. 158 (évent de 2 pouces, 2,5 m/s) : 245,5 GJ/an pour 243 au tableau ; le livre lit 195 (case
            de 2 m/s) et multiplie par le rendement au lieu de diviser : 41 735 roupies/an pour 21 216 publiées.

LIMITES
    * Condensats saturés (purgeur sans vapeur vive perdue) ; bâche adiabatique.
    * L'économie de purge et de traitement d'eau due au retour n'est pas comptée (``BlowdownSavings``).
"""
from ThermodynamicCycles._interface_model import SECONDS_PER_HOUR, T0, InterfaceModel, prop, set_port
from ThermodynamicCycles.FlashTank import FlashTank
from ThermodynamicCycles.FluidPort.FluidPort import FluidPort
from ThermodynamicCycles.results_frame import vider_si_refus

P_ATM = 101325.0


class Object(InterfaceModel):
    INTERFACE = {
        'titre': 'Retour de condensats : économie',
        'entrees': ['Condensate_Inlet'], 'sorties': ['Flash_Outlet', 'Condensate_Outlet'],
        'parametres': [
            {'k': 'condensate_flow', 'l': 'Débit de condensats (sans raccord)', 'u': 'kg/s', 'defaut': None},
            {'k': 'P_process', 'l': 'Pression absolue du procédé (sans raccord)', 'u': 'Pa', 'defaut': None},
            {'k': 'P_receiver', 'l': 'Pression absolue de la bâche', 'u': 'Pa', 'defaut': 101325.0},
            {'k': 'return_before', 'l': 'Part de condensats rendue, avant', 'u': '', 'defaut': 0.0},
            {'k': 'return_after', 'l': 'Part de condensats rendue, après', 'u': '', 'defaut': 1.0},
            {'k': 'flash_before', 'l': 'Part de vapeur de détente utilisée, avant', 'u': '', 'defaut': 0.0},
            {'k': 'flash_after', 'l': 'Part de vapeur de détente utilisée, après', 'u': '', 'defaut': 0.0},
            {'k': 'T_return_degC', 'l': 'Température de retour (vide : saturation de la bâche)', 'u': '°C',
             'defaut': None},
            {'k': 'T_makeup_degC', 'l': "Température de l'eau d'appoint", 'u': '°C', 'defaut': 15.0},
            {'k': 'eta_boiler', 'l': 'Rendement de la chaudière', 'u': '', 'defaut': None},
            {'k': 'hours', 'l': 'Durée annuelle', 'u': 'h', 'defaut': 8760.0},
        ],
        'choix': [],
        'resultats': [
            {'k': 'flash_fraction', 'l': 'Part revaporisée', 'u': ''},
            {'k': 'flash_steam', 'l': 'Vapeur de détente', 'u': 'kg/h'},
            {'k': 'heat_before', 'l': 'Chaleur rendue par an, avant', 'u': 'GJ'},
            {'k': 'heat_after', 'l': 'Chaleur rendue par an, après', 'u': 'GJ'},
            {'k': 'heat_saved', 'l': 'Chaleur économisée par an', 'u': 'GJ'},
            {'k': 'fuel_saved', 'l': 'Combustible économisé par an', 'u': 'GJ'},
            {'k': 'water_saved', 'l': "Eau d'appoint économisée par an", 'u': 't'},
        ],
        'exemple_entrees': [{'fluide': 'Water', 'debit_kg_s': 0.63, 't_c': 184.0, 'p_bar': 11.0}],
    }

    @vider_si_refus
    def calculate(self):
        self._start()
        self._fraction('return_before', 'return_after', 'flash_before', 'flash_after')
        self._fraction('eta_boiler', zero=False)
        self._positive('hours', 'P_receiver')
        a = self.Condensate_Inlet
        if a.F is None:
            self._positive('condensate_flow', 'P_process')
            fluid, F, P = 'Water', self.condensate_flow, self.P_process
            h_c = prop('H', 'P', P, 'Q', 0, fluid)
        else:
            fluid, F, P, h_c = a.fluid, a.F, a.P, a.h
        if P <= self.P_receiver:
            raise ValueError("pression du procédé inférieure ou égale à celle de la bâche")
        h_l, h_v = (prop('H', 'P', self.P_receiver, 'Q', q, fluid) for q in (0, 1))
        if h_c > h_l:
            tank = FlashTank.Object()
            tank.Inlet = FluidPort(fluid=fluid, h=h_c, F=F)
            tank.Inlet.P = P
            tank.P_flash = self.P_receiver
            tank.calculate()
            x = tank.x
        else:
            x, h_l = 0.0, h_c                        # condensats déjà sous la saturation de la bâche
        h_r = h_l
        if self.T_return_degC is not None:
            h_r = prop('H', 'P', max(self.P_receiver, P_ATM), 'T', self.T_return_degC + T0, fluid)
            if h_r > h_l * (1 + 1e-6):
                raise ValueError("température de retour supérieure à celle de la bâche")
        h_m = prop('H', 'P', P_ATM, 'T', self.T_makeup_degC + T0, fluid)
        if h_m >= h_r:
            raise ValueError("eau d'appoint plus chaude que les condensats")

        def year(r_c, r_v):
            """(GJ, t) rendus par an."""
            tonnes = F * SECONDS_PER_HOUR * self.hours / 1000
            return (tonnes * (x * r_v * (h_v - h_m) + (1 - x) * r_c * (h_r - h_m)) / 1e6,
                    tonnes * (x * r_v + (1 - x) * r_c))

        self.heat_before, water_before = year(self.return_before, self.flash_before)
        self.heat_after, water_after = year(self.return_after, self.flash_after)
        self.flash_fraction, self.flash_steam = x, F * x * SECONDS_PER_HOUR
        self.heat_saved = self.heat_after - self.heat_before
        self.fuel_saved = self.heat_saved / self.eta_boiler
        self.water_saved = water_after - water_before
        set_port(self.Flash_Outlet, fluid, F * x, self.P_receiver, h_v)
        set_port(self.Condensate_Outlet, fluid, F * (1 - x) * self.return_after, self.P_receiver, h_r)
        self._publish()


def references():
    from ThermodynamicCycles.References import cite
    return [cite('ec_bref_ene_2009', section='3.2.14, 3.2.15 et 7.10.3', page='374 et 375', note='Table 7.14, Example 2'),
            cite('bee_thermal_utilities_2016', chapter='3', page='84', note='vapeur de détente'),
            cite('taplin_2014', chapter='11', page='217', note='Condensate System Water Leaks'),
            cite('desai_audit', chapter='7', page='157 à 159 (PDF)', note='tableau 7.9, Examples 7.4 et 7.5')]
