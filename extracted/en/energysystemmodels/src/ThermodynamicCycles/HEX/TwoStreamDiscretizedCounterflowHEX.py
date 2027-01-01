"""Two-stream counterflow heat exchanger discretized in N cells.

CONVENTION DE SIGNE (rendue explicite le 28/09/2026)
----------------------------------------------------
Le transfert est calculé cellule par cellule, Q_i = UA_i (T2 - T1) : il va
toujours du plus chaud vers le plus froid, **quel que soit le port** sur
lequel on branche le flux chaud (mesuré : 80 °C / 1 kg/s contre 20 °C /
1,5 kg/s, même puissance et mêmes sorties dans les deux branchements).

Ce qui dépend du branchement, c'est le SIGNE de ``Q_total_W`` : c'est le gain
d'enthalpie du flux 1, ``m1 (h1_out - h1_in)``. Il est positif si le flux 1
est le flux froid (branchement d'origine de ce modèle) et NÉGATIF si le flux 1
est le flux chaud (convention du cœur ``TwoStreamSteadyHEX``). Pour lire une
puissance sans ambiguïté, utiliser :

* ``Q_flow_W`` : puissance transmise du flux chaud au flux froid, toujours >= 0 ;
* ``hot_stream`` : 1 ou 2, le port qui porte le flux chaud (``None`` si aucun
  échange).

OPTION ``U_local`` (2026-12-02, défaut None = comportement inchangé au bit près)
------------------------------------------------------------------------------
Fonction ``U_local(i, h1_moy, h2_moy, Q_cellule) -> U`` (W/m²K, rapporté à A) :
coefficient global de la cellule i (1..N) évalué à l'état MOYEN de la cellule
et à sa puissance (les coefficients d'ébullition dépendent du flux q). Il
entre dans l'équation implicite de la cellule, résolue par Brent comme avant.
Sert aux échangeurs dimensionnés par segments (``SegmentedTubeEvaporator``).

VALIDATION (09/12/2026, VA90)
-----------------------------
Çengel & Ghajar, *Heat and Mass Transfer* 5e éd. SI (2015), Example 11-4
p. 668-669 (``cengel_2015``, relu) : double tube à contre-courant, eau
1,2 kg/s de 20 à 80 °C chauffée par 2 kg/s d'eau géothermale à 160 °C,
U = 640 W/(m² K), A = 5,12 m² publiés. Rejoué en vérification (U, A donnés,
eau CoolProp à 10 bar des deux côtés) : Q 301,2 kW pour 301, sortie froide
80,01 °C pour 80, sortie chaude 124,88 °C pour 125 (le livre prend cp 4,31
kJ/(kg K) pour l'eau géothermale, CoolProp ~4,28 à 140 °C). Maillage : N 10 →
160, Q varie de 3,7e-5. Test : test/ThermodynamicCycles/HEX/
test_discretise_contre_courant_cengel_11_4.py.
"""

import warnings

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
import pandas as pd
from ThermodynamicCycles.HEX.stream_table import completer, lignes_courant


