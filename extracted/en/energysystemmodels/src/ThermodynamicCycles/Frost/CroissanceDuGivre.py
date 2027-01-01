"""CroissanceDuGivre -- modele dynamique de croissance du givre
(Modelica Croissance_Du_Givre.CroissanceDuGivre).

Discretisation de la couche de givre en Nx noeuds. A chaque pas de temps :
1. Resolution du systeme non-lineaire pour le profil T[1..Nx] avec :
   - Conduction par Kff(rho_f)
   - Diffusion de vapeur avec terme latent Lsv*Mu*f[i]*(T[i+1]-T[i])
   - Conditions limites : T[0]=Tp (paroi froide), Q[Nx]=Qsens-conduction (surface)
2. Integration explicite de :
   - delta_f (epaisseur)  : der(delta_f) = m_delta / (A_T * rho_f)
   - rho_f (densite)      : der(rho_f) = m_rho / (A_T * delta_f)
   - Frost (masse cumulee): der(Frost) = m_f

Etat persistent entre appels : T (profil), delta_f, rho_f, Frost.

VALIDATION PARTIELLE (test/ThermodynamicCycles/test_croissance_givre_sahin_1994.py, 08/12/2026)
-------------------------------------------------------------------------------------------
Sahin, Experimental Heat Transfer 7 (1994) 101-119 (`sahin_1994`), Fig. 3
p. 109 : hauteur de givre mesuree contre le temps, air 286 K, w = 0,0069
kg/kg, Re = 3 700 (canal de 12,7 mm, V = 2,11 m/s), plaque 152 x 253 mm
(Fig. 2 p. 108) a 248, 258 et 264 K. Valeurs LUES SUR L'IMAGE (+/- 0,1 mm).
Modele couple a Frost.Air (plaque plane, h = 14,6 W/m2/K), Euler 60 s :

    T plaque | 60 min : lu / calcule      | 100 min : lu / calcule
    248 K    | 3,41 / 3,46 mm (+1,5 %)    | 4,31 / 4,69 mm (+9 %)
    258 K    | 1,88 / 2,39 mm (+27 %)     | 2,61 / 3,35 mm (+28 %)
    264 K    | 1,09 / 1,70 mm (+56 %)     | 1,54 / 2,43 mm (+58 %)

Le cas a 248 K (celui du Modelica) est retrouve ; la SURESTIMATION croit
quand la paroi se rechauffe. Cause probable, non corrigee : masse volumique
initiale imposee (25 kg/m3) au lieu d'une correlation fonction de la
temperature de surface (`correlations.rho_ff`, jamais appelee), et h de
plaque plane externe pour un canal. ECART DOCUMENTE, NON CORRIGE
(invariant n. 4). Scene PyqtSimulator « Givrage d'une plaque froide
(Sahin 1994 fig. 3) », noeud 716 (famille « 2 - Froid et cryogenie »).
"""

import math

import numpy as np
import pandas as pd
from scipy.optimize import fsolve

from ThermodynamicCycles.Frost.correlations import (
    Kff, Pvsat, ECKERT_DRAKE,
)
from ThermodynamicCycles.results_frame import with_timestamp


