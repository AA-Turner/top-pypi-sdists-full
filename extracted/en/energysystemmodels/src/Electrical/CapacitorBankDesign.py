# -*- coding: utf-8 -*-
"""Batterie de condensateurs d'une installation (DESIGN) : puissance et emplacement.

Étend `Electrical.MotorPFCompensation` (un moteur) à plusieurs départs. La
puissance totale, le courant après compensation et la valeur normalisée viennent
de cette classe ; ce module répartit la compensation entre les départs :

    centralisee        tout au poste principal : les lignes gardent leur réactif
    egale              Qk_i = P_i (tan phi_i - tan phi_visé)
    pertes_minimales   Qk_i = Q_i - (Q_tot - Q_K) R / R_i ,  1/R = somme(1/R_i)  (éq. 13.26-13.27)

Pertes d'une ligne : (P_i² + Q_i²) R_i / U², calculées par `Electrical.Cable`.
Avec un transformateur : rang de résonance parallèle n = racine(S / (ucc Qc)).

SOURCE : Sumper et Baggini 2012, chap. 13, éq. 13.21 à 13.28, Examples 1 à 3,
p. 381 à 390.

HYPOTHÈSES ET LIMITES
* Active et réactive constantes ; réactance des lignes et pertes des
  condensateurs négligées, comme la source.
* Résonance : réactance du transformateur seule, réseau amont infini. Le module
  donne le rang ; il ne calcule ni la self anti-harmonique ni les surtensions.

VALIDATION (test/Reference/test_vb110_electrique.py, 22/12/2026)
----------------------------------------------------------------
Sumper et Baggini 2012, calculé / publié :
  Example 1 p. 382 : 123,9 / 123,93 et 174,6 / 174,61 kvar.
  Example 2 p. 384-386, quatre départs, Q_K = 121,5 / 121,5 kvar :
    egale              18 ; 32,5 ; 24 ; 47 kvar            réactif 459,1 / 459,1 W
    pertes_minimales   25,77 ; 13,44 ; 30,43 ; 51,86 kvar  réactif 324,6 / 324,57 W
    centralisee        réactif 3036,7 / 3036,71 W          total 5906,1 / 5906,07 W
  Example 3 p. 389-390 : rang de résonance 7,13 / 7,13 et 8,47 / 8,47.
Krarti 2011, Example 5.1 p. 5-6 : 267,9 / 268 kvar (500 kW, 0,70 -> 0,90).
Défaut de la source : R = 10,26 milliohm imprimé p. 386, avec des R_i qui ne sont pas
ceux du tableau 13.1 ; les Qk publiés ne sortent qu'avec R = 10,02 (tableau).
"""
import math

from Electrical.Cable import Cable, _positif
from Electrical.MotorPFCompensation import MotorPFCompensation
from ThermodynamicCycles.References import cite
from ThermodynamicCycles.results_frame import build_df, vider_si_refus

REPARTITIONS = ('centralisee', 'egale', 'pertes_minimales')


def references():
    return [cite('sumper_baggini_2012', chapter='13', table='13.1, 13.2', page='381-390', note='Examples 1 à 3'),
            cite('krarti_2011', chapter='5', page='5-6', note='Example 5.1')]


def _tan(cos_phi):
    if not 0.0 < cos_phi <= 1.0:
        raise ValueError(f"facteur de puissance dans ]0 ; 1] attendu (reçu {cos_phi!r})")
    return math.tan(math.acos(cos_phi))


def plage_compensation(P_min_kW, P_max_kW, cos_phi_min, cos_phi_max, cos_phi_vise):
    """(Q_min, Q_max) en kvar d'une charge variable : part fixe et puissance totale (Example 1)."""
    _positif('P_min_kW', P_min_kW)
    if P_max_kW < P_min_kW or cos_phi_max < cos_phi_min:
        raise ValueError("bornes inversées : P_min <= P_max et cos_phi_min <= cos_phi_max attendus")
    if cos_phi_vise < cos_phi_max:
        raise ValueError("facteur de puissance visé inférieur au facteur naturel : rien à compenser")
    vise = _tan(cos_phi_vise)
    return P_min_kW * (_tan(cos_phi_max) - vise), P_max_kW * (_tan(cos_phi_min) - vise)


