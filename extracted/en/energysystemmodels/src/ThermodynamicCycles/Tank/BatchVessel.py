"""BatchVessel -- mise en température d'une charge en cuve (COMPORTEMENT).

Cuve de masse M chauffée ou refroidie par une double enveloppe, un serpentin
ou un échangeur externe sur boucle de recirculation. Le matériel (U, A) est
connu ; on cherche la durée pour atteindre une température, ou la température
atteinte après une durée donnée. Le dimensionnement de la surface est dans
``BatchVesselDesign``.

Charge AGITÉE (une température) :

    M c dt/dtheta = G (T1 - t)   ->   ln[(T1 - t1)/(T1 - t2)] = G theta/(M c)

G (W/K) rapporte la puissance à l'écart entre l'ENTRÉE du fluide caloporteur
et la charge. Toutes les équations de Kern 1950 ch. 18 s'y ramènent :

    enveloppe ou serpentin, milieu isotherme     G = UA             (18.5, 18.7)
    enveloppe ou serpentin, milieu non isotherme G = WC (1-e^-UA/WC) (18.9, 18.11)
    échangeur externe, milieu isotherme          G = wc (1-e^-UA/wc) (18.13, 18.14)
    échangeur externe contre-courant             G = eps Cmin       (18.16, 18.17)
    échangeur externe 1-2                        G = S wc           (18.24-18.26)
    échangeur externe 2-4                        G = S wc           (18.31, 18.32)

L'efficacité eps est celle de ``HEX.TwoStreamSteadyHEX.effectiveness``
(réutilisée) ; seule la 2-4 est résolue ici.

Charge NON AGITÉE (cuve haute, échangeur externe) : la charge passe en bloc
dans l'échangeur, t(n+1) = t(n) + S (T1 - t(n)), durée N M/w (18.33 à 18.38) ;
la fraction du dernier passage est interpolée linéairement, comme Kern p. 637.

HYPOTHÈSES de Kern (p. 626) : U, débits et chaleurs massiques constants,
température d'entrée du milieu constante, pas de changement de phase de la
charge, PERTES THERMIQUES NÉGLIGÉES. Inertie de la cuve non comptée.
Milieu isotherme = condensation (chauffe) ou évaporation (refroidissement) à
la saturation sous Inlet.P, sans désurchauffe ni sous-refroidissement dans U.

VALIDATION (test/Reference/test_kern_1950_cuve_discontinue.py, 22/12/2026)
-------------------------------------------------------------------------
Kern, *Process Heat Transfer* (1950), Example 18.1 p. 635-637 (relu sur
l'image de la page) : 55 000 lb de benzène de 100 à 300 °F, huile à 400 °F,
U = 50 Btu/(h.ft2.°F), 400 ft2. Durée calculée / publiée :
  contre-courant 5,21 / 5,18 h (+0,5 %) ; 2-4 : 5,36 / 5,33 h (+0,5 %) ;
  non agitée 4,45 / 4,44 h (3,24 / 3,23 passages) ; 1-2 : 5,86 / 5,63 h
  (+4,1 %).
ÉCART DU 1-2, DOCUMENTÉ : erreur de calcul de Kern. Avec ses propres valeurs
(K7 = 33,1 ; R = 3,20), son éq. 18.24 donne S = 0,2577 et non 0,266 imprimé
p. 636 ; la classe donne 0,2576. Les autres écarts sont des arrondis.
Les équations 18.5 et 18.9 (enveloppe et serpentin) n'ont pas d'exemple
chiffré dans l'ouvrage : vérifiées par intégration numérique du bilan.
"""
import math

import pandas as pd
from scipy.optimize import brentq

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.HEX.TwoStreamSteadyHEX import effectiveness
from ThermodynamicCycles.References import cite
from ThermodynamicCycles.results_frame import vider_si_refus

CITATION = cite('kern_1950', chapter='18', page='626-637')

DISPOSITIONS = ('interne', 'externe_contre_courant', 'externe_1_2', 'externe_2_4')


def _positif(nom, valeur):
    if valeur is None or not math.isfinite(valeur) or valeur <= 0.0:
        raise ValueError("%s doit être un nombre strictement positif (reçu %r)." % (nom, valeur))
    return float(valeur)


