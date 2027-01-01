# -*- coding: utf-8 -*-
"""Évaporateur à tubes DIMENSIONNÉ par segments : coefficient local d'ébullition
le long du tube, fluide secondaire à contre-courant.

    Refrigerant_Inlet --> |tubes (n_tubes, d_i/d_o, L)| --> Refrigerant_Outlet
    Secondary_Outlet  <-- |   côté extérieur, h_o     | <-- Secondary_Inlet

RÉUTILISE, sans les dupliquer :
* ``HEX.TwoStreamDiscretizedCounterflowHEX`` (tir + équation implicite de
  cellule) par son option ``U_local`` ;
* ``HeatTransfer.FlowBoiling`` : Gungor-Winterton 1986 (défaut), Kandlikar
  1990 ou Kim & Mudawar 2013, au titre MOYEN et au flux q de chaque cellule ;
* ``HeatTransfer.PipeFlowVDI.nu_tube`` (VDI G1) dans les cellules
  monophasiques (liquide sous-refroidi, vapeur surchauffée) ;
* propriétés : ``ThermoPropsSI`` (CoolProp).

Coefficient global de cellule, rapporté à la surface EXTÉRIEURE
(VDI C2 éq. 9) : 1/U = d_o/(d_i h_i) + d_o ln(d_o/d_i)/(2 λ_paroi) + 1/h_o.

HYPOTHÈSES DÉCLARÉES
--------------------
* Pertes de charge négligées des deux côtés (pression de saturation
  constante) : ``fluid_regime.march_two_phase_pipe`` les calcule à part.
* h_o (côté secondaire) est une DONNÉE (sans défaut) : brancher
  ``HeatTransfer.DoublePipe`` ou ``PlateVDI`` en amont si besoin.
* Assèchement (dry-out) non modélisé : la corrélation diphasique est
  appliquée jusqu'à x = 1 (Kim & Mudawar 2013 la limite au pré-assèchement).
* Pendant la recherche de Brent, le flux q d'une cellule peut être nul aux
  bornes de l'intervalle : q est alors pris à 1 W/m² (jamais à la solution,
  où Q > 0).

VALIDATION (test/ThermodynamicCycles/HEX/test_evaporateur_segmente.py, 2026-12-02)
--------------------------------------------------------------------------------
Aucun essai d'évaporateur publié détenu (voir les sources à fournir dans
sprint/loop-energysystemmodels.md, item 21 (i)) : contrôles de COHÉRENCE.
* ``U_local`` constant = U uniforme de la classe d'origine (rel. 1e-12) ;
* bilans : Q = m_f Δh_f = m_s Δh_s (rel. 1e-9) ;
* convergence en maillage : N = 20 → 40, écart de Q < 0,5 % ;
* corrélations locales vérifiées contre leurs articles dans leurs propres
  tests (Gungor & Winterton 1986 p. 354, Kandlikar 1990 p. 223, Kim &
  Mudawar 2013 Table 4, VDI G1 Table 1 p. 698).
"""
from __future__ import annotations

import math

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
import pandas as pd
from ThermodynamicCycles.HEX.stream_table import completer, lignes_courant
from ThermodynamicCycles.HEX.TwoStreamDiscretizedCounterflowHEX import (
    Object as _Discretise)

CORRELATIONS = ('gungor_winterton', 'kandlikar', 'kim_mudawar')


class SegmentedEvaporatorError(ValueError):
    """Spécification incomplète ou point non calculable."""


