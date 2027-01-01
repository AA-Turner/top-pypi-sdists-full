# -*- coding: utf-8 -*-
"""Câble ou jeu de barres en service : pertes Joule et chute de tension (COMPORTEMENT).

Par conducteur actif, R et X donnés pour toute la longueur :

    triphasé            pertes = 3 R I²     dU = racine(3) I (R cos phi + X sin phi)
    monophasé, continu  pertes = 2 R I²     dU = 2 I (R cos phi + X sin phi)

(en triphasé, dU = (P R + Q X) / U, éq. 7.4 de Ma et Bai). R vient, dans l'ordre :
de `R_ohm` imposée, de `resistivite_ohm_m` x L / S, ou de la résistance
linéique maximale du tableau 13 de Pays (NF C 32-013), portée à la
température de l'âme : R = R20 [1 + alpha (T - 20)] (1 + majoration_ca), éq. 16.

SOURCES : Pays 1994, D 4 520, tableau 13 et éq. 16 p. 22-23, tableau 1 (cuivre
et aluminium) p. 4 ; Ma et Bai 2018, éq. 7.4 p. 166.

HYPOTHÈSES ET LIMITES
* Régime équilibré, sans harmoniques ; conducteur neutre non chargé.
* L'intensité admissible est une DONNÉE, lue par exemple dans
  `Electrical.AdmissibleCurrent`. Sans elle, `intensite_admise` reste None (non vérifié).
* La réactance est à donner (`X_ohm_km` = 0 pour la négliger explicitement).
* Effets de peau et de proximité négligés sous 630 mm² (Pays p. 23) ; à partir
  de 630 mm² en alternatif, `majoration_ca` est exigée.
* Jeu de barres : même calcul avec `R_ohm` et X imposés ; aucun exemple publié
  de jeu de barres n'a été trouvé.

VALIDATION (test/Reference/test_vb110_electrique.py, 22/12/2026)
----------------------------------------------------------------
Calculé / publié :
  Ma et Bai 2018, Example 7.1 p. 165-166 (0,2 et 0,15 ohm) :
    46,6 A : pertes 1302,9 / 1302,9 W ; 22,826 kW, cos phi 0,744 : dU 19,6 / 19,6 V ;
    après 20 kvar : pertes 755,5 / 756,2 W ; dU 11,9 / 11,9 V.
  Sumper et Baggini 2012, Example 2 p. 384 (400 V, 55 m/(ohm.mm²), 4 lignes) :
    pertes dues à P : 958,8 ; 167,0 ; 789,0 ; 954,5 W, à 0,01 % des valeurs publiées.
  Krarti 2011, Example 5.6 p. 5-30 : 197,6 / 197,6 W et 123,9 / 123,9 W. Le livre
    compte 400 pieds de fil en tout : R par conducteur = la moitié.
  Pays 1994, tableau 12 p. 22, cinq câbles de 63 à 225 kV : pertes par phase à 1,0 %.
La correction de température n'a pas d'exemple publié exploitable (tableau 12 :
effets de peau mêlés) : seules ses constantes sont sourcées.
"""
import math

from ThermodynamicCycles.References import cite
from ThermodynamicCycles.results_frame import build_df, vider_si_refus

#: R20 maximale (ohm/km), courant continu à 20 °C, Pays 1994 tableau 13 p. 23 (cuivre : brins nus)
R20_OHM_KM = {
    'cuivre': {1.5: 12.1, 2.5: 7.41, 4: 4.61, 6: 3.08, 10: 1.83, 16: 1.15, 25: 0.727, 35: 0.524, 50: 0.387,
               95: 0.193, 150: 0.124, 240: 0.0754, 400: 0.0470, 630: 0.0283, 800: 0.0221, 1000: 0.0176,
               1200: 0.0151, 1600: 0.0113, 2000: 0.0090},
    'aluminium': {4: 7.41, 6: 4.61, 10: 3.08, 16: 1.91, 25: 1.20, 35: 0.868, 50: 0.641, 95: 0.320, 150: 0.206,
                  240: 0.125, 400: 0.0778, 630: 0.0469, 800: 0.0367, 1000: 0.0291, 1200: 0.0247, 1600: 0.0186,
                  2000: 0.0149},
}
#: (résistivité à 20 °C en ohm.m, coefficient de température en 1/K), Pays 1994 tableau 1 p. 4
METAUX = {'cuivre': (1.7241e-8, 3.93e-3), 'aluminium': (2.8264e-8, 4.03e-3)}
#: section à partir de laquelle l'effet de peau n'est plus négligeable (mm²), Pays 1994 p. 23
SECTION_EFFET_PEAU = 630.0
#: système -> (conducteurs actifs, coefficient de la chute de tension)
SYSTEMES = {'triphase': (3, math.sqrt(3.0)), 'monophase': (2, 2.0), 'continu': (2, 2.0)}