def efficacite_2_4(UA, C_boucle, C_milieu):
    """S = (t' - t)/(T1 - t) d'un échangeur 2-4, Kern 1950 éq. 18.31-18.32 p. 633.

    Équation implicite, résolue par Brent sur ]0, min(1, 1/R)[ : écrite sous la
    forme croissante en S, elle n'y a qu'une racine.
    """
    R = C_boucle / C_milieu
    racine = math.sqrt(R * R + 1.0)
    k = math.exp(-UA / (2.0 * C_boucle) * racine)      # 1/K8 : pas de dépassement à grand UA

    def f(S):
        return (S * ((1.0 - k) * (R + 1.0) + (1.0 + k) * racine)
                - 2.0 * (1.0 - k) * (1.0 + math.sqrt(max((1.0 - S) * (1.0 - R * S), 0.0))))
    return brentq(f, 0.0, min(1.0, 1.0 / R), xtol=1e-14, rtol=1e-13)


def conductance_charge(UA, disposition='interne', C_milieu=None, C_boucle=None):
    """G (W/K) tel que la puissance reçue par la charge vaut G (T1 - t).

    ``C_milieu`` = W C du fluide caloporteur (W/K), None s'il est isotherme ;
    ``C_boucle`` = w c de la recirculation (W/K), exigé en échangeur externe.
    """
    UA = _positif('UA', UA)
    if disposition not in DISPOSITIONS:
        raise ValueError("disposition %r inconnue (admises : %s)." % (disposition, ', '.join(DISPOSITIONS)))
    if C_milieu is not None:
        C_milieu = _positif('C_milieu', C_milieu)
    if disposition == 'interne':
        if C_milieu is None:
            return UA
        return C_milieu * effectiveness(UA / C_milieu, 0.0)
    C_boucle = _positif('C_boucle (débit de recirculation x chaleur massique)', C_boucle)
    if C_milieu is None:                              # toute disposition : même expression (Kern p. 628)
        return C_boucle * effectiveness(UA / C_boucle, 0.0)
    if disposition == 'externe_2_4':
        return C_boucle * efficacite_2_4(UA, C_boucle, C_milieu)
    c_min, c_max = min(C_boucle, C_milieu), max(C_boucle, C_milieu)
    arrangement = 'counterflow' if disposition == 'externe_contre_courant' else 'shell_and_tube_1_2'
    return c_min * effectiveness(UA / c_min, c_min / c_max, arrangement)


def _verifier_cible(T_milieu, T_init, T_cible):
    if T_cible == T_init:
        raise ValueError("température cible égale à la température initiale : rien à calculer.")
    if (T_milieu - T_init) * (T_cible - T_init) <= 0.0 or (T_milieu - T_cible) * (T_cible - T_init) <= 0.0:
        raise ValueError(
            "cible %.2f inatteignable depuis %.2f avec un milieu entrant à %.2f : la charge tend vers la "
            "température d'entrée du milieu sans jamais l'atteindre." % (T_cible, T_init, T_milieu))


def duree_agitee(G, M, cp, T_milieu, T_init, T_cible):
    """Durée (s) d'une charge agitée, Kern éq. 18.5 et suivantes."""
    _verifier_cible(T_milieu, T_init, T_cible)
    return M * cp / G * math.log((T_milieu - T_init) / (T_milieu - T_cible))


def temperature_agitee(G, M, cp, T_milieu, T_init, duree):
    """Température atteinte après ``duree`` (s), charge agitée."""
    return T_milieu - (T_milieu - T_init) * math.exp(-G * duree / (M * cp))


def passages_non_agitee(S, T_milieu, T_init, T_cible):
    """Nombre (fractionnaire) de passages N, Kern éq. 18.33/18.37 et p. 637."""
    _verifier_cible(T_milieu, T_init, T_cible)
    if S >= 1.0:
        return (T_cible - T_init) / (T_milieu - T_init)
    n = math.log((T_milieu - T_cible) / (T_milieu - T_init)) / math.log(1.0 - S)
    entier = math.floor(n + 1e-12)
    debut = T_milieu - (T_milieu - T_init) * (1.0 - S) ** entier
    return entier + (T_cible - debut) / (S * (T_milieu - debut))


def temperature_non_agitee(S, T_milieu, T_init, passages):
    """Température moyenne de la charge après ``passages`` (fractionnaire)."""
    entier = math.floor(passages)
    debut = T_milieu - (T_milieu - T_init) * (1.0 - S) ** entier
    return debut + (passages - entier) * S * (T_milieu - debut)


