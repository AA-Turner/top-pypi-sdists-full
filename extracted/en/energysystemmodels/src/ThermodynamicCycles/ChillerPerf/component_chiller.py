# -*- coding: utf-8 -*-
"""Groupe frigorifique ASSEMBLÉ À PARTIR DE SES COMPOSANTS, raccordé à ses
fluides secondaires par quatre ports.

    Cold_Inlet --> |ÉVAPORATEUR segmenté| --> Cold_Outlet   (eau glacée)
    Hot_Inlet  --> |CONDENSEUR segmenté | --> Hot_Outlet    (eau de condenseur)
    boucle frigorigène : compresseur -> condenseur -> détendeur -> évaporateur

RÉUTILISE, sans les modifier (attributs ``compressor``, ``condenser``,
``evaporator``, ``valve``, configurés par l'utilisateur) :
* ``Compressor.ReciprocatingCompressorWinandy`` (Winandy 2002) : débit et
  puissance à partir de (P_asp, h_asp, P_ref, N) ;
* ``HEX.SegmentedTubeCondenser`` / ``HEX.SegmentedTubeEvaporator`` : UA
  CALCULÉ par les coefficients locaux, géométrie donnée ;
* ``Expansion_Valve`` : détente isenthalpe.

Contrairement à ``secondary_chiller`` (températures d'évaporation et de
condensation imposées par des approches), ici les PRESSIONS sont des
INCONNUES : elles résultent de l'équilibre entre le débit aspiré par le
compresseur et ce que les échangeurs peuvent transférer. Deux équations,
écrites en enthalpie (continues dans le diphasique) :

* sortie évaporateur = vapeur surchauffée de ``superheat_K`` (détendeur
  thermostatique idéal) ;
* sortie condenseur = liquide sous-refroidi de ``subcooling_K`` (équivalent
  d'une charge ajustée ; la charge n'est pas modélisée).

Résolution : ``scipy.optimize.root`` (hybr) sur (T_sat évap, T_sat cond),
résidus MESURÉS publiés, exception si non convergé.

MAILLAGE : choisir N assez fin pour que les échangeurs convergent SANS
affinage automatique. Sinon, le maillage change d'une évaluation à l'autre et
le résidu devient discontinu. Cas mesuré : avec N = 10, ``root`` annonce une
convergence alors que le résidu mesuré à la solution vaut 1,37 K ; le calcul
est alors refusé. Avec N = 20, il converge (résidu 2,3e-7 K), mais sur UN
équilibre parmi plusieurs voisins : le résidu reste en dents de scie tant que
le maillage est grossier (une cellule est toute diphasique ou toute vapeur,
l'UA de l'évaporateur saute de ~4 % d'une branche à l'autre). Cas R-12 du
test (eau 12 / 30 °C, 0,8 / 1,2 kg/s), mesuré le 2026-12-25 :

    N   départ de root        T_evap   T_cond    EER
    20  défaut (calculate)    5,5673   38,1543   3,7142   <- rendu depuis VB33
    20  (5,65 ; 38,17)        5,6484   38,1709   3,7205
    20  (5,74 ; 38,19)        5,7360   38,1888   3,7274   <- rendu avant VB33
    40  défaut (calculate)    5,6706   38,4232   3,6996
    40  (4,0 ; 40,0)          5,6253   38,4137   3,6961
    80  (4,0 ; 40,0)          5,6092   38,5169   3,6851

Le départ par défaut vaut lui aussi (4,0 ; 40,0), à l'arrondi près des
températures d'eau relues depuis l'enthalpie : à N = 40, cela suffit à
changer de racine (cause probable, non isolée).

Les trois racines à N = 20 sont convergées (résidu <= 2,3e-7 K, tolérance
1e-3 K) ; celle que rend ``calculate`` dépend du chemin du solveur, donc de
tout changement du maillage ou des échangeurs (VB33, 2026-12-23 : 3,7274 ->
3,7142). L'écart entre équilibres voisins vaut 0,36 % à N = 20 et encore
0,10 % à N = 40 ; le maillage pèse environ 1 % sur l'EER (N = 20 contre
N = 80 : +0,8 %). Un écart d'EER inférieur à 1 % entre deux cas n'est donc
pas significatif à N = 20.

HYPOTHÈSES DÉCLARÉES : pertes de charge des échangeurs et des lignes
négligées ; aspiration du compresseur = sortie évaporateur ; refoulement =
entrée condenseur ; pas d'accumulateur ni de bouteille.

VALIDATION (test/ThermodynamicCycles/test_groupe_froid_composants.py, 2026-12-02)
-------------------------------------------------------------------------------
Aucun essai de groupe complet détenu (sources à fournir : item 21 de
sprint/loop-energysystemmodels.md) : contrôles de COHÉRENCE.
* bouclage : Q_cond = Q_évap + M (h_ref - h_asp) (rel. 1e-6) ;
* résidus de surchauffe et de sous-refroidissement < 1e-3 K ;
* sens physiques : plus d'eau au condenseur -> T_cond plus basse et EER plus
  élevé.
Composants validés séparément : Winandy 2002 (Table 1, 25 essais), corrélations
locales (Gungor-Winterton 1986, Cavallini 2006 Fig. 11, VDI G1).
"""
from __future__ import annotations