def _positif(nom, valeur, zero_admis=False):
    """Refuse une donnée absente, non finie ou hors domaine, en la nommant."""
    if valeur is None:
        raise ValueError(f"{nom} est requis (sans valeur par défaut)")
    v = float(valeur)
    if not math.isfinite(v) or v < 0 or (v == 0 and not zero_admis):
        raise ValueError(f"{nom} doit être {'>= 0' if zero_admis else '> 0'}, reçu {valeur!r}")


def references():
    return [cite('pays_1994_d4520', table='1, 12, 13', page='4, 22-23', note='éq. 16'),
            cite('ma_bai_2018', chapter='7', page='165-167', note='Example 7.1, éq. 7.4'),
            cite('sumper_baggini_2012', chapter='13', table='13.1', page='384-386', note='Example 2'),
            cite('krarti_2011', chapter='5', page='5-30', note='Example 5.6')]


def courant(systeme, P_kW, U_V, cos_phi):
    """Courant de ligne (A) d'une charge."""
    return P_kW * 1000.0 / ((math.sqrt(3.0) if systeme == 'triphase' else 1.0) * U_V * cos_phi)


def controler_systeme(systeme, cos_phi):
    if systeme not in SYSTEMES:
        raise ValueError(f"système {systeme!r} inconnu ({', '.join(SYSTEMES)})")
    if not 0.0 < cos_phi <= 1.0:
        raise ValueError(f"cos_phi dans ]0 ; 1] attendu (reçu {cos_phi!r})")
    if systeme == 'continu' and cos_phi != 1.0:
        raise ValueError("en courant continu, cos_phi vaut 1")