class Object:
    """Cuve discontinue : le fluide caloporteur traverse Inlet -> Outlet.

    Outlet porte l'état MOYEN de sortie sur la durée calculée.
    """
    # Interface déclarée (energysystemmodels.interface) : purement descriptive, sans effet sur le calcul.
    INTERFACE = {
        'titre': 'Cuve discontinue : mise en température d\'une charge',
        'entrees': ['Inlet'], 'sorties': ['Outlet'],
        'exemple_entrees': [{'fluide': 'Water', 'debit_kg_s': 1.0, 't_c': 90, 'p_bar': 3}],
        'parametres': [
            {'k': 'M_kg', 'l': 'Masse de la charge', 'u': 'kg', 'defaut': 1000.0},
            {'k': 'cp_J_kgK', 'l': 'Chaleur massique de la charge', 'u': 'J/kg/K', 'defaut': 4180.0},
            {'k': 'T_init_degC', 'l': 'Température initiale', 'u': '°C', 'defaut': 20.0},
            {'k': 'T_cible_degC', 'l': 'Température à atteindre (mode durée)', 'u': '°C', 'defaut': 60.0},
            {'k': 'duree_s', 'l': 'Durée imposée (mode température)', 'u': 's', 'defaut': 3600.0},
            {'k': 'U', 'l': "Coefficient global d'échange", 'u': 'W/m2/K', 'defaut': 500.0},
            {'k': 'A_m2', 'l': "Surface d'échange", 'u': 'm2', 'defaut': 3.0},
            {'k': 'F_boucle_kg_s', 'l': 'Débit de recirculation (échangeur externe)', 'u': 'kg/s', 'defaut': None},
            {'k': 'cp_milieu_J_kgK', 'l': 'Chaleur massique du milieu (vide = à l\'entrée)', 'u': 'J/kg/K',
             'defaut': None},
        ],
        'choix': [
            {'k': 'mode', 'l': 'Grandeur cherchée', 'options': ['duree', 'temperature'], 'defaut': 'duree'},
            {'k': 'milieu', 'l': 'Fluide caloporteur', 'options': ['non_isotherme', 'isotherme'],
             'defaut': 'non_isotherme'},
            {'k': 'disposition', 'l': "Surface d'échange",
             'options': ['interne', 'externe_contre_courant', 'externe_1_2', 'externe_2_4'], 'defaut': 'interne'},
            {'k': 'agitee', 'l': 'Charge agitée', 'options': [True, False], 'defaut': True},
        ],
        'resultats': [
            {'k': 'duree_calculee_s', 'l': 'Durée', 'u': 's'},
            {'k': 'T_finale_degC', 'l': 'Température finale de la charge', 'u': '°C'},
            {'k': 'Q_total_J', 'l': 'Chaleur reçue par la charge', 'u': 'J'},
            {'k': 'Q_initial_W', 'l': 'Puissance au démarrage', 'u': 'W'},
            {'k': 'Q_moyen_W', 'l': 'Puissance moyenne', 'u': 'W'},
            {'k': 'F_milieu_pointe_kg_s', 'l': 'Débit de milieu au démarrage', 'u': 'kg/s'},
            {'k': 'F_milieu_moyen_kg_s', 'l': 'Débit moyen de milieu', 'u': 'kg/s'},
        ],
    }

    def __init__(self):
        self.Timestamp = None
        self.Inlet = FluidPort()
        self.Outlet = FluidPort()
        self.mode = 'duree'
        self.milieu = 'non_isotherme'
        self.disposition = 'interne'
        self.agitee = True
        self.M_kg = 1000.0
        self.cp_J_kgK = 4180.0
        self.T_init_degC = 20.0
        self.T_cible_degC = 60.0
        self.duree_s = 3600.0
        self.U = 500.0
        self.A_m2 = 3.0
        self.F_boucle_kg_s = None
        self.cp_milieu_J_kgK = None
        self.T_milieu_degC = None
        self.G_W_K = None
        self.passages = None
        self.duree_calculee_s = None
        self.T_finale_degC = None
        self.Q_total_J = None
        self.Q_initial_W = None
        self.Q_moyen_W = None
        self.F_milieu_pointe_kg_s = None
        self.F_milieu_moyen_kg_s = None
        self.df = []

    @vider_si_refus
    def calculate(self):
        for choix, admis in (('mode', ('duree', 'temperature')), ('milieu', ('isotherme', 'non_isotherme')),
                             ('disposition', DISPOSITIONS)):
            if getattr(self, choix) not in admis:
                raise ValueError("%s %r inconnu (admis : %s)." % (choix, getattr(self, choix), ', '.join(admis)))
        if not self.agitee and self.disposition == 'interne':
            raise ValueError("charge non agitée : Kern ne la traite qu'avec un échangeur externe (éq. 18.33-18.38) ; "
                             "sans agitation, l'échange d'une enveloppe ou d'un serpentin relève de la convection "
                             "naturelle, non modélisée ici.")
        M, cp = _positif('M_kg', self.M_kg), _positif('cp_J_kgK', self.cp_J_kgK)
        UA = _positif('U', self.U) * _positif('A_m2', self.A_m2)
        P, h1, fluide = self.Inlet.P, self.Inlet.h, self.Inlet.fluid
        isotherme = self.milieu == 'isotherme'
        if isotherme:
            C_milieu = None
            h_liq = ThermoPropsSI('H', 'P', P, 'Q', 0, fluide)
            h_vap = ThermoPropsSI('H', 'P', P, 'Q', 1, fluide)
            self.T_milieu_degC = ThermoPropsSI('T', 'P', P, 'Q', 0, fluide) - 273.15
        else:
            debit = _positif('Inlet.F', self.Inlet.F)
            T1_K = ThermoPropsSI('T', 'P', P, 'H', h1, fluide)
            self.T_milieu_degC = T1_K - 273.15
            cp_milieu = self.cp_milieu_J_kgK
            if cp_milieu is None:
                cp_milieu = ThermoPropsSI('CPMASS', 'P', P, 'H', h1, fluide)
            C_milieu = debit * _positif('cp_milieu_J_kgK', cp_milieu)
        C_boucle = None
        if self.disposition != 'interne':
            C_boucle = _positif('F_boucle_kg_s', self.F_boucle_kg_s) * cp
        self.G_W_K = conductance_charge(UA, self.disposition, C_milieu, C_boucle)

        T1, t1 = self.T_milieu_degC, float(self.T_init_degC)
        if self.agitee:
            self.passages = None
            if self.mode == 'duree':
                self.T_finale_degC = float(self.T_cible_degC)
                self.duree_calculee_s = duree_agitee(self.G_W_K, M, cp, T1, t1, self.T_finale_degC)
            else:
                self.duree_calculee_s = _positif('duree_s', self.duree_s)
                self.T_finale_degC = temperature_agitee(self.G_W_K, M, cp, T1, t1, self.duree_calculee_s)
        else:
            S = self.G_W_K / C_boucle
            if self.mode == 'duree':
                self.T_finale_degC = float(self.T_cible_degC)
                self.passages = passages_non_agitee(S, T1, t1, self.T_finale_degC)
                self.duree_calculee_s = self.passages * M / self.F_boucle_kg_s
            else:
                self.duree_calculee_s = _positif('duree_s', self.duree_s)
                self.passages = self.duree_calculee_s * self.F_boucle_kg_s / M
                self.T_finale_degC = temperature_non_agitee(S, T1, t1, self.passages)

        self.Q_total_J = M * cp * (self.T_finale_degC - t1)         # > 0 chauffe, < 0 refroidissement
        self.Q_initial_W = self.G_W_K * (T1 - t1)
        self.Q_moyen_W = self.Q_total_J / self.duree_calculee_s
        if isotherme:
            # chaleur cédée par kg : condensation complète (chauffe) ou évaporation complète (froid)
            dh = h1 - (h_liq if self.Q_total_J > 0 else h_vap)
            if dh * self.Q_total_J <= 0.0:
                raise ValueError("milieu isotherme : l'entrée doit apporter sa chaleur latente (vapeur pour "
                                 "chauffer, liquide pour refroidir) ; enthalpie d'entrée %.0f J/kg." % h1)
            self.F_milieu_pointe_kg_s = self.Q_initial_W / dh
            self.F_milieu_moyen_kg_s = self.Q_moyen_W / dh
            h2 = h1 - dh
        else:
            self.F_milieu_pointe_kg_s = self.F_milieu_moyen_kg_s = debit
            h2 = h1 - self.Q_moyen_W / debit
        self.Outlet.fluid = fluide
        self.Outlet.P = P
        self.Outlet.F = self.F_milieu_moyen_kg_s
        self.Outlet.h = h2
        self.df = pd.DataFrame({'BatchVessel': [
            self.Timestamp, fluide, self.T_milieu_degC, self.G_W_K, self.duree_calculee_s / 3600.0,
            self.T_finale_degC, self.Q_total_J / 3.6e6, self.Q_initial_W / 1000.0, self.Q_moyen_W / 1000.0,
            self.F_milieu_pointe_kg_s, self.F_milieu_moyen_kg_s]},
            index=['Timestamp', 'fluide', 'T_milieu_degC', 'G_W_K', 'duree_h', 'T_finale_degC', 'Q_total_kWh',
                   'Q_initial_kW', 'Q_moyen_kW', 'F_milieu_pointe_kg_s', 'F_milieu_moyen_kg_s'])
