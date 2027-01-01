# -*- coding: utf-8 -*-
"""Condenseur à tubes DIMENSIONNÉ par segments : coefficient local de
condensation le long du tube, fluide secondaire (eau, air) à contre-courant.

    Refrigerant_Inlet --> |tubes (n_tubes, d_i/d_o, L)| --> Refrigerant_Outlet
    Secondary_Outlet  <-- |   côté extérieur, h_o     | <-- Secondary_Inlet

Même brique que ``SegmentedTubeEvaporator`` (dont il hérite : géométrie,
1/U = d_o/(d_i h_i) + R_paroi + 1/h_o, VDI G1 en monophasique pour la vapeur
surchauffée d'entrée et le liquide sous-refroidi de sortie, tir de
``TwoStreamDiscretizedCounterflowHEX`` avec affinage automatique) ; seule la
corrélation diphasique change, déléguée à ``HeatTransfer.FlowCondensation`` :

* ``cavallini`` (défaut) : Cavallini et al. 2006, éq. 1-5 ;
* ``shah_2009`` : Shah 2009, éq. 4-12 (régimes I/II/III ; refus hors domaine
  propagé tel quel) ;
* ``dobson_chato`` : Dobson & Chato 1998, éq. 4a-b, 13, 32-39.

Régime dépendant de ΔT (Cavallini, Dobson-Chato) : ΔT = T_sat − T_paroi est
celui de la cellule, obtenu par POINT FIXE sur ΔT = q / h_i(ΔT) (q au
périmètre intérieur) ; résidu mesuré, exception s'il ne converge pas.

HYPOTHÈSES DÉCLARÉES : pertes de charge négligées (pression de saturation
constante), h_o imposé, tube horizontal lisse (domaine des trois corrélations).

VALIDATION (test/ThermodynamicCycles/HEX/test_condenseur_segmente.py, 2026-12-02)
-------------------------------------------------------------------------------
Aucun essai de condenseur complet détenu (sources à fournir : item 21 (i) de
sprint/loop-energysystemmodels.md) : contrôles de COHÉRENCE.
* bilans : Q = m_f Δh_f = m_s Δh_s (rel. 1e-9) ;
* convergence en maillage (R-134a 40 °C, 4 tubes 8/9,52 mm × 6 m, eau 30 °C) :
  Q = 5 606,6 / 5 528,7 / 5 481,6 / 5 480,1 W à N = 10/20/40/80 ; prendre
  N ≥ 40 quand l'entrée est surchauffée (cellules à cheval sur la fin de
  désurchauffe) ; test : N 40 → 80 < 0,1 % ;
* le h local de chaque cellule diphasique est celui de la corrélation
  appelée directement au même (x, ΔT) (rel. 1e-9) ;
* corrélations locales validées dans leurs tests : Cavallini 2006 Fig. 11
  (R-134a, 40 °C, 8 mm, 25 points à 3 %), Shah 2009 et Dobson-Chato 1998
  vérifiés terme à terme (test/HeatTransfer/test_flow_condensation.py).
"""
from __future__ import annotations

from ThermodynamicCycles.HEX.SegmentedTubeEvaporator import (
    Object as _Segmente, SegmentedEvaporatorError)

CORRELATIONS = ('cavallini', 'shah_2009', 'dobson_chato')


class SegmentedCondenserError(SegmentedEvaporatorError):
    """Spécification incomplète ou point non calculable (condenseur)."""


class Object(_Segmente):
    CORRELATIONS = CORRELATIONS
    NOM = "Condenseur segmenté"

    def __init__(self):
        _Segmente.__init__(self)
        self.correlation = 'cavallini'
        self.dT_tol = 1e-6            # K, point fixe sur ΔT paroi
        self.dT_max_iter = 100

    def _h_diphasique(self, f, P, G, x, q):
        from HeatTransfer import FlowCondensation as FC
        if self.correlation == 'shah_2009':
            return FC.shah_2009(f, P, G, x, self.d_i)['h']
        corr = FC.cavallini_2006 if self.correlation == 'cavallini' else FC.dobson_chato_1998
        dT = 1.0
        for _ in range(int(self.dT_max_iter)):
            h = corr(f, P, G, x, self.d_i, delta_T=dT)['h']
            nouveau = q / h
            if abs(nouveau - dT) <= self.dT_tol * max(dT, 1e-3):
                return corr(f, P, G, x, self.d_i, delta_T=nouveau)['h']
            dT = nouveau
        raise SegmentedCondenserError("ΔT paroi non convergé (x = %.3f, q = %.4g W/m²)" % (x, q))


SegmentedTubeCondenser = Object