class Cable:
    """Liaison (câble ou jeu de barres) traversée par un courant connu."""

    INTERFACE = {
        'titre': 'Câble : pertes Joule et chute de tension', 'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'U_V', 'l': 'Tension (entre phases en triphasé)', 'u': 'V', 'defaut': 400.0},
            {'k': 'P_kW', 'l': 'Puissance active transitée (vide si courant donné)', 'u': 'kW', 'defaut': None},
            {'k': 'I_A', 'l': 'Courant (vide si puissance donnée)', 'u': 'A', 'defaut': None},
            {'k': 'cos_phi', 'l': 'Facteur de puissance', 'u': '', 'defaut': 1.0},
            {'k': 'longueur_m', 'l': 'Longueur de la liaison (aller seul)', 'u': 'm', 'defaut': None},
            {'k': 'section_mm2', 'l': "Section de l'âme", 'u': 'mm2', 'defaut': None},
            {'k': 'T_ame_degC', 'l': "Température de l'âme", 'u': '°C', 'defaut': None},
            {'k': 'X_ohm_km', 'l': 'Réactance linéique (0 pour la négliger)', 'u': 'ohm/km', 'defaut': None},
            {'k': 'majoration_ca', 'l': 'Effets de peau et de proximité (Ys + Yp)', 'u': '', 'defaut': None},
            {'k': 'resistivite_ohm_m', 'l': 'Résistivité imposée, à chaud', 'u': 'ohm.m', 'defaut': None},
            {'k': 'R_ohm', 'l': "Résistance imposée d'un conducteur", 'u': 'ohm', 'defaut': None},
            {'k': 'X_ohm', 'l': "Réactance imposée d'un conducteur", 'u': 'ohm', 'defaut': None},
            {'k': 'I_admissible_A', 'l': 'Intensité admissible (norme ou fabricant)', 'u': 'A', 'defaut': None},
            {'k': 'heures_an', 'l': 'Heures par an à ce courant', 'u': 'h', 'defaut': None},
        ],
        'choix': [
            {'k': 'systeme', 'l': 'Réseau', 'options': ['triphase', 'monophase', 'continu'], 'defaut': 'triphase'},
            {'k': 'metal', 'l': 'Métal', 'options': ['cuivre', 'aluminium'], 'defaut': 'cuivre'},
        ],
        'resultats': [
            {'k': 'courant_A', 'l': 'Courant', 'u': 'A'},
            {'k': 'R_conducteur_ohm', 'l': "Résistance d'un conducteur", 'u': 'ohm'},
            {'k': 'pertes_W', 'l': 'Pertes Joule', 'u': 'W'},
            {'k': 'dU_V', 'l': 'Chute de tension', 'u': 'V'},
            {'k': 'dU_pct', 'l': 'Chute de tension', 'u': '%'},
            {'k': 'pertes_kWh_an', 'l': 'Pertes annuelles', 'u': 'kWh'},
            {'k': 'intensite_admise', 'l': "Courant sous l'intensité admissible", 'u': ''},
        ],
    }

    def __init__(self):
        self.Timestamp = None
        self.systeme, self.metal = 'triphase', 'cuivre'
        self.U_V, self.cos_phi = 400.0, 1.0
        self.P_kW = self.I_A = None
        self.longueur_m = self.section_mm2 = self.T_ame_degC = None
        self.X_ohm_km = self.majoration_ca = self.resistivite_ohm_m = None
        self.R_ohm = self.X_ohm = None
        self.I_admissible_A = self.heures_an = None
        self.courant_A = self.R_conducteur_ohm = self.X_conducteur_ohm = None
        self.pertes_W = self.dU_V = self.dU_pct = self.pertes_kWh_an = self.intensite_admise = None
        self.df = []

    def _resistance(self):
        if self.R_ohm is not None:
            _positif('R_ohm', self.R_ohm)
            return self.R_ohm
        _positif('longueur_m', self.longueur_m)
        _positif('section_mm2', self.section_mm2)
        if self.resistivite_ohm_m is not None:
            _positif('resistivite_ohm_m', self.resistivite_ohm_m)
            R = self.resistivite_ohm_m * self.longueur_m / (self.section_mm2 * 1e-6)
        else:
            if self.metal not in METAUX:
                raise ValueError(f"métal {self.metal!r} inconnu ({', '.join(METAUX)})")
            table = R20_OHM_KM[self.metal]
            if self.section_mm2 not in table:
                raise ValueError(f"section {self.section_mm2:g} mm² absente du tableau 13 ({self.metal}) : "
                                 "donner resistivite_ohm_m ou R_ohm")
            if self.T_ame_degC is None:
                raise ValueError("T_ame_degC exigée : la résistance dépend de la température de l'âme")
            R = (table[self.section_mm2] * self.longueur_m / 1000.0
                 * (1.0 + METAUX[self.metal][1] * (self.T_ame_degC - 20.0)))
        if self.systeme != 'continu':
            if self.majoration_ca is not None:
                _positif('majoration_ca', self.majoration_ca, zero_admis=True)
                R *= 1.0 + self.majoration_ca
            elif self.section_mm2 >= SECTION_EFFET_PEAU:
                raise ValueError("à partir de 630 mm² en alternatif, donner majoration_ca (effets de peau et de "
                                 "proximité, CEI 287)")
        return R

    def _reactance(self):
        if self.systeme == 'continu':
            return 0.0
        if self.X_ohm is not None:
            _positif('X_ohm', self.X_ohm, zero_admis=True)
            return self.X_ohm
        if self.X_ohm_km is None:
            raise ValueError("réactance exigée en alternatif : donner X_ohm_km ou X_ohm (0 pour la négliger)")
        _positif('X_ohm_km', self.X_ohm_km, zero_admis=True)
        if self.X_ohm_km == 0.0:
            return 0.0
        _positif('longueur_m', self.longueur_m)
        return self.X_ohm_km * self.longueur_m / 1000.0

    @vider_si_refus
    def calculate(self):
        controler_systeme(self.systeme, self.cos_phi)
        _positif('U_V', self.U_V)
        if (self.P_kW is None) == (self.I_A is None):
            raise ValueError("donner la puissance P_kW ou le courant I_A, pas les deux")
        if self.I_A is not None:
            _positif('I_A', self.I_A)
            self.courant_A = self.I_A
        else:
            _positif('P_kW', self.P_kW)
            self.courant_A = courant(self.systeme, self.P_kW, self.U_V, self.cos_phi)
        n, k = SYSTEMES[self.systeme]
        R, X, I = self._resistance(), self._reactance(), self.courant_A
        dU = k * I * (R * self.cos_phi + X * math.sqrt(1.0 - self.cos_phi ** 2))
        if dU >= self.U_V:
            raise ValueError(f"chute de tension de {dU:.0f} V pour {self.U_V:.0f} V : liaison impossible")
        self.R_conducteur_ohm, self.X_conducteur_ohm = R, X
        self.pertes_W = n * R * I ** 2
        self.dU_V, self.dU_pct = dU, 100.0 * dU / self.U_V
        self.pertes_kWh_an = None
        if self.heures_an is not None:
            if not 0.0 <= self.heures_an <= 8784.0:
                raise ValueError("heures_an entre 0 et 8784 attendu")
            self.pertes_kWh_an = self.pertes_W * self.heures_an / 1000.0
        self.intensite_admise = None
        if self.I_admissible_A is not None:
            _positif('I_admissible_A', self.I_admissible_A)
            self.intensite_admise = I <= self.I_admissible_A
        self.df = build_df(self, {
            'Courant (A)': I, 'Résistance par conducteur (ohm)': R, 'Réactance par conducteur (ohm)': X,
            'Pertes Joule (W)': self.pertes_W, 'Chute de tension (V)': dU, 'Chute de tension (%)': self.dU_pct,
            'Pertes annuelles (kWh)': self.pertes_kWh_an, 'Intensité admise': self.intensite_admise})
        return self.df
