# -*- coding: utf-8 -*-
"""Relevé de purgeurs, un par un : vapeur perdue et économie après réparation (BILAN).

``traps`` : une ligne par purgeur, (repère, D mm, P amont bar abs, P aval bar abs, état, service, heures/an)

    'bref'          L [t/an] = FT FS CV h sqrt(Pe² - Ps²)/150      pressions en atm abs, CV = 3,43 D² (D en cm)
    'isentropique'  L = FT Cd (pi D²/4) G h         détente isentropique de la vapeur saturée (``steam_mass_flux``)

FT : 'soufflage' 1, 'fuite' 0,25, 'cycle_rapide' 0,20 ; 'ok', 'bouche', 'noye', 'hors_service', 'non_teste' : 0.
FS : 'procede' 0,9, 'tracage' 1,4, 'vapeur' 2,1 (sans condensat). Pour un parc non relevé, le module
``Hydraulic.steam_trap_fleet`` (fonctions ``failed_fraction_average`` et ``annual_leak_cost`` ; ce n'est pas une
fonction) donne une estimation statistique ; pour un purgeur dans un réseau, ``SteamTrap``.

SOURCE (``references()``) : BREF ENE 2009, § 3.2.12, éq. 3.5, Tables 3.13 à 3.15, p. 155 à 157.

VALIDATION (test/Reference/test_vb154_steam_savings.py), calculé / publié
    BREF, p. 157 (fuite, procédé, D 1,5 cm, 6000 h, 16 -> 1 atm) : CV 7,72 / 7,72 ; 1109 / 1110 t/an.
    BREF, p. 157, le même en soufflage : 4437 / 4438 t/an (66 570 EUR à 15 EUR/t).
    BREF, p. 155, Table 3.12 (kg/h à 7, 10 et 20 bar eff.), 'isentropique' : Cd qui redonne l'imprimé
        3 mm 0,81 à 0,87 ; 4 mm 1,03 à 1,10 ; 6 mm 0,81 à 0,86 ; 8 mm 1,02 à 1,09. La table n'est pas proportionnelle à
        D² d'une ligne à l'autre : aucun Cd unique ne la reproduit à mieux que 15 %.
    Desai 2015, p. 155 du PDF, tableau 7.5 (trou de 3,2 à 38,1 mm, 3,45 à 24,13 bar, kg/h), 'isentropique'
        (test/Reference/test_vb164_desai_vapeur.py) : Cd qui redonne l'imprimé 0,60 à 0,68 sur les 56 cases si les
        pressions sont effectives (0,67 à 0,81 si elles sont absolues). Avec Cd = 0,64, chaque case à 7 % près.
        Le tableau ne donne ni loi ni coefficient : ce Cd est calé sur lui, ce n'est pas une prédiction.

LIMITES
    * BREF appelle D « rayon » p. 157, mais son exemple (CV 7,72 pour 1,5) l'utilise comme diamètre.
    * Éq. 3.5 : ordre de grandeur, sans vérification du régime critique. L'éq. ne se compare pas au débit d'orifice :
      FS porte à la fois la section réelle et le condensat.
    * Un purgeur bouché ou noyé ne perd pas de vapeur ; il est compté dans ``n_faulty``.
"""
import math

from ThermodynamicCycles._interface_model import SECONDS_PER_HOUR, T0, InterfaceModel, prop
from ThermodynamicCycles.Hydraulic.SteamTrap import steam_mass_flux
from ThermodynamicCycles.results_frame import vider_si_refus

P_ATM = 101325.0
#: Table 3.14 ; les autres états de la Table 3.13 ne perdent pas de vapeur
OPERATING_FACTOR = {'soufflage': 1.0, 'fuite': 0.25, 'cycle_rapide': 0.20, 'ok': 0.0, 'bouche': 0.0, 'noye': 0.0,
                    'hors_service': 0.0, 'non_teste': 0.0}
LOAD_FACTOR = {'procede': 0.9, 'tracage': 1.4, 'vapeur': 2.1}                                          # Table 3.15


def bref_steam_loss(D_cm, P_in_atm, P_out_atm, operating, load, hours):
    """Vapeur perdue (t/an), éq. 3.5."""
    return operating * load * 3.43 * D_cm ** 2 * hours * math.sqrt(P_in_atm ** 2 - P_out_atm ** 2) / 150


