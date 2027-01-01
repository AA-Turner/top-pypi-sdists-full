# -*- coding: utf-8 -*-
"""Modele thermodynamique de Gordon & Ng : COP d'un groupe froid en fonction
de sa puissance frigorifique et des temperatures d'eau, a trois parametres.

SOURCE : J. M. Gordon, K. C. Ng, *Thermodynamic modeling of reciprocating
chillers*, J. Appl. Phys. 75(6) (1994) 2769-2774 (`gordon_ng_1994`), eq. (7)
p. 2771 :

    1/COP = -1 + Tc/Te + (-A0 + A1 Tc - A2 Tc/Te) / Q_evap

Tc : temperature d'ENTREE d'eau au condenseur (K) ; Te : temperature de
SORTIE d'eau glacee (K) ; Q_evap : puissance frigorifique (kW) ; A0 (kW),
A1 (kW/K), A2 (kW) : parametres d'un groupe, obtenus par regression LINEAIRE
sur des donnees constructeur (eq. 7 est lineaire en A0, A1, A2). Les deux
premiers termes forment le COP d'un groupe endoreversible ; le dernier porte
les pertes (fuites thermiques, laminage, desurchauffe).

Complement de ``part_load.CourbePLR`` (courbe mesuree point par point) :
ici trois parametres suffisent, et le modele extrapole en temperatures.

DOMAINE (Table I p. 2771) : groupes a pistons au R-12, 30 a 1300 kW,
Te 4,4 a 15 C, Tc 23,9 a 53 C, COP 2,33 a 6,29. Au-dela, ``cop`` LEVE
``GordonNgDomainError`` (sauf ``strict=False``, choix explicite).

VALIDATION (test/ThermodynamicCycles/test_chiller_gordon_ng.py, 2026-12-02)
-------------------------------------------------------------------------
* Table II p. 2772 (30 groupes Carrier, Trane, ASHRAE) : T* = (A0 + A2)/A1
  recalcule a 0,2 K pour 29 lignes. ECART DE L'ARTICLE, DOCUMENTE : la ligne
  Trane CGWC C90R est incoherente (220,0 K recalcules pour 242,7 imprimes ;
  A2 = 349,3 redonnerait 242,7 -- 318,2 ressemble a la valeur de la ligne
  C80R). La table est gardee TELLE QU'IMPRIMEE ; ce groupe est signale dans
  ``TABLE_II_INCOHERENT`` et ``from_table`` le refuse sauf ``allow_inconsistent``.
* COP au point nominal de la Table II (Te 10 C, Tc 35 C, capacite nominale)
  dans le domaine COP 2,33-6,29 de la Table I pour les 29 groupes coherents ;
* ``fit`` retrouve A0, A1, A2 a 1e-9 sur des donnees issues de l'eq. 7.
Les donnees catalogue des 897 points de l'article ne sont pas publiees :
l'ecart rms de 0,4 % n'est pas rejoue.
"""
from __future__ import annotations

import numpy as np

from ThermodynamicCycles.References import cite

CITATION = cite('gordon_ng_1994', page='2771-2772', note='eq. 7, Tables I-II')

#: Table II p. 2772 : modele -> (capacite nominale kW, A0 kW, A1 kW/K, A2 kW, T* K)
TABLE_II = {
    'Carrier 30HKA015': (47.60, 18.21, 0.2239, 39.53, 257.8),
    'Carrier 30HKA020': (64.00, 26.96, 0.2667, 42.52, 260.5),
    'Carrier 30HKA030': (82.40, 6.733, 0.3444, 80.27, 252.7),
    'Carrier 30HK040': (119.0, 15.10, 0.6226, 142.2, 252.6),
    'Carrier 30HK050': (160.0, 44.68, 0.8913, 183.7, 256.2),
    'Carrier 30HK060': (192.0, 51.91, 0.8986, 179.4, 257.5),
    'Carrier 30HK080': (238.0, 28.72, 1.240, 284.3, 252.4),
    'Carrier 30HK100': (315.0, 56.12, 1.437, 310.2, 255.0),
    'Carrier 30HK120': (358.0, 43.55, 1.855, 424.6, 252.2),
    'Carrier 30HR140': (440.0, 93.13, 2.161, 460.7, 256.3),
    'Carrier 30HR160': (481.0, 50.14, 2.446, 566.6, 252.1),
    'Trane CGAV214': (585.8, 7.032, 3.712, 924.0, 250.9),
    'Trane CGAV422': (852.4, 73.07, 5.622, 1342.0, 251.6),
    'Trane CGAV426 o/s': (930.6, 86.27, 4.687, 1094.0, 251.8),
    'Trane CGAV426': (1065.0, 7.727, 5.855, 1456.0, 249.9),
    'Trane CGAV428': (1172.0, 14.26, 7.433, 1851.0, 250.9),
    'Trane CGAV430': (1279.0, 25.01, 9.059, 2256.0, 251.7),
    'Trane CCAC 70R C60': (242.2, -21.93, 1.352, 354.6, 246.0),
    'Trane CCAC 70R C80': (255.6, -2.832, 1.209, 301.0, 246.6),
    'Trane CCAC 80R C80': (255.6, 5.357, 1.583, 388.2, 248.6),
    'Trane CGWC C70R': (257.7, -12.000, 1.019, 258.0, 241.4),
    'Trane CCAC 80R D10': (295.33, 9.861, 1.458, 352.0, 248.1),
    'Trane CGWC C80R': (296.4, -10.71, 1.268, 318.3, 242.6),
    'Trane CGWC C90R': (328.4, -16.53, 1.371, 318.2, 242.7),
    'Trane CGWC D10R': (367.8, -1.012, 1.387, 334.8, 240.7),
    'Trane CGWC D11R': (402.7, 9.678, 1.501, 353.1, 241.7),
    'Trane CGWC D12R': (445.6, 44.37, 1.913, 430.2, 248.1),
    '10 ton (ASHRAE, Table 2)': (36.20, 1.025, 0.1966, 47.94, 249.1),
    '20 ton (ASHRAE, Table 1)': (74.50, 5.544, 0.3888, 89.21, 243.7),
    '50 ton (ASHRAE, Table 3)': (178.6, 24.23, 0.8431, 186.6, 250.0),
}

