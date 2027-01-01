# -*- coding: utf-8 -*-
"""Compresseur frigorigène décrit par ses cartes AHRI 540 (polynôme à dix
coefficients) : débit massique, puissance absorbée, puissance frigorifique.

SOURCE : ANSI/AHRI Standard 540-2015 (SI/I-P), *Performance Rating of
Positive Displacement Refrigerant Compressors and Compressor Units*, version
française détenue (bibliothèque, 500.22_Compresseurs ; registre
``ahri_540_2015``) :

* § 5.2, éq. 1 (p. 4) : X = C1 + C2 tS + C3 tD + C4 tS² + C5 tS tD + C6 tD²
  + C7 tS³ + C8 tD tS² + C9 tS tD² + C10 tD³, tS / tD = températures de
  ROSÉE à l'aspiration / au refoulement (°C ou °F, celles des coefficients) ;
* § 5.2.1 : coefficients par MOINDRES CARRÉS (``fit_coefficients``,
  ``numpy.linalg.lstsq``) ;
* Tableau 2 (SI) p. 6 : enveloppe d'application, régions 1/2/3 ;
* Tableaux F1/F3 (un compresseur) et F4 (trois) p. 20-21 : critères
  d'acceptation de la vérification des caractéristiques annoncées ;
* Annexe D, éq. D1 (p. 16) : correction du débit massique pour une autre
  surchauffe, m_c = {1 + Fv [(v_dét / v_c) − 1]} m_dét ; Fv = 1 « peut être
  utilisée aux fins d'approximation » (la norme renvoie au fabricant).

Classe ``Object`` à ports : Inlet (aspiration) -> Outlet (refoulement à
``P_out``). tS et tD sont lus dans CoolProp (rosée, Q = 1) à P_in et P_out ;
le débit vient de la carte ``C_mass`` (corrigé par D1 si la surchauffe
d'aspiration diffère de ``rated_superheat_K``), la puissance de ``C_power``
(la norme : « un changement de surchauffe a un effet négligeable sur la
consommation d'énergie », annexe D). HYPOTHÈSE DÉCLARÉE : refoulement
ADIABATIQUE, h_out = h_in + (1 − f_loss) W / m (``f_loss`` = part de W
perdue vers l'ambiance, 0 par défaut). Hors enveloppe du Tableau 2 :
``AHRI540RangeError`` (pas d'extrapolation silencieuse).

VALIDATION (test/ThermodynamicCycles/Compressor/test_ahri540.py, 2026-12-02)
--------------------------------------------------------------------------
* Exemples F7.1 et F7.2 (p. 21) retrouvés : puissance absorbée annoncée
  3 000 W à −25/105 °F (région 1) -- 3 225 W mesurés (107,5 %) : validée ;
  moyenne de trois 3 198 W (106,6 % > 105,5 %, tableau F4) : non validée ;
  puissance frigorifique 8 200 W à 10/46 °C (région 3) -- 7 878 W (96,1 %) :
  validée ; moyenne 8 028 W (97,9 % >= 97,0 %) : validée.
* Éq. 1 terme à terme ; moindres carrés : dix points exacts redonnent les
  dix coefficients (1e-9) ; D1 : Fv = 1 -> m v_c = m_dét v_dét (débit
  volumique conservé).
* Aucune carte constructeur publiée détenue avec ses valeurs : la classe est
  vérifiée en cohérence (bilan h_out = h_in + W/m).
"""
from __future__ import annotations

import numpy as np

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI

#: Tableau 2 (SI) p. 6 : (tS min, tS max, tD min, tD max) en °C, bornes
#: (inclusive, exclusive) pour tS comme la norme (« >= ... et < ... »).
REGIONS_SI = {1: (-40.0, -18.0, -20.5, 60.0),
              2: (-18.0, -1.0, -6.5, 60.0),
              3: (-1.0, 13.0, 10.0, 60.0)}