class Object:
    INTERFACE = {'titre': 'Évaporateur tubulaire segmenté', 'entrees': ['Refrigerant_Inlet', 'Secondary_Inlet'], 'sorties': ['Refrigerant_Outlet', 'Secondary_Outlet'], 'parametres': [{'k': 'd_i', 'l': 'Diamètre intérieur', 'u': 'm', 'defaut': 0.008}, {'k': 'd_o', 'l': 'Diamètre extérieur', 'u': 'm', 'defaut': 0.00952}, {'k': 'L', 'l': 'Longueur de tube', 'u': 'm', 'defaut': 6.0}, {'k': 'n_tubes', 'l': 'Nombre de tubes', 'u': '', 'defaut': 4}, {'k': 'lambda_wall', 'l': 'Conductivité de la paroi', 'u': 'W/m.K', 'defaut': 380.0}, {'k': 'h_o', 'l': 'Coefficient côté secondaire', 'u': 'W/m².K', 'defaut': 3000.0}, {'k': 'N', 'l': 'Nombre de segments', 'u': '', 'defaut': 20}], 'choix': [{'k': 'correlation', 'l': "Corrélation d'ébullition", 'options': ['gungor_winterton', 'kandlikar', 'kim_mudawar'], 'defaut': 'gungor_winterton'}], 'resultats': [{'k': 'Q_W', 'l': 'Puissance échangée', 'u': 'W'}, {'k': 'UA_WK', 'l': 'Conductance globale UA', 'u': 'W/K'}, {'k': 'converged', 'l': 'Convergence', 'u': ''}, {'k': 'N_used', 'l': 'Nombre de segments utilisés', 'u': ''}]}

    def __init__(self):
        self.Timestamp = None
        self.Refrigerant_Inlet = FluidPort()
        self.Refrigerant_Outlet = FluidPort()
        self.Secondary_Inlet = FluidPort()
        self.Secondary_Outlet = FluidPort()
        # géométrie et données (sans défaut, sauf le maillage)
        self.d_i = self.d_o = self.L = None       # m
        self.n_tubes = None
        self.lambda_wall = None                   # W/m.K
        self.h_o = None                           # W/m²K, côté secondaire
        self.correlation = 'gungor_winterton'
        self.F_fl = None                          # Kandlikar hors Table 4
        self.horizontal = True
        self.N = 20
        self.max_iter = 200
        self.tol = 1e-4
        # résultats
        self.Q_W = None
        self.UA_WK = None
        self.h_i_profile = None
        self.x_profile = None
        self.T_ref_profile_degC = self.T_sec_profile_degC = None
        self.converged = None
        self.residual = None
        self.N_used = None

    CORRELATIONS = CORRELATIONS
    NOM = "Évaporateur segmenté"

    def _h_diphasique(self, f, P, G, x, q):
        """Coefficient d'ébullition saturée local (surchargé par le condenseur)."""
        from HeatTransfer import FlowBoiling as FB
        if self.correlation == 'gungor_winterton':
            return FB.gungor_winterton_1986(f, P, G, x, self.d_i, q, self.horizontal)['h']
        if self.correlation == 'kandlikar':
            return FB.kandlikar_1990(f, P, G, x, self.d_i, q, self.horizontal,
                                     F_fl=self.F_fl)['h']
        return FB.kim_mudawar_2013(f, P, G, x, self.d_i, q)

    def _h_interieur(self, h, Q, N=None):
        """(h_i, titre) d'une cellule échangeant ``Q``. ``N`` : nombre de cellules
        du maillage EN COURS (défaut ``self.N``), qui fixe la surface de la cellule."""
        N = self.N if N is None else N
        f, P = self.Refrigerant_Inlet.fluid, self.Refrigerant_Inlet.P
        m = self.Refrigerant_Inlet.F / self.n_tubes
        G = m / (math.pi * self.d_i ** 2 / 4.0)
        q = max(abs(Q) / (self.n_tubes * math.pi * self.d_i * self.L / N), 1.0)
        h_l = ThermoPropsSI('H', 'P', P, 'Q', 0, f)
        h_v = ThermoPropsSI('H', 'P', P, 'Q', 1, f)
        x = (h - h_l) / (h_v - h_l)
        if 0.0 < x < 1.0:
            return self._h_diphasique(f, P, G, x, q), x
        from HeatTransfer.PipeFlowVDI import nu_tube
        mu = ThermoPropsSI('V', 'P', P, 'H', h, f)
        k = ThermoPropsSI('L', 'P', P, 'H', h, f)
        Pr = ThermoPropsSI('C', 'P', P, 'H', h, f) * mu / k
        return nu_tube(G * self.d_i / mu, Pr, self.d_i / self.L) * k / self.d_i, x

    def calculate(self):
        manquants = [k for k in ('d_i', 'd_o', 'L', 'n_tubes', 'lambda_wall', 'h_o')
                     if getattr(self, k) is None]
        for nom in ('Refrigerant_Inlet', 'Secondary_Inlet'):
            p = getattr(self, nom)
            if None in (p.fluid, p.P, p.h, p.F):
                manquants.append(nom)
        if manquants:
            raise SegmentedEvaporatorError("%s : à spécifier : %s"
                                           % (self.NOM, ", ".join(manquants)))
        if self.correlation not in self.CORRELATIONS:
            raise SegmentedEvaporatorError("corrélation %r : %s"
                                           % (self.correlation, self.CORRELATIONS))
        if not 0.0 < self.d_i < self.d_o:
            raise SegmentedEvaporatorError("0 < d_i < d_o requis")
        r_paroi = self.d_o * math.log(self.d_o / self.d_i) / (2.0 * self.lambda_wall)
        suivi = {}

        def U_local(i, h1, h2, Q):
            # hx.N et non self.N : le tir double hx.N quand il échoue (N_used).
            # Corrigé le 23/12/2026 (VB33) : q était divisé par N_used / N.
            h_i, x = self._h_interieur(h1, Q, hx.N)
            suivi[i] = (h_i, x)
            return 1.0 / (self.d_o / (self.d_i * h_i) + r_paroi + 1.0 / self.h_o)

        hx = _Discretise()
        hx.Timestamp = self.Timestamp
        for src, dst in ((self.Refrigerant_Inlet, hx.Inlet1), (self.Secondary_Inlet, hx.Inlet2)):
            dst.fluid, dst.P, dst.h, dst.F = src.fluid, src.P, src.h, src.F
        hx.A = math.pi * self.d_o * self.L * self.n_tubes
        hx.U, hx.N, hx.max_iter, hx.tol = 1.0, int(self.N), self.max_iter, self.tol
        hx.U_local = U_local
        hx.calculate()
        self.converged, self.residual = hx.converged, hx.residual
        if not hx.converged:
            raise SegmentedEvaporatorError("tir non convergé (résidu %.3g J/kg)" % hx.residual)
        self.Q_W = hx.Q_flow_W
        n = hx.N_used                       # maillage retenu (affinage éventuel)
        self.N_used = n
        self.h_i_profile = [suivi[i][0] for i in range(1, n + 1)]
        self.x_profile = [suivi[i][1] for i in range(1, n + 1)]
        U = [1.0 / (self.d_o / (self.d_i * h) + r_paroi + 1.0 / self.h_o) for h in self.h_i_profile]
        self.UA_WK = sum(U) * hx.A / n
        self.T_ref_profile_degC, self.T_sec_profile_degC = hx.T1_profile_degC, hx.T2_profile_degC
        for src, dst in ((hx.Outlet1, self.Refrigerant_Outlet), (hx.Outlet2, self.Secondary_Outlet)):
            dst.fluid, dst.P, dst.h, dst.F = src.fluid, src.P, src.h, src.F
        T1, T2 = self.T_ref_profile_degC, self.T_sec_profile_degC
        lignes = {'Puissance échangée (W)': self.Q_W, 'UA (W/K)': self.UA_WK, 'Surface (m²)': hx.A,
                  'U moyen (W/(m²·K))': self.UA_WK / hx.A, 'h intérieur moyen (W/(m²·K))': sum(self.h_i_profile) / n,
                  'Titre en entrée (-)': self.x_profile[0], 'Titre en sortie (-)': self.x_profile[-1]}
        self.df = completer(
            pd.DataFrame({self.NOM: pd.Series(list(lignes.values()), dtype=object).values}, index=list(lignes)),
            lignes_courant("frigorigène", self.Refrigerant_Inlet, self.Refrigerant_Outlet, self.Q_W,
                           T_entree=T1[0], T_sortie=T1[-1]),
            lignes_courant("secondaire", self.Secondary_Inlet, self.Secondary_Outlet, self.Q_W,
                           T_entree=T2[-1], T_sortie=T2[0]))
        return self


SegmentedTubeEvaporator = Object