#: Lignes de la Table II dont T* imprime contredit (A0 + A2)/A1 (coquille).
TABLE_II_INCOHERENT = {'Trane CGWC C90R'}

#: Domaine de la Table I p. 2771.
DOMAINE = dict(Q_kW=(30.0, 1300.0), Te_C=(4.4, 15.0), Tc_C=(23.9, 53.0),
               COP=(2.33, 6.29))


class GordonNgDomainError(ValueError):
    """Point hors du domaine de la Table I de l'article."""


class GordonNgChiller:
    """Groupe froid de Gordon & Ng : ``GordonNgChiller(A0, A1, A2)`` (kW, kW/K, kW)
    ou ``GordonNgChiller.from_table('Trane CGAV428')``."""

    def __init__(self, A0, A1, A2, name=None):
        self.A0, self.A1, self.A2 = float(A0), float(A1), float(A2)
        self.name = name

    @classmethod
    def from_table(cls, model, allow_inconsistent=False):
        if model not in TABLE_II:
            raise KeyError("groupe %r absent de la Table II ; connus : %s"
                           % (model, ', '.join(TABLE_II)))
        if model in TABLE_II_INCOHERENT and not allow_inconsistent:
            raise GordonNgDomainError(
                "%r : ligne incoherente de la Table II (T* imprime contredit "
                "(A0 + A2)/A1) ; allow_inconsistent=True pour l'utiliser tel quel" % model)
        _, A0, A1, A2, _ = TABLE_II[model]
        return cls(A0, A1, A2, name=model)

    @property
    def T_star(self):
        """Temperature caracteristique T* = (A0 + A2) / A1 (K), Table II note b."""
        return (self.A0 + self.A2) / self.A1

    def cop(self, Q_evap_kW, T_evap_out_C, T_cond_in_C, strict=True):
        """COP par l'eq. (7). ``strict`` : refuse un point hors Table I."""
        if strict:
            for nom, v in (('Te_C', T_evap_out_C), ('Tc_C', T_cond_in_C)):
                lo, hi = DOMAINE[nom]
                if not lo <= v <= hi:
                    raise GordonNgDomainError(
                        "%s = %.3g hors du domaine %.3g-%.3g de l'article (Table I)"
                        % (nom, v, lo, hi))
        if Q_evap_kW <= 0:
            raise GordonNgDomainError("puissance frigorifique > 0 requise")
        Te, Tc = T_evap_out_C + 273.15, T_cond_in_C + 273.15
        inv = -1.0 + Tc / Te + (-self.A0 + self.A1 * Tc - self.A2 * Tc / Te) / Q_evap_kW
        if inv <= 0:
            raise GordonNgDomainError("1/COP <= 0 : point non physique pour ce groupe")
        cop = 1.0 / inv
        if strict:
            lo, hi = DOMAINE['COP']
            if not lo <= cop <= hi:
                raise GordonNgDomainError(
                    "COP = %.3g hors du domaine %.3g-%.3g de l'article" % (cop, lo, hi))
        return cop

    def power_kW(self, Q_evap_kW, T_evap_out_C, T_cond_in_C, strict=True):
        """Puissance electrique absorbee (kW) = Q_evap / COP."""
        return Q_evap_kW / self.cop(Q_evap_kW, T_evap_out_C, T_cond_in_C, strict)

    @classmethod
    def fit(cls, Q_evap_kW, T_evap_out_C, T_cond_in_C, COP, name=None):
        """Regression lineaire de l'eq. (7) sur des donnees constructeur.

        y = (1/COP + 1 - Tc/Te) Q = -A0 + A1 Tc - A2 Tc/Te  (moindres carres)."""
        Q = np.asarray(Q_evap_kW, float)
        Te = np.asarray(T_evap_out_C, float) + 273.15
        Tc = np.asarray(T_cond_in_C, float) + 273.15
        cop = np.asarray(COP, float)
        if not (Q.shape == Te.shape == Tc.shape == cop.shape) or Q.size < 3:
            raise ValueError("Gordon & Ng : au moins 3 points de meme longueur requis")
        y = (1.0 / cop + 1.0 - Tc / Te) * Q
        X = np.column_stack([-np.ones_like(Q), Tc, -Tc / Te])
        (A0, A1, A2), *_ = np.linalg.lstsq(X, y, rcond=None)
        return cls(A0, A1, A2, name=name)


