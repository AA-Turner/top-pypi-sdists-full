# -*- coding: utf-8 -*-
"""Fuite d'air comprimé par orifice, puissance et énergie perdues au compresseur (BILAN).

Débit d'une détente isentropique en gaz réel, critique ou non (``SteamTrap.steam_mass_flux``, CoolProp) :

    m = n Cd (pi d²/4) G(P, T, P_amb)        ou débit mesuré ``Q_measured`` (air libre)

Puissance pour recomprimer la fuite, ``stages`` étages isentropiques refroidis à la température d'aspiration :

    W = m n gamma/(gamma - 1) r T1 [(P_refoulement/P_amb)^((gamma - 1)/(n gamma)) - 1]/(eta_is eta_motor)

SOURCES (``references()``) : Saidur 2010, Table 6 ; Wang 2009, éq. 5.2 et 5.3 ; Thumann et Mehta 2001, Example 15.8.

VALIDATION (test/Reference/test_vb144_compressed_air_leaks.py), calculé / publié
    Saidur 2010, Table 6, p. 1142 (689,5 kPa effectifs, arête vive, marche continue), Cd 0,634 unique, 20 °C :
        0,16 cm 62 510 / 62 890 m3/an ; 0,32 cm 250 050 / 249 290 ; 0,64 cm 1 000 200 / 991 500 ;
        0,96 cm 2 250 500 / 2 237 960. Le Cd n'est pas publié : 0,634 est déduit de la première ligne à 1 % près.
    Wang 2009, Example 5.2, p. 111 et 112 (5 trous de 5 mm, 800 kPa abs), débit publié 290,38 m3/h imposé :
        puissance 31,2 / 31,2 kW.
    Thumann et Mehta 2001, Example 15.8 (1/16 in), débit publié 8,66 cfm imposé : 2,42 / 2,42 hp.

ÉCARTS DE SOURCE, déclarés
    * Wang : le débit par orifice calculé ici vaut 459 m3/h contre 290 publiés. Sa constante 7,3587 contient deux
      fois le rapport de masse volumique au col (11,6 x 0,634).
    * Thumann : 5,0 cfm calculés contre 8,66 publiés avec C = 0,6 ; sa formule omet le rapport de masse volumique
      (elle équivaut à Cd = 1,04).

LIMITES
    * Aucun Cd par défaut : 0,6 à 0,65 pour une arête vive, jusqu'à 1 pour un orifice arrondi ; à donner.
    * Air sec ; ``hours`` : durée annuelle sous pression, et non durée de production.
"""
import math

from ThermodynamicCycles._interface_model import SECONDS_PER_HOUR, T0, InterfaceModel, prop
from ThermodynamicCycles.Hydraulic.SteamTrap import steam_mass_flux
from ThermodynamicCycles.results_frame import vider_si_refus

R_GAS = 8.31446261815324


def recompression_work(P_in, P_out, T_in, stages=1, fluid='Air'):
    """Travail isentropique (J/kg) de ``stages`` étages égaux, refroidis à ``T_in`` entre étages."""
    g = prop('C', 'P', P_in, 'T', T_in, fluid) / prop('O', 'P', P_in, 'T', T_in, fluid)
    r = R_GAS / prop('M', 'P', P_in, 'T', T_in, fluid)
    e = (g - 1) / (stages * g)
    return r * T_in / e * ((P_out / P_in) ** e - 1)