#: Tableaux F1/F3 (un compresseur) et F4 (trois compresseurs), en fraction de
#: la valeur annoncée : (débit min, puissance frigorifique min, puissance max).
ACCEPTANCE = {1: {1: (0.90, 0.90, 1.10), 2: (0.925, 0.925, 1.075), 3: (0.95, 0.95, 1.05)},
              3: {1: (0.945, 0.945, 1.055), 2: (0.955, 0.955, 1.045), 3: (0.97, 0.97, 1.03)}}

_KIND = {'mass_flow': 0, 'capacity': 1, 'power': 2}


class AHRI540RangeError(ValueError):
    """Point hors de l'enveloppe d'application du Tableau 2 (SI)."""


def _terms(tS, tD):
    return np.array([1.0, tS, tD, tS ** 2, tS * tD, tD ** 2, tS ** 3, tD * tS ** 2,
                     tS * tD ** 2, tD ** 3])


def polynomial(C, tS, tD):
    """Éq. 1 : X(tS, tD) avec les dix coefficients C (C1..C10)."""
    C = np.asarray(C, dtype=float)
    if C.shape != (10,):
        raise ValueError("AHRI 540 : dix coefficients C1..C10 attendus")
    return float(_terms(tS, tD) @ C)


def fit_coefficients(tS, tD, X):
    """§ 5.2.1 : C1..C10 par moindres carrés (au moins dix points)."""
    tS, tD, X = map(np.asarray, (tS, tD, X))
    if len(X) < 10:
        raise ValueError("AHRI 540 : au moins dix points pour dix coefficients")
    A = np.vstack([_terms(s, d) for s, d in zip(tS, tD)])
    C, *_ = np.linalg.lstsq(A, X, rcond=None)
    return C


def region(tS_C, tD_C):
    """Région d'incertitude (Tableau 2 SI) d'un point (°C), ou lève."""
    for r, (s0, s1, d0, d1) in REGIONS_SI.items():
        sup = tS_C <= s1 if r == 3 else tS_C < s1
        if s0 <= tS_C and sup and d0 <= tD_C <= d1:
            return r
    raise AHRI540RangeError("point (%.2f ; %.2f) °C hors de l'enveloppe du Tableau 2 (SI)"
                            % (tS_C, tD_C))


def verify_rating(kind, rated, measured, tS_C, tD_C):
    """Annexe F : la caractéristique annoncée ``rated`` est-elle validée par
    ``measured`` (une valeur : tableau F3 ; liste de trois : moyenne, F4) ?
    ``kind`` : 'mass_flow', 'capacity' ou 'power'. Rend (validée, rapport)."""
    vals = list(measured) if isinstance(measured, (list, tuple)) else [measured]
    if len(vals) not in ACCEPTANCE:
        raise ValueError("AHRI 540 annexe F : échantillon de 1 ou 3 compresseurs")
    lim = ACCEPTANCE[len(vals)][region(tS_C, tD_C)][_KIND[kind]]
    rapport = (sum(vals) / len(vals)) / rated
    return (rapport <= lim if kind == 'power' else rapport >= lim), rapport


def superheat_correction(m_rated, v_rated, v_actual, Fv=1.0):
    """Annexe D, éq. D1 : débit massique corrigé pour une autre surchauffe."""
    return (1.0 + Fv * (v_rated / v_actual - 1.0)) * m_rated