class Object:
    INTERFACE = {'titre': 'Échangeur contre-courant discrétisé', 'entrees': ['Inlet1', 'Inlet2'], 'sorties': ['Outlet1', 'Outlet2'], 'parametres': [{'k': 'U', 'l': 'Coefficient d’échange global', 'u': 'W/m2.K', 'defaut': 200.0}, {'k': 'A', 'l': 'Surface d’échange', 'u': 'm2', 'defaut': 10.0}, {'k': 'N', 'l': 'Nombre de cellules', 'u': '', 'defaut': 10}], 'choix': [], 'resultats': [{'k': 'Q_flow_W', 'l': 'Puissance échangée (chaud vers froid)', 'u': 'W'}, {'k': 'converged', 'l': 'Convergence', 'u': ''}, {'k': 'N_used', 'l': 'Nombre de cellules retenu', 'u': ''}, {'k': 'T1_profile_degC', 'l': 'Profil de température côté 1', 'u': '°C'}]}

    def __init__(self):
        self.Timestamp = None

        self.Inlet1 = FluidPort()
        self.Outlet1 = FluidPort()
        self.Inlet2 = FluidPort()
        self.Outlet2 = FluidPort()

        self.U = 200.0
        self.A = 10.0
        self.N = 10
        self.max_iter = 200
        self.tol = 1e-3
        self.U_local = None        # option : U par cellule (voir docstring)
        self.refine_max = 4        # doublements de N tentés si le tir échoue
        self.N_used = None         # maillage réellement retenu (mesuré)

        self.Q_total_W = None      # gain du flux 1 : m1 (h1_out - h1_in), signé
        self.Q_flow_W = None       # chaud -> froid, toujours >= 0
        self.hot_stream = None     # 1 ou 2 (None si aucun échange)
        self.converged = None
        self.residual = None
        self.T1_profile_degC = None
        self.T2_profile_degC = None
        self.df = []

    def calculate(self):
        """Résout l'échangeur sur N cellules. AFFINAGE (02/12/2026) : si le
        tir ne converge pas, N est doublé jusqu'à ``refine_max`` fois et le
        maillage retenu est publié dans ``N_used``. Cause mesurée : une cellule
        dont le NTU propre (UA_i / C du côté le plus faible) est grand n'a pas
        de solution dans les bornes de température avec l'équation de cellule
        trapézoïdale (R134a surchauffé, C = 27 W/K, UA_i = 160 W/K : NTU 6 ;
        résidu 6,6 kJ/kg). Un cas qui converge à N ne passe pas par ici :
        résultat inchangé au bit près."""
        N0 = self.N
        try:
            for k in range(max(0, int(self.refine_max)) + 1):
                self.N = N0 * 2 ** k
                with warnings.catch_warnings(record=True) as avis:
                    warnings.simplefilter('always')
                    ok = self._calculate_N()
                if ok:
                    break
            self.N_used = self.N
        finally:
            self.N = N0
        if not ok:
            for a in avis:
                warnings.warn(a.message, a.category, stacklevel=2)

    def _calculate_N(self):
        f1 = self.Inlet1.fluid
        f2 = self.Inlet2.fluid
        P1 = self.Inlet1.P
        P2 = self.Inlet2.P
        h1_in = self.Inlet1.h
        h2_in = self.Inlet2.h
        m1 = self.Inlet1.F if self.Inlet1.F is not None else 0.0
        m2 = self.Inlet2.F if self.Inlet2.F is not None else 0.0
        N = self.N

        UA_per_node = self.U * self.A / N
        U_local, A_cellule = self.U_local, self.A / N

        if m1 < 1e-9 or m2 < 1e-9 or UA_per_node <= 0:
            self.Q_total_W = 0.0
            self.Q_flow_W = 0.0
            self.hot_stream = None
            self.Outlet1.fluid = f1
            self.Outlet1.P = P1
            self.Outlet1.h = h1_in
            self.Outlet1.F = m1
            self.Outlet2.fluid = f2
            self.Outlet2.P = P2
            self.Outlet2.h = h2_in
            self.Outlet2.F = m2
            return

        # Resolution par TIR (10/11/2026). L'ancien solveur relaxait les deux
        # profils en meme temps (Jacobi, alpha = 0,5) : sur un contre-courant
        # EQUILIBRE (C1 ~ C2) a grand NTU, il divergeait -- mesure : air/air,
        # 5,807 kg/s de chaque cote, UA = 20 000 W/K (NTU 3,4), enthalpie
        # partie sous 1 J/kg puis refus de CoolProp. Il ecretait aussi les
        # enthalpies a 1 J/kg (`max(h, 1.0)`), faux pour toute reference
        # d'enthalpie negative. Memes equations de cellule qu'avant :
        #     Q_i = UA_i (T2_moy - T1_moy),  h1 += Q_i/m1,  h2 += Q_i/m2
        # (le courant 2 s'ecoule de N vers 0). On marche de 0 a N a partir
        # d'une enthalpie de SORTIE du courant 2 supposee, et on la regle pour
        # retrouver son enthalpie d'entree en N : residu monotone, encadre par
        # les deux temperatures d'entree, resolu par Brent.
        from scipy.optimize import brentq

        def T_1(h):
            return ThermoPropsSI('T', 'P', P1, 'H', h, f1)

        def T_2(h):
            return ThermoPropsSI('T', 'P', P2, 'H', h, f2)

        class _HorsBornes(Exception):
            """La marche quitte [T_min, T_max] des entrees : estimation a rejeter.
            `signe` : +1 si Q est trop fort (h1 et h2 montent ensemble), -1 sinon."""
            def __init__(self, signe):
                Exception.__init__(self)
                self.signe = signe

        def marcher(h2_sortie):
            h1 = [h1_in] + [0.0] * N
            h2 = [h2_sortie] + [0.0] * N
            t1_g, t2_g = T_1(h1_in), T_2(h2_sortie)
            marge1 = 1e-9 * (h1_hi - h1_lo) + 1e-9
            marge2 = 1e-9 * (h2_hi - h2_lo) + 1e-9
            for i in range(1, N + 1):
                # Equation implicite de la cellule, g(Q) = 0, resolue par Brent
                # sur l'intervalle des Q qui laissent les deux enthalpies aval
                # dans leurs bornes. (Un point fixe Q <- Q_n(Q) diverge des que
                # UA_i/2 |1/C2 - 1/C1| > 1 : regenerateur CO2 supercritique de
                # Gicquel, N = 20, « cellule 1 non resolue ».)
                q_bas = max((h1_lo - marge1 - h1[i - 1]) * m1,
                            (h2_lo - marge2 - h2[i - 1]) * m2)
                q_haut = min((h1_hi + marge1 - h1[i - 1]) * m1,
                             (h2_hi + marge2 - h2[i - 1]) * m2)

                def g(Q, i=i, t1_g=t1_g, t2_g=t2_g):
                    t1_d = T_1(h1[i - 1] + Q / m1)
                    t2_d = T_2(h2[i - 1] + Q / m2)
                    if U_local is None:
                        ua = UA_per_node
                    else:
                        ua = U_local(i, h1[i - 1] + 0.5 * Q / m1,
                                     h2[i - 1] + 0.5 * Q / m2, Q) * A_cellule
                    return Q - ua * (0.5 * (t2_g + t2_d) - 0.5 * (t1_g + t1_d))

                if q_haut <= q_bas:
                    raise _HorsBornes(+1 if h2[i - 1] > 0.5 * (h2_lo + h2_hi) else -1)
                g_bas, g_haut = g(q_bas), g(q_haut)
                if g_bas == 0.0:
                    Q = q_bas
                elif g_haut == 0.0:
                    Q = q_haut
                elif g_bas * g_haut > 0.0:
                    # pas de racine admissible : elle est au-dela de la borne
                    # dont le residu est le plus petit.
                    raise _HorsBornes(+1 if abs(g_haut) < abs(g_bas) else -1)
                else:
                    Q = brentq(g, q_bas, q_haut,
                               xtol=1e-13 * (abs(q_bas) + abs(q_haut) + 1.0), rtol=1e-14)
                h1[i] = h1[i - 1] + Q / m1
                h2[i] = h2[i - 1] + Q / m2
                t1_g, t2_g = T_1(h1[i]), T_2(h2[i])
            return h1, h2

        T1_in, T2_in = T_1(h1_in), T_2(h2_in)
        h2_extreme = ThermoPropsSI('H', 'P', P2, 'T', T1_in, f2)   # sortie a T1_in
        h1_extreme = ThermoPropsSI('H', 'P', P1, 'T', T2_in, f1)   # sortie a T2_in
        h1_lo, h1_hi = sorted((h1_in, h1_extreme))
        h2_lo, h2_hi = sorted((h2_in, h2_extreme))
        bas, haut = h2_lo, h2_hi
        tir_interrompu = False
        if haut - bas <= 0.0:
            h1, h2 = [h1_in] * (N + 1), [h2_in] * (N + 1)
        else:
            def residu(h2_sortie):
                try:
                    return marcher(h2_sortie)[1][N] - h2_in
                except _HorsBornes as ecart:
                    return ecart.signe * (haut - bas)
            # `max_iter` borne les iterations du tir ; s'il est atteint, on garde
            # la derniere estimation et le residu MESURE ci-dessous le dira.
            h2_out = brentq(residu, bas, haut, xtol=1e-12 * (abs(haut) + abs(bas) + 1.0),
                            rtol=1e-14, maxiter=max(1, int(self.max_iter)),
                            full_output=True, disp=False)[0]
            try:
                h1, h2 = marcher(h2_out)
            except _HorsBornes:
                # estimation finale encore hors bornes (tir interrompu) : profils
                # non determines, on publie les entrees et un residu infini.
                h1, h2 = [h1_in] * (N + 1), [h2_in] * (N + 1)
                tir_interrompu = True
        max_dh = float("inf") if tir_interrompu else abs(h2[N] - h2_in)
        # Statut MESURE (28/09/2026) : ecart d'enthalpie du courant 2 a son
        # entree apres le tir ; critere absolu tol * 4180 J/kg.
        self.converged = bool(max_dh < self.tol * 4180)
        self.residual = max_dh
        if not self.converged:
            warnings.warn(
                f"TwoStreamDiscretizedCounterflowHEX : non convergé (écart "
                f"d'enthalpie {max_dh:.3g} J/kg > {self.tol * 4180:.3g} J/kg) ; "
                f"converged = False.", RuntimeWarning, stacklevel=2)
        T1 = [ThermoPropsSI('T', 'P', P1, 'H', h1[i], f1) for i in range(N + 1)]
        T2 = [ThermoPropsSI('T', 'P', P2, 'H', h2[i], f2) for i in range(N + 1)]
        self.T1_profile_degC = [t - 273.15 for t in T1]
        self.T2_profile_degC = [t - 273.15 for t in T2]

        self.Q_total_W = m1 * (h1[N] - h1[0])
        self.Q_flow_W = abs(self.Q_total_W)
        if self.Q_total_W > 0:
            self.hot_stream = 2
        elif self.Q_total_W < 0:
            self.hot_stream = 1
        else:
            self.hot_stream = None

        self.Outlet1.fluid = f1
        self.Outlet1.P = P1
        self.Outlet1.h = h1[N]
        self.Outlet1.F = m1
        self.Outlet2.fluid = f2
        self.Outlet2.P = P2
        self.Outlet2.h = h2[0]
        self.Outlet2.F = m2

        self.df = pd.DataFrame(
            {'HEX_Discretized': [self.Timestamp, f1, f2, m1, m2, N,
                                 T1[0] - 273.15, T1[N] - 273.15,
                                 T2[N] - 273.15, T2[0] - 273.15,
                                 self.Q_total_W / 1000.0, self.Q_flow_W / 1000.0,
                                 self.hot_stream, self.U * self.A]},
            index=['Timestamp', 'fluid1', 'fluid2', 'F1_kgs', 'F2_kgs', 'N',
                   'T1in_degC', 'T1out_degC', 'T2in_degC', 'T2out_degC',
                   'Q_kW', 'Q_hot_to_cold_kW', 'hot_stream', 'UA_WK']
        )
        self.df = completer(
            self.df,
            lignes_courant("côté 1", self.Inlet1, self.Outlet1, self.Q_total_W, T_entree=T1[0] - 273.15,
                           T_sortie=T1[N] - 273.15),
            lignes_courant("côté 2", self.Inlet2, self.Outlet2, self.Q_total_W, T_entree=T2[N] - 273.15,
                           T_sortie=T2[0] - 273.15))
        return self.converged


TwoStreamDiscretizedCounterflowHEX = Object