from scipy.optimize import root

from ThermodynamicCycles.Compressor import ReciprocatingCompressorWinandy as _W
from ThermodynamicCycles.Expansion_Valve import Expansion_Valve as _V
from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.HEX import SegmentedTubeCondenser as _C
from ThermodynamicCycles.HEX import SegmentedTubeEvaporator as _E


class ComponentChillerError(ValueError):
    """Spécification incomplète ou équilibre non trouvé."""


class Object:
    INTERFACE = {'titre': 'Groupe froid par composants (compresseur, condenseur, évaporateur, détendeur)', 'entrees': ['Cold_Inlet', 'Hot_Inlet'], 'sorties': ['Cold_Outlet', 'Hot_Outlet'], 'parametres': [{'k': 'fluid', 'l': 'Frigorigène (CoolProp)', 'u': '', 'defaut': None}, {'k': 'superheat_K', 'l': 'Surchauffe', 'u': 'K', 'defaut': None}, {'k': 'subcooling_K', 'l': 'Sous-refroidissement', 'u': 'K', 'defaut': None}, {'k': 'tol_K', 'l': 'Tolérance de convergence', 'u': 'K', 'defaut': 0.001}, {'k': 'max_eval', 'l': "Nombre maximal d'évaluations", 'u': '', 'defaut': 60}], 'choix': [], 'resultats': [{'k': 'Q_cold_W', 'l': 'Puissance frigorifique', 'u': 'W'}, {'k': 'Q_hot_W', 'l': 'Puissance au condenseur', 'u': 'W'}, {'k': 'W_comp_W', 'l': 'Puissance du compresseur', 'u': 'W'}, {'k': 'EER', 'l': 'EER', 'u': ''}, {'k': 'T_evap_C', 'l': "Température d'évaporation", 'u': '°C'}, {'k': 'T_cond_C', 'l': 'Température de condensation', 'u': '°C'}, {'k': 'refrigerant_flow', 'l': 'Débit de frigorigène', 'u': 'kg/s'}, {'k': 'status', 'l': 'Statut de convergence', 'u': ''}]}

    def __init__(self):
        self.Timestamp = None
        self.Cold_Inlet = FluidPort()
        self.Cold_Outlet = FluidPort()
        self.Hot_Inlet = FluidPort()
        self.Hot_Outlet = FluidPort()
        self.fluid = None                     # frigorigène (CoolProp)
        self.superheat_K = None
        self.subcooling_K = None
        self.compressor = _W.Object()
        self.condenser = _C.Object()
        self.evaporator = _E.Object()
        self.valve = _V.Object()
        self.tol_K = 1e-3
        self.max_eval = 60
        # résultats
        self.T_evap_C = self.T_cond_C = None
        self.P_evap = self.P_cond = None
        self.refrigerant_flow = None
        self.Q_cold_W = self.Q_hot_W = self.W_comp_W = None
        self.EER = None
        self.residual_K = None
        self.status = 'unknown'
        self.evaluations = 0

    def _boucle(self, Te_C, Tc_C):
        f = self.fluid
        Pe = ThermoPropsSI('P', 'T', Te_C + 273.15, 'Q', 1, f)
        Pc = ThermoPropsSI('P', 'T', Tc_C + 273.15, 'Q', 0, f)
        h_asp = ThermoPropsSI('H', 'P', Pe, 'T', Te_C + 273.15 + self.superheat_K, f)
        h_liq = ThermoPropsSI('H', 'P', Pc, 'T', Tc_C + 273.15 - self.subcooling_K, f)
        c = self.compressor
        c.Inlet.fluid, c.Inlet.P, c.Inlet.h = f, Pe, h_asp
        c.P_out = Pc
        c.calculate()
        M = c.M
        k = self.condenser
        k.Refrigerant_Inlet.fluid, k.Refrigerant_Inlet.P = f, Pc
        k.Refrigerant_Inlet.h, k.Refrigerant_Inlet.F = c.Outlet.h, M
        _copie(self.Hot_Inlet, k.Secondary_Inlet)
        k.calculate()
        v = self.valve
        v.Inlet.fluid, v.Inlet.P, v.Inlet.h, v.Inlet.F = f, Pc, k.Refrigerant_Outlet.h, M
        v.Outlet.P = Pe
        v.calculate()
        e = self.evaporator
        e.Refrigerant_Inlet.fluid, e.Refrigerant_Inlet.P = f, Pe
        e.Refrigerant_Inlet.h, e.Refrigerant_Inlet.F = v.Outlet.h, M
        _copie(self.Cold_Inlet, e.Secondary_Inlet)
        e.calculate()
        self.evaluations += 1
        cp_v = ThermoPropsSI('C', 'P', Pe, 'H', h_asp, f)
        cp_l = ThermoPropsSI('C', 'P', Pc, 'H', h_liq, f)
        # résidus en K équivalents (enthalpie / cp)
        return [(e.Refrigerant_Outlet.h - h_asp) / cp_v,
                (k.Refrigerant_Outlet.h - h_liq) / cp_l]

    def calculate(self):
        manquants = [n for n in ('fluid', 'superheat_K', 'subcooling_K')
                     if getattr(self, n) is None]
        for nom in ('Cold_Inlet', 'Hot_Inlet'):
            p = getattr(self, nom)
            if None in (p.fluid, p.P, p.h, p.F):
                manquants.append(nom)
        if manquants:
            raise ComponentChillerError("Groupe à composants : à spécifier : %s" % ", ".join(manquants))
        T_froid = ThermoPropsSI('T', 'P', self.Cold_Inlet.P, 'H', self.Cold_Inlet.h,
                                self.Cold_Inlet.fluid) - 273.15
        T_chaud = ThermoPropsSI('T', 'P', self.Hot_Inlet.P, 'H', self.Hot_Inlet.h,
                                self.Hot_Inlet.fluid) - 273.15
        self.evaluations = 0
        sol = root(lambda v: self._boucle(v[0], v[1]), [T_froid - 8.0, T_chaud + 10.0],
                   method='hybr', options={'maxfev': int(self.max_eval)})
        res = self._boucle(sol.x[0], sol.x[1])
        self.residual_K = max(abs(r) for r in res)
        self.status = 'converged' if self.residual_K < self.tol_K else 'not_converged'
        if self.status != 'converged':
            raise ComponentChillerError("équilibre non trouvé (résidu %.3g K, %s)"
                                        % (self.residual_K, sol.message))
        c, k, e = self.compressor, self.condenser, self.evaporator
        self.T_evap_C, self.T_cond_C = float(sol.x[0]), float(sol.x[1])
        self.P_evap, self.P_cond = c.Inlet.P, c.P_out
        self.refrigerant_flow = c.M
        self.Q_cold_W, self.Q_hot_W, self.W_comp_W = e.Q_W, k.Q_W, c.W_sh
        self.EER = self.Q_cold_W / self.W_comp_W
        _copie(e.Secondary_Outlet, self.Cold_Outlet)
        _copie(k.Secondary_Outlet, self.Hot_Outlet)
        return self


def _copie(src, dst):
    dst.fluid, dst.P, dst.h, dst.F = src.fluid, src.P, src.h, src.F


ComponentChiller = Object