class Object:
    """Compresseur à cartes AHRI 540 (voir la docstring du module)."""

    INTERFACE = {'exemple_entrees': [{'fluide': 'R134a', 'debit_kg_s': 0.05, 't_c': 10, 'p_bar': 3}], 'titre': 'Compresseur frigorifique (polynôme AHRI 540)', 'entrees': ['Inlet'], 'sorties': ['Outlet'], 'parametres': [{'k': 'P_out', 'l': 'Pression de refoulement', 'u': 'Pa', 'defaut': 1200000.0}, {'k': 'C_mass', 'l': 'Coefficients du débit (10)', 'u': 'kg/s', 'defaut': [0.05, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]}, {'k': 'C_power', 'l': 'Coefficients de la puissance (10)', 'u': 'W', 'defaut': [5000.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]}, {'k': 'rated_superheat_K', 'l': 'Surchauffe des cartes', 'u': 'K', 'defaut': 11.0}, {'k': 'Fv', 'l': 'Facteur de correction volumique (annexe D)', 'u': '-', 'defaut': 1.0}, {'k': 'f_loss', 'l': "Part de la puissance perdue vers l'ambiance", 'u': '-', 'defaut': 0.0}], 'choix': [{'k': 'check_envelope', 'l': "Contrôler l'enveloppe de fonctionnement", 'options': [True, False], 'defaut': True}], 'resultats': [{'k': 'mass_flow', 'l': 'Débit massique', 'u': 'kg/s'}, {'k': 'W_elec', 'l': 'Puissance électrique', 'u': 'W'}, {'k': 'tS_C', 'l': "Température de rosée à l'aspiration", 'u': '°C'}, {'k': 'tD_C', 'l': 'Température de rosée au refoulement', 'u': '°C'}, {'k': 'mass_flow_rated', 'l': 'Débit aux conditions des cartes', 'u': 'kg/s'}]}

    def __init__(self):
        self.Timestamp = None
        self.Inlet = FluidPort()
        self.Outlet = FluidPort()
        self.P_out = None                 # Pa, refoulement
        self.C_mass = None                # 10 coefficients, débit en kg/s, t en °C
        self.C_power = None               # 10 coefficients, puissance en W, t en °C
        self.rated_superheat_K = None     # surchauffe des cartes (Tableau 1 : 11 K)
        self.Fv = 1.0                     # annexe D : 1 = approximation de la norme
        self.f_loss = 0.0                 # part de W perdue vers l'ambiance
        self.check_envelope = True
        # résultats
        self.tS_C = self.tD_C = None
        self.mass_flow = self.W_elec = None
        self.mass_flow_rated = None
        self.region = None

    def calculate(self):
        manquants = [k for k in ('P_out', 'C_mass', 'C_power', 'rated_superheat_K')
                     if getattr(self, k) is None]
        if None in (self.Inlet.fluid, self.Inlet.P, self.Inlet.h):
            manquants.append('Inlet (fluid, P, h)')
        if manquants:
            raise ValueError("AHRI 540 : à spécifier : %s" % ", ".join(manquants))
        f, P1, h1 = self.Inlet.fluid, self.Inlet.P, self.Inlet.h
        self.tS_C = ThermoPropsSI('T', 'P', P1, 'Q', 1, f) - 273.15
        self.tD_C = ThermoPropsSI('T', 'P', self.P_out, 'Q', 1, f) - 273.15
        self.region = region(self.tS_C, self.tD_C) if self.check_envelope else None
        self.mass_flow_rated = polynomial(self.C_mass, self.tS_C, self.tD_C)
        # volumes spécifiques : surchauffe de la carte et surchauffe réelle
        v_rated = 1.0 / ThermoPropsSI('D', 'P', P1, 'T',
                                      self.tS_C + 273.15 + self.rated_superheat_K, f)
        v_actual = 1.0 / ThermoPropsSI('D', 'P', P1, 'H', h1, f)
        self.mass_flow = superheat_correction(self.mass_flow_rated, v_rated, v_actual, self.Fv)
        self.W_elec = polynomial(self.C_power, self.tS_C, self.tD_C)
        h2 = h1 + (1.0 - self.f_loss) * self.W_elec / self.mass_flow
        self.Inlet.F = self.mass_flow
        self.Outlet.fluid, self.Outlet.P, self.Outlet.h, self.Outlet.F = f, self.P_out, h2, self.mass_flow
        return self


AHRI540Compressor = Object