class Object(InterfaceModel):
    INTERFACE = {
        'titre': "Fuite d'air comprimé",
        'entrees': ['Inlet'], 'sorties': ['Outlet'],
        'parametres': [
            {'k': 'P_line', 'l': 'Pression absolue du réseau (sans raccord)', 'u': 'Pa', 'defaut': 800000.0},
            {'k': 'T_line_degC', 'l': 'Température du réseau (sans raccord)', 'u': '°C', 'defaut': 20.0},
            {'k': 'd_hole', 'l': "Diamètre d'un orifice", 'u': 'm', 'defaut': None},
            {'k': 'n_holes', 'l': "Nombre d'orifices", 'u': '', 'defaut': 1},
            {'k': 'Cd', 'l': 'Coefficient de débit', 'u': '', 'defaut': None},
            {'k': 'Q_measured', 'l': "Débit de fuite mesuré, air libre (remplace l'orifice)", 'u': 'm3/h', 'defaut': None},
            {'k': 'P_amb', 'l': 'Pression atmosphérique', 'u': 'Pa', 'defaut': 101325.0},
            {'k': 'T_suction_degC', 'l': "Température d'aspiration du compresseur", 'u': '°C', 'defaut': 20.0},
            {'k': 'P_discharge', 'l': 'Pression absolue de refoulement (vide : celle du réseau)', 'u': 'Pa',
             'defaut': None},
            {'k': 'stages', 'l': "Nombre d'étages de compression", 'u': '', 'defaut': 1},
            {'k': 'eta_is', 'l': 'Rendement isentropique du compresseur', 'u': '', 'defaut': None},
            {'k': 'eta_motor', 'l': 'Rendement du moteur', 'u': '', 'defaut': None},
            {'k': 'hours', 'l': 'Durée annuelle sous pression', 'u': 'h', 'defaut': 8760.0},
        ],
        'choix': [],
        'resultats': [
            {'k': 'leak_mass_flow', 'l': 'Débit de fuite', 'u': 'kg/s'},
            {'k': 'leak_free_air', 'l': 'Débit de fuite, air libre', 'u': 'm3/h'},
            {'k': 'choked', 'l': 'Écoulement critique', 'u': ''},
            {'k': 'power', 'l': 'Puissance électrique perdue', 'u': 'W'},
            {'k': 'volume_year', 'l': 'Volume perdu par an, air libre', 'u': 'm3'},
            {'k': 'energy_year', 'l': 'Énergie électrique perdue par an', 'u': 'kWh'},
        ],
        'exemple_entrees': [{'fluide': 'Air', 'debit_kg_s': 0.5, 't_c': 20.0, 'p_bar': 8.0}],
    }

    @vider_si_refus
    def calculate(self):
        self._start()
        self._positive('P_amb', 'stages')
        self._not_negative('hours')
        self._fraction('eta_is', 'eta_motor', zero=False)
        a = self.Inlet
        if a.F is not None:
            fluid, P, h = a.fluid, a.P, a.h
        else:
            self._positive('P_line')
            fluid, P = 'Air', self.P_line
            h = prop('H', 'P', P, 'T', self.T_line_degC + T0, fluid)
        if P <= self.P_amb:
            raise ValueError("pression du réseau inférieure ou égale à la pression atmosphérique")
        T1 = self.T_suction_degC + T0
        rho_free = prop('D', 'P', self.P_amb, 'T', T1, fluid)
        if self.Q_measured is not None:
            self._positive('Q_measured')
            self.leak_mass_flow = self.Q_measured * rho_free / SECONDS_PER_HOUR
        else:
            self._positive('d_hole', 'n_holes', 'Cd')
            flux, _, critical = steam_mass_flux(fluid, P, h, self.P_amb)
            self.choked = 'oui' if critical else 'non'
            self.leak_mass_flow = self.n_holes * self.Cd * math.pi * self.d_hole ** 2 / 4 * flux
        if a.F is not None and self.leak_mass_flow > a.F:
            raise ValueError("fuite %.4g kg/s supérieure au débit du réseau %.4g kg/s" % (self.leak_mass_flow, a.F))
        self.leak_free_air = self.leak_mass_flow / rho_free * SECONDS_PER_HOUR
        P2 = P if self.P_discharge is None else self.P_discharge
        if P2 < P:
            raise ValueError("pression de refoulement inférieure à celle du réseau")
        work = recompression_work(self.P_amb, P2, T1, self.stages, fluid)
        self.power = self.leak_mass_flow * work / (self.eta_is * self.eta_motor)
        self.volume_year = self.leak_free_air * self.hours
        self.energy_year = self.power * self.hours / 1000
        if a.F is not None:
            b = self.Outlet
            b.fluid, b.F, b.P, b.h = a.fluid, a.F - self.leak_mass_flow, a.P, a.h
        self._publish()


def references():
    from ThermodynamicCycles.References import cite
    return [cite('saidur_2010', page='1142', note='Table 6'),
            cite('wang_2009', chapter='5', page='111 et 112', note='éq. 5.2 et 5.3, Example 5.2'),
            cite('thumann_mehta_2001', chapter='15', note='Example 15.8, page 423 du fichier')]
