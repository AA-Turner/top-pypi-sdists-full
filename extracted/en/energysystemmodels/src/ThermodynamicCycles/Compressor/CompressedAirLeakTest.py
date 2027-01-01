# -*- coding: utf-8 -*-
"""Essai de fuites d'un réseau d'air comprimé, sans consommateur en service (BILAN d'une mesure).

    'marche_arret'     compresseur tout ou rien :   part = t_marche/(t_marche + t_arret)      Q = part x Q_compresseur
    'chute_pression'   compresseur arrêté, volume V du réseau qui passe de P1 à P2 en t :
                           Q = ``pressure_factor`` V (P1 - P2)/(P_amb t)          air libre, à la pression P1

Le facteur 1,25 ramène à la pression de service le débit moyen mesuré pendant la chute ; les deux sources le donnent
pour P2 voisin de P1/2.

SOURCES (``references()``) : Saidur 2010, éq. 6 et 7, p. 1142 ; BREF ENE 2009, § 3.7.6, p. 222.

VALIDATION (test/Reference/test_vb144_compressed_air_leaks.py), calculé / publié
    BREF ENE 2009, p. 223 (50 kW pendant 3000 h, 20 % de fuites) : 30 000 / 30 000 kWh/an.
    AUCUN EXEMPLE CHIFFRÉ publié pour la chute de pression : seules les deux équations, identiques, sont reprises.
    Vérification indépendante : vidange d'un réservoir isotherme par un col sonique de surface connue, 8 à 4,5 bar abs.
    La formule rend 95 % du débit réel à P1 ; sans le facteur 1,25, 76 %.

LIMITES
    * Température du réseau constante ; débit d'air libre à la température du réseau.
    * Chute limitée : P2 entre 0,4 et 0,95 P1 en pression effective, sinon refus (le facteur 1,25 n'a plus de sens).
"""
from ThermodynamicCycles._interface_model import SECONDS_PER_HOUR, InterfaceModel
from ThermodynamicCycles.results_frame import vider_si_refus


class Object(InterfaceModel):
    INTERFACE = {
        'titre': "Essai de fuites d'air comprimé",
        'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 't_on', 'l': 'Durée totale en marche (marche_arret)', 'u': 's', 'defaut': None},
            {'k': 't_off', 'l': "Durée totale à l'arrêt (marche_arret)", 'u': 's', 'defaut': None},
            {'k': 'Q_compressor', 'l': 'Débit du compresseur, air libre', 'u': 'm3/h', 'defaut': None},
            {'k': 'V_system', 'l': 'Volume du réseau et des réservoirs (chute_pression)', 'u': 'm3', 'defaut': None},
            {'k': 'P1', 'l': 'Pression absolue initiale (chute_pression)', 'u': 'Pa', 'defaut': None},
            {'k': 'P2', 'l': 'Pression absolue finale (chute_pression)', 'u': 'Pa', 'defaut': None},
            {'k': 't_drop', 'l': 'Durée de la chute (chute_pression)', 'u': 's', 'defaut': None},
            {'k': 'pressure_factor', 'l': 'Facteur de retour à la pression de service', 'u': '', 'defaut': 1.25},
            {'k': 'P_amb', 'l': 'Pression atmosphérique', 'u': 'Pa', 'defaut': 101325.0},
            {'k': 'P_electric', 'l': 'Puissance électrique du compresseur en charge', 'u': 'W', 'defaut': None},
            {'k': 'hours', 'l': 'Durée annuelle sous pression', 'u': 'h', 'defaut': 8760.0},
        ],
        'choix': [{'k': 'method', 'l': 'Essai', 'options': ['marche_arret', 'chute_pression'],
                   'defaut': 'marche_arret'}],
        'resultats': [
            {'k': 'leak_fraction', 'l': 'Fuites, part du débit du compresseur', 'u': ''},
            {'k': 'leak_free_air', 'l': 'Débit de fuite, air libre', 'u': 'm3/h'},
            {'k': 'energy_year', 'l': 'Énergie électrique perdue par an', 'u': 'kWh'},
        ],
    }

    @vider_si_refus
    def calculate(self):
        self._start()
        self._not_negative('hours')
        if self.Q_compressor is not None:
            self._positive('Q_compressor')
        if self.method == 'marche_arret':
            self._positive('t_on')
            self._not_negative('t_off')
            self.leak_fraction = self.t_on / (self.t_on + self.t_off)
            if self.Q_compressor is not None:
                self.leak_free_air = self.leak_fraction * self.Q_compressor
        else:
            self._positive('V_system', 'P1', 'P2', 't_drop', 'P_amb', 'pressure_factor')
            ratio = (self.P2 - self.P_amb) / (self.P1 - self.P_amb) if self.P1 > self.P_amb else None
            if ratio is None or not 0.4 <= ratio <= 0.95:
                raise ValueError("chute de pression : P2 effective entre 0,4 et 0,95 fois P1 effective attendue (les "
                                 "sources visent la moitié)")
            q = self.pressure_factor * self.V_system * (self.P1 - self.P2) / (self.P_amb * self.t_drop)
            self.leak_free_air = q * SECONDS_PER_HOUR
            if self.Q_compressor is not None:
                self.leak_fraction = self.leak_free_air / self.Q_compressor
        if self.P_electric is not None and self.leak_fraction is not None:
            self._positive('P_electric')
            self.energy_year = self.leak_fraction * self.P_electric * self.hours / 1000
        self._publish()


def references():
    from ThermodynamicCycles.References import cite
    return [cite('saidur_2010', page='1142', note='éq. 6 et 7'),
            cite('ec_bref_ene_2009', section='3.7.6', page='222 et 223', note='essais de fuites')]
