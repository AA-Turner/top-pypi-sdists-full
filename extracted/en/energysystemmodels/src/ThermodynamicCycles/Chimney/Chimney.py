# -*- coding: utf-8 -*-
"""Cheminée à tirage naturel (COMPORTEMENT) : hauteur, diamètre et débit donnés -> dépression disponible.

    Dt = 0,03413 B H (1/To - 1/Tm)          tirage théorique                       (éq. 7)
    dp = k rho_m V^2 / 2,  k = kf + F L / d pertes de charge                        (éq. 9, 15, 17)
    Da = Dt - dp (+ Db, surpression d'un ventilateur)   dépression au raccordement  (éq. 10, table 8)

Da > 0 : la cheminée aspire l'appareil. Da < 0 : l'appareil ou un ventilateur doit pousser.
Si une masse volumique est imposée (fumées ou air), Dt = g H (rho_air - rho_fumées).

SOURCES : ASHRAE Handbook, HVAC Systems and Equipment 2008 (SI), ch. 34, p. 34.4 à 34.17 ;
Ganapathy, Industrial Boilers and HRSG 2003, Q7.35 (frottement en 0,316 Re^-0,25).

HYPOTHÈSES ET LIMITES
* Fumées assimilées à l'air de même température (éq. 4) sauf masse volumique imposée.
* ``T_fumees_degC`` est la température MOYENNE. Si c'est celle d'entrée, donner ``Cu``,
  multiplicateur de l'écart à l'ambiance lu sur la Fig. 3 ; il n'est pas calculé ici.
* Air calme, une seule section. Ni vent, ni condensation, ni dispersion du panache.
* Effet Venturi des tés, clapet et plusieurs appareils à régimes différents non traités.

VALIDATION (test/Reference/test_ashrae_2008_cheminee.py) : calculé / publié
    Ex. 1 p. 34.12 (gaz, 600 mm, 30 m) : Dt 131,1 / 131 Pa ; k 4,15 / 4,15 ; V 9,01 / 9,01 m/s ;
        Q 2,548 / 2,55 m3/s ; bilan nul à 0,1 Pa près au débit publié.
    Ex. 2 p. 34.13 et 34.14 (incinérateur, 2400 m), 460 mm : V 21,37 / 21,4 ; k 3,646 / 3,65 ;
        dp 241,9 / 243 Pa ; 610 mm : V 13,85 / 13,86 ; k 3,389 / 3,39 ; dp 82,9 / 83,0 Pa.
    Tables 2 (7 valeurs de M) à 0,0015 kg/MJ et 6 (9 tirages) à 0,25 Pa/m.
    Ganapathy Q7.35 (48 in, 50 ft) : Dt 0,284 / 0,285 ; dp 0,046 / 0,048 ; net 0,238 / 0,237 in. d'eau.
        dp : -4 %, la source arrondit f = 0,0116 à 0,012.
    ÉCART DÉCLARÉ, ex. 2 : la source juge 460 mm impossible « quelle que soit la hauteur » en divisant
        toutes les pertes, tés compris, par la longueur. Avec ses équations, 67 m suffisent.
"""
import math

from ThermodynamicCycles.results_frame import build_df, vider_si_refus

G = 9.80665
#: éq. 7 et 4 (SI) de la source
C_TIRAGE, C_RHO = 0.03413, 0.00348
#: kg de fumées par MJ : M = a (b + c / %CO2 sec), table 1 p. 34.4
FUMEES_PAR_MJ = {
    'gaz_naturel': (0.303, 0.159, 10.72), 'GPL': (0.304, 0.144, 12.61), 'fioul_domestique': (0.31, 0.12, 14.4),
    'fioul_lourd': (0.31, 0.12, 15.8), 'charbon_bitumineux': (0.327, 0.11, 18.2), 'bois': (0.30, 0.16, 19.7)}


class ChimneyError(ValueError):
    """Donnée impossible pour une cheminée."""


def fumees_par_MJ(combustible, CO2_pct):
    """Masse de fumées par MJ de combustible brûlé (kg/MJ), CO2 en % sur fumées sèches (table 1)."""
    if combustible not in FUMEES_PAR_MJ:
        raise ChimneyError('combustible %r inconnu : %s' % (combustible, ', '.join(FUMEES_PAR_MJ)))
    if not 0 < CO2_pct < 100:
        raise ChimneyError('CO2 entre 0 et 100 % exigé')
    a, b, c = FUMEES_PAR_MJ[combustible]
    return a * (b + c / CO2_pct)


def masse_volumique(T_degC, B_Pa):
    """Masse volumique (kg/m3) des fumées ou de l'air, éq. 4."""
    return C_RHO * B_Pa / (T_degC + 273.15)


def tirage_theorique(H_m, T_air_degC, T_fumees_degC, B_Pa=101325.0, rho_fumees=None, rho_air=None):
    """Tirage théorique (Pa) ; négatif si les fumées sont plus denses que l'air."""
    if rho_fumees is None and rho_air is None:
        return C_TIRAGE * B_Pa * H_m * (1 / (T_air_degC + 273.15) - 1 / (T_fumees_degC + 273.15))
    ra = masse_volumique(T_air_degC, B_Pa) if rho_air is None else rho_air
    rf = masse_volumique(T_fumees_degC, B_Pa) if rho_fumees is None else rho_fumees
    return G * H_m * (ra - rf)


def perte_de_charge(w, d, L_m, kf, rho, F=0.033, mu=None):
    """(dp Pa, V m/s, k, F) ; F = None applique 0,316 Re^-0,25 (mu exigée)."""
    V = 4 * w / (math.pi * rho * d * d)
    if F is None:
        if not (mu and mu > 0):
            raise ChimneyError('mu (Pa.s) exigée quand F est calculé par Reynolds')
        F = 0.316 / (4 * w / (math.pi * d * mu)) ** 0.25
    k = kf + F * L_m / d
    return k * rho * V * V / 2, V, k, F