def rang_resonance(Qc_kvar, S_transformateur_kVA, ucc_pct):
    """Rang harmonique de la résonance parallèle condensateurs-transformateur (p. 387 et 390)."""
    for nom, v in (('Qc_kvar', Qc_kvar), ('S_transformateur_kVA', S_transformateur_kVA), ('ucc_pct', ucc_pct)):
        _positif(nom, v)
    return math.sqrt(S_transformateur_kVA / (ucc_pct / 100.0 * Qc_kvar))


class CapacitorBankDesign:
    """Compensation du réactif d'une installation à un ou plusieurs départs."""

    INTERFACE = {
        'titre': 'Batterie de condensateurs (dimensionnement)', 'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'departs', 'l': 'Départs : liste de {P_kW, Q_kvar, R_ohm}', 'u': '', 'defaut': None},
            {'k': 'U_V', 'l': 'Tension entre phases', 'u': 'V', 'defaut': 400.0},
            {'k': 'tan_phi_vise', 'l': 'Tangente phi visée au poste principal', 'u': '', 'defaut': None},
            {'k': 'S_transformateur_kVA', 'l': 'Puissance du transformateur (résonance)', 'u': 'kVA', 'defaut': None},
            {'k': 'ucc_pct', 'l': 'Tension de court-circuit du transformateur', 'u': '%', 'defaut': None},
        ],
        'choix': [
            {'k': 'repartition', 'l': 'Emplacement', 'options': ['centralisee', 'egale', 'pertes_minimales'],
             'defaut': 'centralisee'},
            {'k': 'gamme', 'l': 'Gamme de condensateurs', 'options': ['individuelle', 'moyenne', 'batterie', 'complete'],
             'defaut': 'complete'},
        ],
        'resultats': [
            {'k': 'Qc_total_kvar', 'l': 'Compensation totale', 'u': 'kvar'},
            {'k': 'Qc_normalise_kvar', 'l': 'Valeur normalisée (batterie centrale)', 'u': 'kvar'},
            {'k': 'Qc_departs_kvar', 'l': 'Compensation par départ', 'u': 'kvar'},
            {'k': 'pertes_actif_W', 'l': "Pertes en ligne dues à l'actif", 'u': 'W'},
            {'k': 'pertes_reactif_W', 'l': 'Pertes en ligne dues au réactif restant', 'u': 'W'},
            {'k': 'pertes_reactif_avant_W', 'l': 'Pertes dues au réactif, sans compensation', 'u': 'W'},
            {'k': 'I_avant_A', 'l': 'Courant au poste, avant', 'u': 'A'},
            {'k': 'I_apres_A', 'l': 'Courant au poste, après', 'u': 'A'},
            {'k': 'rang_resonance', 'l': 'Rang de résonance (valeur normalisée ou somme)', 'u': ''},
        ],
    }

    def __init__(self):
        self.Timestamp = None
        self.departs = None
        self.U_V, self.tan_phi_vise = 400.0, None
        self.repartition, self.gamme = 'centralisee', 'complete'
        self.S_transformateur_kVA = self.ucc_pct = None
        self.Qc_total_kvar = self.Qc_normalise_kvar = self.Qc_departs_kvar = None
        self.pertes_actif_W = self.pertes_reactif_W = self.pertes_reactif_avant_W = None
        self.I_avant_A = self.I_apres_A = self.rang_resonance = None
        self.df = []

    def _pertes(self, P, Q, R):
        """Pertes (W) d'une ligne : (part de l'actif, part du réactif)."""
        def une(cos_phi, puissance):
            c = Cable()
            c.U_V, c.P_kW, c.cos_phi, c.R_ohm, c.X_ohm = self.U_V, puissance, cos_phi, R, 0.0
            c.calculate()
            return c.pertes_W
        actif = une(1.0, P)
        return actif, une(P / math.hypot(P, Q), P) - actif

    @vider_si_refus
    def calculate(self):
        if self.repartition not in REPARTITIONS:
            raise ValueError(f"répartition {self.repartition!r} inconnue ({', '.join(REPARTITIONS)})")
        if not self.departs:
            raise ValueError("departs : au moins un départ {P_kW, Q_kvar} attendu")
        _positif('U_V', self.U_V)
        if self.tan_phi_vise is None or self.tan_phi_vise < 0.0:
            raise ValueError("tan_phi_vise positive ou nulle exigée")
        P, Q, R = [], [], []
        for i, d in enumerate(self.departs, 1):
            _positif(f'P_kW du départ {i}', d.get('P_kW'))
            _positif(f'Q_kvar du départ {i}', d.get('Q_kvar'), zero_admis=True)
            if d.get('R_ohm') is not None:
                _positif(f'R_ohm du départ {i}', d['R_ohm'])
            P.append(d['P_kW']), Q.append(d['Q_kvar']), R.append(d.get('R_ohm'))
        lignes = all(r is not None for r in R)
        if not lignes and any(r is not None for r in R):
            raise ValueError("R_ohm : à donner pour tous les départs ou pour aucun")
        Pt, Qt = sum(P), sum(Q)
        if Qt / Pt <= self.tan_phi_vise:
            raise ValueError(f"tan phi naturelle {Qt / Pt:.3f} déjà sous la valeur visée : rien à compenser")
        # total, courants et valeur normalisée : classe existante, sur le courant total
        m = MotorPFCompensation(I=math.hypot(Pt, Qt) * 1000.0 / (math.sqrt(3.0) * self.U_V),
                                cos_phi=Pt / math.hypot(Pt, Qt), U=self.U_V,
                                cos_phi_cible=math.cos(math.atan(self.tan_phi_vise)), gamme=self.gamme)
        m.calculate()
        self.Qc_total_kvar, self.I_avant_A = m.Qc_th, m.I
        self.Qc_normalise_kvar = None
        if self.repartition == 'centralisee':
            self.Qc_departs_kvar = [0.0] * len(P)
            self.Qc_normalise_kvar = installe = m.Qc
            self.I_apres_A = m.I_new
        else:
            if self.repartition == 'egale':
                self.Qc_departs_kvar = [q - p * self.tan_phi_vise for p, q in zip(P, Q)]
            else:
                if not lignes:
                    raise ValueError("pertes_minimales : R_ohm de chaque départ exigée")
                G = sum(1.0 / r for r in R)
                self.Qc_departs_kvar = [q - (Qt - m.Qc_th) / (r * G) for q, r in zip(Q, R)]
            for i, q in enumerate(self.Qc_departs_kvar, 1):
                if q < 0.0:
                    raise ValueError(f"départ {i} : compensation négative ({q:.1f} kvar), la formule ne s'applique pas ; "
                                     "retirer ce départ de la répartition ou centraliser")
            installe = sum(self.Qc_departs_kvar)
            self.I_apres_A = math.hypot(Pt, Qt - installe) * 1000.0 / (math.sqrt(3.0) * self.U_V)
        self.pertes_actif_W = self.pertes_reactif_W = self.pertes_reactif_avant_W = None
        if lignes:
            apres = [self._pertes(p, q - qk, r) for p, q, qk, r in zip(P, Q, self.Qc_departs_kvar, R)]
            self.pertes_actif_W = sum(a for a, _ in apres)
            self.pertes_reactif_W = sum(b for _, b in apres)
            self.pertes_reactif_avant_W = sum(self._pertes(p, q, r)[1] for p, q, r in zip(P, Q, R))
        self.rang_resonance = None
        if (self.S_transformateur_kVA is None) != (self.ucc_pct is None):
            raise ValueError("S_transformateur_kVA et ucc_pct sont à donner ensemble")
        if self.S_transformateur_kVA is not None:
            self.rang_resonance = rang_resonance(installe, self.S_transformateur_kVA, self.ucc_pct)
        self.df = build_df(self, {
            'Emplacement': self.repartition, 'Compensation totale (kvar)': self.Qc_total_kvar,
            'Valeur normalisée (kvar)': self.Qc_normalise_kvar, 'Par départ (kvar)': self.Qc_departs_kvar,
            'Courant avant (A)': self.I_avant_A, 'Courant après (A)': self.I_apres_A,
            "Pertes en ligne, actif (W)": self.pertes_actif_W,
            'Pertes en ligne, réactif avant (W)': self.pertes_reactif_avant_W,
            'Pertes en ligne, réactif après (W)': self.pertes_reactif_W, 'Rang de résonance': self.rang_resonance})
        return self.df