class Object:
    INTERFACE = {'titre': 'Croissance du givre sur une ailette', 'entrees': [], 'sorties': [], 'parametres': [{'k': 'Tp', 'l': 'Température de paroi', 'u': 'K', 'defaut': 248.0}, {'k': 'A_T', 'l': "Surface d'échange", 'u': 'm²', 'defaut': 0.153824}, {'k': 'Qlat_in', 'l': "Flux latent reçu de l'air", 'u': 'W', 'defaut': 0.0}, {'k': 'Qsens_in', 'l': "Flux sensible reçu de l'air", 'u': 'W', 'defaut': 0.0}, {'k': 't', 'l': 'Pas de temps', 'u': 's', 'defaut': 60.0}, {'k': 'Nx', 'l': 'Nombre de nœuds dans le givre', 'u': '', 'defaut': 10}, {'k': 'Pt', 'l': 'Pression totale', 'u': 'Pa', 'defaut': 101300.0}, {'k': 'S_input', 'l': 'Sursaturation', 'u': '', 'defaut': 0.0}], 'choix': [], 'resultats': [{'k': 'delta_f', 'l': 'Épaisseur de givre', 'u': 'm'}, {'k': 'rho_f', 'l': 'Masse volumique du givre', 'u': 'kg/m³'}, {'k': 'Frost', 'l': 'Masse de givre cumulée', 'u': 'kg'}, {'k': 'm_f', 'l': 'Flux de givrage', 'u': 'kg/s'}, {'k': 'Ts', 'l': 'Température de surface du givre', 'u': 'K'}, {'k': 'Q_fin', 'l': "Flux transmis à l'ailette", 'u': 'W'}]}

    def __init__(self):
        # Parametres
        self.Timestamp = None
        self.Nx = 10                   # nombre de noeuds dans le givre
        self.R = 8.3143                # J/K/mol
        self.Lsv = 2834.5e3            # J/kg (chaleur latente sublimation)
        self.Mv = 0.018                # kg/mol (masse molaire vapeur)
        self.Pt = 101300.0             # Pa  (pression totale)
        self.rho_ice = 917.0           # kg/m3 (densite glace)
        self.k_par = 10.0              # parametre de Mu (Le Gall)
        self.S_input = 0.0             # sursaturation (0 par defaut)

        # Pas de temps
        self.t = 60.0                  # s -- pas pour Euler explicite

        # Inputs (depuis Fin et Air)
        self.Tp = 248.0                # K -- temp paroi (Fin)
        self.A_T = 0.506 * 0.304       # m2 (Fin)
        self.Qlat_in = 0.0             # W (Air, transfert masse via Lsv)
        self.Qsens_in = 0.0            # W (Air, conduction)

        # Etat (persiste entre calculate())
        self.T = None                  # K, list Nx (profil)
        self.delta_f = 1e-4            # m (epaisseur initiale)
        self.rho_f = 25.0              # kg/m3 (densite initiale)
        self.Frost = 0.0               # kg (masse cumulee : integrale de m_f en kg/s)
        self.converged = None          # statut fsolve MESURE au dernier pas
        self.residual = None           # max |residu| du profil au dernier pas

        # Outputs intermediaires
        self.dx = None
        self.Pv = None
        self.f = None
        self.Mu = None
        self.m_f = None
        self.m_rho = None
        self.m_delta = None
        self.Q_fin = None
        self.Ts = None
        self.df = None

        self._initialized = False

    def _initialize_state(self):
        # Profil T initial : interpolation lineaire entre Tp et 273.15K
        self.T = np.linspace(self.Tp, 273.15, self.Nx).tolist()
        self._initialized = True

    def _residuals(self, T_vec, kff_val, Mu, dx, m_f):
        """Residus du systeme non-lineaire pour le profil T."""
        N = self.Nx
        T = T_vec.tolist()

        # Pression de vapeur et f[i] a chaque noeud
        Pv = [Pvsat(T[i]) * (1 + self.S_input) for i in range(N)]
        Ds = [ECKERT_DRAKE(T[i]) for i in range(N)]
        f = [Ds[i] * (self.Mv ** 2 * self.Lsv) / (self.R ** 2 * T[i] ** 3)
             * (Pv[i] * self.Pt) / (self.Pt - Pv[i])
             for i in range(N)]

        res = np.zeros(N)
        # i = 0 (Modelica i=1) : avec paroi
        res[0] = (kff_val * (T[1] - T[0]) / dx
                  - kff_val * (T[0] - self.Tp) / dx
                  + self.Lsv * Mu * f[1] * (T[1] - T[0]) / dx)
        # i = 1..N-2 (Modelica 2..Nx-1)
        for i in range(1, N - 1):
            res[i] = (kff_val * (T[i + 1] - T[i])
                      - kff_val * (T[i] - T[i - 1])
                      + self.Lsv * Mu * f[i + 1] * (T[i + 1] - T[i])
                      - self.Lsv * Mu * f[i - 1] * (T[i] - T[i - 1]))
        # i = N-1 (Modelica Nx) : surface, conditions Q_sens + latent
        res[N - 1] = (self.Qsens_in
                      - self.A_T * kff_val * (T[N - 1] - T[N - 2]) / dx
                      + self.Lsv * m_f
                      - self.A_T * self.Lsv * Mu
                      * f[N - 2] * (T[N - 1] - T[N - 2]) / dx)
        return res

    def calculate(self):
        if not self._initialized:
            self._initialize_state()

        N = self.Nx
        self.dx = self.delta_f / N
        kff_val = Kff(self.rho_f)

        # Resistance a la diffusion (Le Gall eq. 26)
        Epsilon = self.rho_f / self.rho_ice
        F = 0.0
        self.Mu = ((1 - Epsilon) / (1 - 0.58 * Epsilon)
                   + F * self.k_par * Epsilon * (1 - Epsilon) ** self.k_par)

        # Flux massique total impose par Air
        self.m_f = self.Qlat_in / self.Lsv

        # Resolution du profil T (systeme non-lineaire) -- on sature m_f dans residuals
        T0 = np.array(self.T)
        sol = fsolve(self._residuals, T0,
                     args=(kff_val, self.Mu, self.dx, self.m_f),
                     full_output=True, xtol=1e-6)
        T_new, info, ier, msg = sol
        self.converged = bool(ier == 1)
        self.residual = float(np.max(np.abs(info['fvec'])))
        if not self.converged:
            # Corrigé le 28/09/2026 : l'échec était avalé (`pass`, « on
            # accepte la meilleure estimation ») et le profil non convergé
            # entrait dans l'état persistant (delta_f, rho_f, Frost).
            # L'état n'est PAS mis à jour : on lève avant.
            raise RuntimeError(
                "CroissanceDuGivre : profil de température non convergé "
                "(fsolve : %s ; résidu max %.3g). État (delta_f, rho_f, "
                "Frost) non mis à jour." % (msg.strip(), self.residual))
        self.T = T_new.tolist()
        self.Ts = self.T[-1]

        # Recalcul Pv et f sur la nouvelle solution
        Pv = [Pvsat(self.T[i]) * (1 + self.S_input) for i in range(N)]
        Ds = [ECKERT_DRAKE(self.T[i]) for i in range(N)]
        f = [Ds[i] * (self.Mv ** 2 * self.Lsv) / (self.R ** 2 * self.T[i] ** 3)
             * (Pv[i] * self.Pt) / (self.Pt - Pv[i])
             for i in range(N)]
        self.Pv = Pv
        self.f = f

        # Repartition m_f entre densification (m_rho) et croissance (m_delta)
        flux_diff_surface = (self.A_T * self.Mu * f[N - 2]
                             * (self.T[N - 1] - self.T[N - 2]) / self.dx)
        self.m_rho = min(flux_diff_surface, self.m_f)
        self.m_delta = self.m_f - self.m_rho

        # Q_fin
        self.Q_fin = kff_val * (self.T[0] - self.Tp) / self.dx * self.A_T

        # Integration Euler explicite
        if self.A_T > 0 and self.rho_f > 0:
            self.delta_f += self.t * self.m_delta / (self.A_T * self.rho_f)
        if self.A_T > 0 and self.delta_f > 0:
            self.rho_f += self.t * self.m_rho / (self.A_T * self.delta_f)
        self.Frost += self.t * self.m_f

        # Securisation : delta_f, rho_f >= seuils physiques
        self.delta_f = max(self.delta_f, 1e-6)
        self.rho_f = max(self.rho_f, 10.0)
        self.rho_f = min(self.rho_f, self.rho_ice * 0.95)

        self.df = pd.DataFrame(
            {'CroissanceDuGivre': [
                self.Tp - 273.15, self.Ts - 273.15, self.A_T,
                self.delta_f * 1000, self.rho_f, self.Frost,
                self.m_f * 1e6, self.m_delta * 1e6, self.m_rho * 1e6,
                self.Mu, kff_val, self.Q_fin]},
            index=['Tp_degC', 'Ts_degC', 'A_T_m2',
                   'delta_f_mm', 'rho_f_kgm3', 'Frost_kg',
                   'm_f_mgs', 'm_delta_mgs', 'm_rho_mgs',
                   'Mu', 'Kff_W_mK', 'Q_fin_W'])
        with_timestamp(self)


def integrer_avec_air(air, givre, duree_s):
    """Couple ``Frost.Air`` et ``CroissanceDuGivre`` pendant ``duree_s``
    (pas = ``givre.t``), décalé d'un pas comme le scénario du Modelica
    ``Croissance_Du_Givre.test`` : l'air donne Q_sens et Q_lat à la température
    de surface du pas précédent. Ajouté le 08/12/2026 (VA20, nœud 716) ; la
    classe elle-même est inchangée."""
    n = int(round(duree_s / givre.t))
    for _ in range(n):
        air.calculate()
        givre.Qlat_in, givre.Qsens_in = air.Q_lat, air.Q_sens
        givre.calculate()
        air.Ts = givre.Ts
    return air, givre