class Object:
    # Interface déclarée (energysystemmodels.interface) : purement descriptive, sans effet sur le calcul.
    INTERFACE = {
        'titre': 'Cheminée à tirage naturel', 'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'F_fumees_kg_s', 'l': 'Débit de fumées', 'u': 'kg/s', 'defaut': None},
            {'k': 'T_fumees_degC', 'l': 'Température moyenne des fumées', 'u': '°C', 'defaut': None},
            {'k': 'Cu', 'l': "Multiplicateur de l'écart de température (Fig. 3)", 'u': '-', 'defaut': 1.0},
            {'k': 'T_air_degC', 'l': 'Température extérieure', 'u': '°C', 'defaut': 15.0},
            {'k': 'B_Pa', 'l': 'Pression atmosphérique locale', 'u': 'Pa', 'defaut': 101325.0},
            {'k': 'H_m', 'l': 'Hauteur au-dessus du raccordement', 'u': 'm', 'defaut': None},
            {'k': 'd_m', 'l': 'Diamètre intérieur', 'u': 'm', 'defaut': None},
            {'k': 'L_raccordement_m', 'l': 'Longueur du conduit de raccordement', 'u': 'm', 'defaut': 0.0},
            {'k': 'kf', 'l': 'Coefficient de perte des accidents (table 9)', 'u': '-', 'defaut': 0.0},
            {'k': 'F', 'l': 'Coefficient de frottement (vide = 0,316 Re^-0,25)', 'u': '-', 'defaut': 0.033},
            {'k': 'mu_Pa_s', 'l': 'Viscosité des fumées (si F vide)', 'u': 'Pa.s', 'defaut': None},
            {'k': 'Db_Pa', 'l': "Surpression d'un ventilateur", 'u': 'Pa', 'defaut': 0.0},
            {'k': 'rho_fumees', 'l': 'Masse volumique des fumées imposée', 'u': 'kg/m3', 'defaut': None},
            {'k': 'rho_air', 'l': "Masse volumique de l'air imposée", 'u': 'kg/m3', 'defaut': None},
        ],
        'resultats': [
            {'k': 'Dt_Pa', 'l': 'Tirage théorique', 'u': 'Pa'},
            {'k': 'dp_Pa', 'l': 'Pertes de charge', 'u': 'Pa'},
            {'k': 'Da_Pa', 'l': 'Dépression disponible au raccordement', 'u': 'Pa'},
            {'k': 'V_m_s', 'l': 'Vitesse des fumées', 'u': 'm/s'},
            {'k': 'Q_m3_s', 'l': 'Débit-volume', 'u': 'm3/s'},
            {'k': 'k_total', 'l': 'Coefficient de perte total', 'u': '-'},
        ],
    }

    def __init__(self):
        self.Timestamp = None
        self.F_fumees_kg_s = self.T_fumees_degC = self.H_m = self.d_m = None
        self.Cu, self.T_air_degC, self.B_Pa = 1.0, 15.0, 101325.0
        self.L_raccordement_m, self.kf, self.F, self.mu_Pa_s, self.Db_Pa = 0.0, 0.0, 0.033, None, 0.0
        self.rho_fumees = self.rho_air = None
        self.df = []

    @vider_si_refus
    def calculate(self):
        for nom in ('F_fumees_kg_s', 'H_m', 'd_m', 'B_Pa'):
            v = getattr(self, nom)
            if v is None or not v > 0:
                raise ChimneyError('%s strictement positif exigé (reçu %r)' % (nom, v))
        if self.T_fumees_degC is None or not 0 < self.Cu <= 1:
            raise ChimneyError('T_fumees_degC et 0 < Cu <= 1 exigés')
        if self.L_raccordement_m < 0 or self.kf < 0:
            raise ChimneyError('longueur et kf positifs ou nuls exigés')
        self.Tm_degC = Tm = self.T_air_degC + self.Cu * (self.T_fumees_degC - self.T_air_degC)
        self.rho_m = rho = masse_volumique(Tm, self.B_Pa) if self.rho_fumees is None else self.rho_fumees
        self.Dt_Pa = tirage_theorique(self.H_m, self.T_air_degC, Tm, self.B_Pa, self.rho_fumees, self.rho_air)
        self.dp_Pa, self.V_m_s, self.k_total, self.F_utilise = perte_de_charge(
            self.F_fumees_kg_s, self.d_m, self.H_m + self.L_raccordement_m, self.kf, rho, self.F, self.mu_Pa_s)
        self.Q_m3_s = self.F_fumees_kg_s / rho
        self.Da_Pa = self.Dt_Pa + self.Db_Pa - self.dp_Pa
        self.df = build_df(self, {
            'Température moyenne (°C)': Tm, 'Masse volumique (kg/m3)': rho, 'Vitesse (m/s)': self.V_m_s,
            'Débit-volume (m3/s)': self.Q_m3_s, 'k (-)': self.k_total, 'Tirage théorique (Pa)': self.Dt_Pa,
            'Pertes de charge (Pa)': self.dp_Pa, 'Dépression disponible (Pa)': self.Da_Pa})


def references():
    from ThermodynamicCycles.References import cite
    return [cite('ashrae_hvac_systems_equipment_2008', chapter=34, table='1, 7, 8, 9', page='34.4 à 34.17',
                 note='éq. 4, 7, 9, 10, 15, 17, 19 ; exemples 1 à 6'),
            cite('ganapathy_2003', section='Q7.35', note='tirage net')]