class Object(InterfaceModel):
    INTERFACE = {
        'titre': 'Relevé de purgeurs',
        'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'traps', 'l': 'Purgeurs (repère, D mm, P amont, P aval bar abs, état, service, h/an)', 'u': '',
             'defaut': []},
            {'k': 'Cd', 'l': 'Coefficient de débit (isentropique)', 'u': '', 'defaut': None},
            {'k': 'T_makeup_degC', 'l': "Température de l'eau d'appoint", 'u': '°C', 'defaut': 15.0},
            {'k': 'eta_boiler', 'l': 'Rendement de la chaudière', 'u': '', 'defaut': None},
        ],
        'choix': [{'k': 'method', 'l': 'Débit de vapeur perdue', 'options': ['bref', 'isentropique'],
                   'defaut': 'bref'}],
        'resultats': [
            {'k': 'n_traps', 'l': 'Purgeurs relevés', 'u': ''},
            {'k': 'n_faulty', 'l': 'Purgeurs à réparer', 'u': ''},
            {'k': 'n_untested', 'l': 'Purgeurs non testés', 'u': ''},
            {'k': 'steam_lost', 'l': 'Vapeur perdue par an', 'u': 't'},
            {'k': 'heat_lost', 'l': 'Chaleur perdue par an', 'u': 'GJ'},
            {'k': 'fuel_saved', 'l': 'Combustible économisé par an après réparation', 'u': 'GJ'},
            {'k': 'worst', 'l': 'Purgeur qui perd le plus', 'u': ''},
        ],
    }

    #: vapeur perdue (t/an) par repère, rempli par ``calculate``
    losses = None

    @vider_si_refus
    def calculate(self):
        self._start()
        self.losses = None
        self._fraction('eta_boiler', zero=False)
        if self.method == 'isentropique':
            self._positive('Cd')
        if not self.traps:
            raise ValueError("aucun purgeur : donner au moins une ligne")
        h_m = prop('H', 'P', P_ATM, 'T', self.T_makeup_degC + T0, 'Water')
        losses, heat, faulty, untested = {}, 0.0, 0, 0
        for row in self.traps:
            if not isinstance(row, (list, tuple)) or len(row) != 7:
                raise ValueError("purgeur illisible %r : (repère, D mm, P amont, P aval, état, service, h/an)" % (row,))
            name, d_mm, p_in, p_out, state, service, hours = row
            if state not in OPERATING_FACTOR:
                raise ValueError("purgeur %s : état « %s » inconnu (%s)" % (name, state, ', '.join(OPERATING_FACTOR)))
            if service not in LOAD_FACTOR:
                raise ValueError("purgeur %s : service « %s » inconnu (%s)" % (name, service, ', '.join(LOAD_FACTOR)))
            if name in losses:
                raise ValueError("purgeur %s : repère en double" % name)
            if not (d_mm > 0 and p_in > p_out > 0 and 0 <= hours <= 8784):
                raise ValueError("purgeur %s : diamètre, pressions (amont > aval > 0) ou durée impossibles" % name)
            ft, P1 = OPERATING_FACTOR[state], p_in * 1e5
            h_g = prop('H', 'P', P1, 'Q', 1, 'Water')
            if self.method == 'bref':
                loss = bref_steam_loss(d_mm / 10, P1 / P_ATM, p_out * 1e5 / P_ATM, ft, LOAD_FACTOR[service], hours)
            elif ft:
                flux = steam_mass_flux('Water', P1, h_g, p_out * 1e5)[0]
                loss = ft * self.Cd * math.pi * (d_mm / 1000) ** 2 / 4 * flux * hours * SECONDS_PER_HOUR / 1000
            else:
                loss = 0.0
            losses[name] = loss
            heat += loss * (h_g - h_m) / 1e6
            faulty += state not in ('ok', 'non_teste', 'hors_service')
            untested += state == 'non_teste'
        self.losses = losses
        self.n_traps, self.n_faulty, self.n_untested = len(losses), faulty, untested
        self.steam_lost, self.heat_lost = sum(losses.values()), heat
        self.fuel_saved = heat / self.eta_boiler
        self.worst = str(max(losses, key=losses.get)) if self.steam_lost > 0 else None
        self._publish()


def references():
    from ThermodynamicCycles.References import cite
    return [cite('ec_bref_ene_2009', section='3.2.12', page='155 à 157', note='éq. 3.5, Tables 3.12 à 3.15'),
            cite('desai_audit', chapter='7', page='155 (PDF)', note='tableau 7.5, fuite de vapeur par un trou')]