class Object:
    """Facade a etat de ``GordonNgChiller`` pour l'IHM et le bus de signaux :
    on renseigne les attributs puis ``calculate()`` publie ``COP``,
    ``W_elec_kW``, ``T_star`` et ``load`` (Q / capacite nominale de la Table II).

    Carte de performance, pas un composant a ports : les temperatures d'eau
    sont des donnees (aucun debit d'eau n'est calcule par l'eq. 7)."""

    INTERFACE = {'titre': 'Performance d’un groupe froid (Gordon & Ng)', 'entrees': [], 'sorties': [], 'parametres': [{'k': 'Q_evap_kW', 'l': 'Puissance frigorifique', 'u': 'kW', 'defaut': 315.0}, {'k': 'T_evap_out_C', 'l': 'Température de sortie d’eau glacée', 'u': '°C', 'defaut': 10.0}, {'k': 'T_cond_in_C', 'l': 'Température d’entrée au condenseur', 'u': '°C', 'defaut': 35.0}, {'k': 'A0', 'l': 'Paramètre A0', 'u': 'kW', 'defaut': None}, {'k': 'A1', 'l': 'Paramètre A1', 'u': 'kW/K', 'defaut': None}, {'k': 'A2', 'l': 'Paramètre A2', 'u': 'kW', 'defaut': None}], 'choix': [{'k': 'model', 'l': 'Groupe de la Table II', 'options': ['Carrier 30HKA015', 'Carrier 30HKA020', 'Carrier 30HKA030', 'Carrier 30HK040', 'Carrier 30HK050', 'Carrier 30HK060', 'Carrier 30HK080', 'Carrier 30HK100', 'Carrier 30HK120', 'Carrier 30HR140', 'Carrier 30HR160', 'Trane CGAV214', 'Trane CGAV422', 'Trane CGAV426 o/s', 'Trane CGAV426', 'Trane CGAV428', 'Trane CGAV430', 'Trane CCAC 70R C60', 'Trane CCAC 70R C80', 'Trane CCAC 80R C80', 'Trane CGWC C70R', 'Trane CCAC 80R D10', 'Trane CGWC C80R', 'Trane CGWC C90R', 'Trane CGWC D10R', 'Trane CGWC D11R', 'Trane CGWC D12R', '10 ton (ASHRAE, Table 2)', '20 ton (ASHRAE, Table 1)', '50 ton (ASHRAE, Table 3)'], 'defaut': 'Carrier 30HK100'}, {'k': 'strict', 'l': 'Refuser un point hors Table I', 'options': [True, False], 'defaut': True}], 'resultats': [{'k': 'COP', 'l': 'Coefficient de performance', 'u': ''}, {'k': 'W_elec_kW', 'l': 'Puissance électrique absorbée', 'u': 'kW'}, {'k': 'T_star', 'l': 'Température caractéristique T*', 'u': 'K'}, {'k': 'load', 'l': 'Taux de charge (Q / capacité nominale)', 'u': ''}]}

    def __init__(self):
        self.Timestamp = None
        self.model = None                # nom d'un groupe de la Table II, ou None
        self.A0 = self.A1 = self.A2 = None
        self.Q_evap_kW = None
        self.T_evap_out_C = None
        self.T_cond_in_C = None
        self.strict = True
        self.COP = self.W_elec_kW = self.T_star = self.load = None

    def calculate(self):
        if self.model:
            g = GordonNgChiller.from_table(self.model)
            self.A0, self.A1, self.A2 = g.A0, g.A1, g.A2
        if None in (self.A0, self.A1, self.A2, self.Q_evap_kW, self.T_evap_out_C,
                    self.T_cond_in_C):
            raise GordonNgDomainError("Gordon & Ng : A0, A1, A2, Q_evap_kW, T_evap_out_C "
                                      "et T_cond_in_C requis")
        g = GordonNgChiller(self.A0, self.A1, self.A2, name=self.model)
        self.COP = g.cop(self.Q_evap_kW, self.T_evap_out_C, self.T_cond_in_C, self.strict)
        self.W_elec_kW = self.Q_evap_kW / self.COP
        self.T_star = g.T_star
        self.load = self.Q_evap_kW / TABLE_II[self.model][0] if self.model else None
        return self
