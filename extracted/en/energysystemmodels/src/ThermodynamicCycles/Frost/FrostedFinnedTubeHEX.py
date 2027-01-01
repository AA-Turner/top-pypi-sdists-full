"""FrostedFinnedTubeHEX -- echangeur tube-ailettes en condition de givrage.

Implementation fidele du modele these Hadid (2012)
[https://pastel.hal.science/tel-01674498v1] section 6 du chapitre 2,
avec corrélations VALIDEES experimentalement (60 essais maquettes M01-M04) :

  - Côté air     : Briggs-Young recalee Hadid (eq 2.91, +-8%)
  - Transfert masse : fonction de Lewis recalee (eq 2.90, +-15%)
  - Côté refrigerant : laminaire non etabli (eq 2.87) ou Dittus-Boelter
  - Pertes de pression : Vampola modifiee Hadid (eq 2.92)
  - Croissance givre : modele 1D N noeuds (deja dans Frost/CroissanceDuGivre)

Couplages physiques :
  Air humide --[h_a, h_m]--> [givre] --[K_ff/delta_f]--> ailette --[Tube]--> refrigerant

Couplage (``couplage = 'hadid_2012'``, defaut depuis le 10/12/2026, VB57)
---------------------------------------------------------------------
A chaque sous-pas, une seule inconnue, la surface du givre Ts, ferme :
  air      : Q_sens = m_a Cp (T_in - T_out) = h_a A (T_moy - Ts)   (2.53, 2.60, 2.61)
             m_f = m_a (w_in - w_out) = h_m A (w_moy - ws)         (2.54, 2.55, 2.62, 2.63)
  givre    : (k_f + Lsv mu f(T)) dT/dx = Q_tot / A, de la paroi Tw a Ts (2.21, 2.25) ;
             premiere maille en conduction seule (paroi impermeable, 2.26)
  tube     : Ti = Tw - Q_tot ln(d_r/d_i) / (2 pi k L)              (2.64)
  fluide   : Q_tot = h_i A_i (Ti - T_ref), T_ref moyenne entree/sortie (2.66 a 2.68)
Le residu sur Ts est publie (``residual``, K). delta_f et rho_f avancent par
``n_substeps_frost`` sous-pas d'Euler (eq. 2.13) ; delta_f rho_f A conserve la
masse deposee.

FACTEUR DE SURSATURATION : l'eq. 2.89 p. 109 est imprimee avec Pv(air) au
denominateur, ce qui borne S a 1. Or les figures 2.34 et 2.41 (p. 110 et 114)
montrent S jusqu'a 3 et 1,13. Sur la figure 2.41, S et Ts sont traces ensemble :
avec Pvsat(Ts) au denominateur, trois points lus donnent la meme vapeur d'eau
(722, 725 et 712 Pa). C'est donc S = (Pv - Pvsat(Ts)) / Pvsat(Ts) qui alimente
la fonction de Lewis (2.90).

``couplage = 'historique'`` garde l'ancien calcul au bit pres. Il est FAUX : le
frigoporteur n'y agit qu'au premier pas et le resultat depend du pas de temps
(941 g de givre a 60 s, 432 g a 1 s sur le meme cas). Pour comparaison seulement.

Refus (aucun etat modifie) : surface au-dessus de 0 degC (``HorsGivrageError``),
passage ferme (``PassageObstrueError``), fluide inconnu ou hors domaine CoolProp.

VALIDATION (test/ThermodynamicCycles/test_frosted_hex_couplage_hadid.py)
-----------------------------------------------------------------------
* Fermeture : les equations 2.53 a 2.68 sont recalculees dans le test.
* Pas de temps : 1 800 s a 60 s (30 sous-pas) et a 1 s, givre a 0,1 % pres.
* Figure 2.41 p. 114, debit constant, valeurs LUES sur l'image. L'essai n'est pas
  nomme ; la vapeur d'eau (722 Pa, soit 83 % a 5 degC), h_a et Ts initiaux
  designent M03P3 a 5 degC et frigoporteur a -25 degC (IDENTIFICATION DEDUITE) :

      temps | h_a lu / calcule | Ts lue / calculee     | S lu / calcule
      0     | 59,5 / 58,3      | -4,85 / -4,95 degC    | 0,775 / 0,789
      1 h   | 38,5 / 37,9      | -5,87 / -6,98 degC    | 0,945 / 1,130

  h_a est suivi a 2 %. ECART NON EXPLIQUE : Ts baisse de 2,0 K au lieu de 1,0 K.
* Les precisions de la these (flux sensible 8 %, givre 15 %, total 12 %) restent
  celles de ses 60 essais, non tabules : elles ne sont pas verifiees ici.

Variables d'etat dynamiques (persistent entre calculate()) :
  - delta_f   : epaisseur couche de givre (m)
  - rho_f     : densite givre (kg/m3)
  - T-profile : temperatures dans la couche de givre (K)
  - Frost     : masse cumulee (kg)

Convention :
  - Inlet_air, Outlet_air         : FluidPort cote air (humid air)
  - Inlet_ref, Outlet_ref         : FluidPort cote refrigerant
  Mais les FluidPort ne supportent pas l'humidite -> on stocke HR_in
  comme parametre de classe pour l'instant.

ECART DECLARE, NON CORRIGE (08/12/2026, VA21 -- test_frosted_hex_vitesse_frontale.py)
-----------------------------------------------------------------------------------
Les N_T tubes sont tous mis EN PARALLELE face a l'air : V_face = m_a /
(N_T rho S_face L_T). Pour une batterie de N_r rangs de N_T / N_r tubes, la
vitesse frontale reelle est N_r fois plus grande. Maquette M01P3 de
`hadid_2012` (Tableau 2.1 p. 63 : 3 rangs ; p. 98 : 4 tubes par rang, 12
elements de 0,254 m) a 1 m/s frontal : le modele calcule 0,333 m/s. Le
corriger changerait le defaut (scenes et tests figes) : a ajouter en
option (nombre de tubes par rang). Validation sur les essais de la these
BLOQUEE : les resultats ne sont publies qu'en courbes (Fig. 2.9 p. 73 :
flux sensible initial lu 1,00 / 0,92 / 0,91 / 0,75 kW a 1 m/s pour M01P3 a
M04P3), sans l'humidite ni le debit de frigoporteur de chaque essai, et la
these impose le debit d'air MESURE au cours du temps (p. 98).
"""

import math
import warnings

import numpy as np
import pandas as pd
from scipy.optimize import brentq, fsolve
from ThermodynamicCycles.FluidPort.FluidPort import ThermoPropsSI

from ThermodynamicCycles.Frost.correlations import (
    Kff, Pvsat, ECKERT_DRAKE, Humid_absolue, P_de_vap,
)
from ThermodynamicCycles.Frost.correlations_thesis import (
    Briggs_Young_dry, Briggs_Young_frosted,
    supersaturation_factor, Lewis_function_Hadid, mass_transfer_coefficient,
    Vampola_dP_frosted, Robinson_Briggs_dP_dry,
    Nu_internal_laminar_developing, Nu_internal_DittusBoelter,
    hydraulic_diameter_Vampola,
)
from ThermodynamicCycles.Frost.TubeFinGeometry import Object as TubeFinGeometry


COUPLAGES = ('hadid_2012', 'historique')
CP_VAPEUR = 1826.6          # J/kg/K, these p. 93


class HorsGivrageError(ValueError):
    """Surface au-dessus de 0 degC : ni givre, ni fonte dans ce modele."""


class Object:
    INTERFACE = {
        'titre': 'Échangeur tube-ailettes en conditions givrantes',
        'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'T_in_air', 'l': "Température d'entrée de l'air", 'u': 'K', 'defaut': 286.0},
            {'k': 'P_air', 'l': "Pression de l'air", 'u': 'Pa', 'defaut': 101325.0},
            {'k': 'HR_in', 'l': "Humidité relative de l'air entrant", 'u': '-', 'defaut': 0.5},
            {'k': 'm_a', 'l': "Débit d'air", 'u': 'kg/s', 'defaut': 0.22},
            {'k': 'fluid_ref', 'l': 'Frigoporteur', 'u': '-', 'defaut': 'INCOMP::AS55'},
            {'k': 'T_in_ref', 'l': "Température d'entrée du frigoporteur", 'u': 'K', 'defaut': 233.15},
            {'k': 'm_ref', 'l': 'Débit du frigoporteur', 'u': 'kg/s', 'defaut': 0.5},
            {'k': 't', 'l': 'Pas de temps', 'u': 's', 'defaut': 60.0},
        ],
        'choix': [
            {'k': 'couplage', 'l': 'Couplage des bilans', 'options': ['hadid_2012', 'historique'], 'defaut': 'hadid_2012'},
            {'k': 'use_frosted_correlation', 'l': 'Corrélation air givré (éq. 2.91)', 'options': [True, False], 'defaut': True},
        ],
        'resultats': [
            {'k': 'Q_total', 'l': 'Puissance totale échangée', 'u': 'W'},
            {'k': 'Q_sens', 'l': 'Puissance sensible', 'u': 'W'},
            {'k': 'Q_lat', 'l': 'Puissance latente', 'u': 'W'},
            {'k': 'T_out_air', 'l': "Température de sortie de l'air", 'u': 'K'},
            {'k': 'T_out_ref', 'l': 'Température de sortie du frigoporteur', 'u': 'K'},
            {'k': 'HR_out', 'l': "Humidité relative de l'air sortant", 'u': '-'},
            {'k': 'dP_air', 'l': 'Perte de charge côté air', 'u': 'Pa'},
            {'k': 'delta_f', 'l': 'Épaisseur de givre', 'u': 'm'},
        ],
    }

    def __init__(self):
        self.Timestamp = None

        # ----- Geometrie (instanciee mais parametrable) -----
        self.geom = TubeFinGeometry()

        # ----- Conditions amont air -----
        self.fluid_air = 'air'
        self.T_in_air = 286.0           # K
        self.P_air = 101325.0           # Pa
        self.HR_in = 0.50               # humidite relative
        self.m_a = 0.22                 # kg/s -- debit d'air (peut chuter avec dP)
        self.use_frosted_correlation = True  # True: eq 2.91, False: eq 2.83

        self.couplage = 'hadid_2012'    # ou 'historique' (faux, voir docstring)

        # ----- Conditions amont refrigerant -----
        # Temper -55, le frigoporteur des essais (these p. 64)
        self.fluid_ref = 'INCOMP::AS55'
        self.T_in_ref = 233.15          # K (-40 degC)
        self.P_ref = 2e5                # Pa
        self.m_ref = 0.5                # kg/s -- debit refrigerant (frigoporteur)

        # ----- Constantes physiques -----
        self.Cp_a = 1006.0              # J/kg/K -- air sec
        self.rho_a = 1.198              # kg/m3
        self.mu_a = 1.82e-5             # Pa.s
        self.k_a = 0.02581              # W/m/K
        self.Lsv = 2834.5e3             # J/kg

        # ----- Pas de temps & integration -----
        self.t = 60.0                   # s
        self.n_substeps_frost = 30      # sous-pas de delta_f et rho_f dans t

        # ----- Etat dynamique -----
        self.delta_f = 1e-5             # m -- epaisseur initiale givre
        self.rho_f = 25.0               # kg/m3 -- densite initiale givre
        self.Frost = 0.0                # kg -- masse cumulee
        self.T_frost = None             # profil T dans le givre (Nx noeuds)
        self.Nx_frost = 4               # nombre de noeuds dans le givre (these: Nx=4)

        # ----- Sorties (mises a jour par calculate()) -----
        self.V_face = None              # vitesse frontale (m/s)
        self.V_max = None               # vitesse a S_min (m/s)
        self.Re_d = None
        self.Pr = None
        self.Nu_air = None
        self.h_a = None                 # coeff air (W/m2/K)
        self.h_m = None                 # coeff masse
        self.S_super = None             # facteur sursaturation
        self.Le_f = None                # fonction de Lewis
        self.h_i = None                 # coeff refrigerant (W/m2/K)
        self.Re_ref = None
        self.Q_sens = None              # W
        self.Q_lat = None               # W
        self.Q_total = None             # W
        self.T_out_air = None           # K
        self.HR_out = None
        self.sursature_out = None       # True si HR_out > 1 (écart connu)
        self.T_out_ref = None           # K
        self.T_s_givre = None           # K (surface du givre, T[Nx])
        self.T_p = None                 # K (paroi ailette)
        self.dP_air = None              # Pa
        self.m_f = None                 # kg/s flux d'eau
        self.T_i = None                 # K (paroi interne du tube)
        self.residual = None            # K, ecart de fermeture sur Ts
        self.df = None

        self._initialized = False

    # ------------------------------------------------------------------
    # Initialisation T-profile
    # ------------------------------------------------------------------
    def _init_state(self):
        Tinit = self.T_in_ref + 5.0  # initialisation legerement au-dessus de Tref
        self.T_frost = [Tinit] * self.Nx_frost
        self._initialized = True

    # ------------------------------------------------------------------
    # Solveur frost growth (N noeuds 1D, similaire CroissanceDuGivre)
    # ------------------------------------------------------------------
    def _solve_frost_profile(self, Tp, A_T, Qsens, Qlat):
        """Resout le profil T dans la couche de givre.
        Returns (T_new, m_f, m_rho, m_delta).
        """
        Nx = self.Nx_frost
        R = 8.3143
        Lsv = self.Lsv
        Mv = 0.018
        Pt = 101300.0
        rho_ice = 917.0
        F = 0.0
        k_par = 10.0
        S_input = 0.0  # sursaturation interne (pas le S exterieur)

        kff_val = Kff(self.rho_f)
        Epsilon = self.rho_f / rho_ice
        Mu_diff = ((1 - Epsilon) / (1 - 0.58 * Epsilon)
                   + F * k_par * Epsilon * (1 - Epsilon) ** k_par)
        m_f = Qlat / Lsv
        dx = self.delta_f / Nx

        def residuals(T_vec):
            T = T_vec.tolist()
            Pv = [Pvsat(T[i]) * (1 + S_input) for i in range(Nx)]
            Ds = [ECKERT_DRAKE(T[i]) for i in range(Nx)]
            f = [Ds[i] * (Mv ** 2 * Lsv) / (R ** 2 * T[i] ** 3)
                 * (Pv[i] * Pt) / (Pt - Pv[i]) for i in range(Nx)]

            res = np.zeros(Nx)
            res[0] = (kff_val * (T[1] - T[0]) / dx
                      - kff_val * (T[0] - Tp) / dx
                      + Lsv * Mu_diff * f[1] * (T[1] - T[0]) / dx)
            for i in range(1, Nx - 1):
                res[i] = (kff_val * (T[i + 1] - T[i])
                          - kff_val * (T[i] - T[i - 1])
                          + Lsv * Mu_diff * f[i + 1] * (T[i + 1] - T[i])
                          - Lsv * Mu_diff * f[i - 1] * (T[i] - T[i - 1]))
            res[Nx - 1] = (Qsens
                           - A_T * kff_val * (T[Nx - 1] - T[Nx - 2]) / dx
                           + Lsv * m_f
                           - A_T * Lsv * Mu_diff
                           * f[Nx - 2] * (T[Nx - 1] - T[Nx - 2]) / dx)
            return res

        T0 = np.array(self.T_frost)
        sol, info, ier, msg = fsolve(residuals, T0, full_output=True, xtol=1e-6)
        T_new = sol.tolist()

        # Recalcul f[i] pour repartition m_rho/m_delta
        Pv = [Pvsat(T_new[i]) * (1 + S_input) for i in range(Nx)]
        Ds = [ECKERT_DRAKE(T_new[i]) for i in range(Nx)]
        f = [Ds[i] * (Mv ** 2 * Lsv) / (R ** 2 * T_new[i] ** 3)
             * (Pv[i] * Pt) / (Pt - Pv[i]) for i in range(Nx)]

        flux_diff_surface = (A_T * Mu_diff * f[Nx - 2]
                             * (T_new[Nx - 1] - T_new[Nx - 2]) / dx)
        m_rho = min(flux_diff_surface, m_f)
        m_delta = m_f - m_rho
        return T_new, m_f, m_rho, m_delta

    # ------------------------------------------------------------------
    # Couplage de la these (eq. 2.50 a 2.68)
    # ------------------------------------------------------------------
    def _proprietes_ref(self):
        try:
            return tuple(ThermoPropsSI(k, 'P', self.P_ref, 'T', self.T_in_ref,
                                       self.fluid_ref) for k in 'DVLC')
        except Exception as exc:
            raise ValueError(
                "FrostedFinnedTubeHEX : proprietes de %r introuvables a %.2f degC "
                "et %.3g Pa (%s). Frigoporteur de la these : 'INCOMP::AS55' "
                "(Temper -55)." % (self.fluid_ref, self.T_in_ref - 273.15,
                                   self.P_ref, exc)) from exc

    def _w(self, Pv):
        """Humidite absolue, eq. 2.52, a la pression ``P_air``."""
        return 0.62198 * Pv / (self.P_air - Pv)

    def _f(self, T):
        """f(T), eq. 2.21 (kg/m/s/K)."""
        Pv = Pvsat(T)
        return (ECKERT_DRAKE(T) * 0.018 ** 2 * self.Lsv / (8.3143 ** 2 * T ** 3)
                * Pv * self.P_air / (self.P_air - Pv))

    def _profil(self, Tw, q, k_f, mu, dx):
        """Temperatures des noeuds du givre pour le flux q (W/m2), de Tw vers Ts."""
        T = [Tw + q * dx / k_f]
        for _ in range(self.Nx_frost - 1):
            T1 = T[-1]
            for _ in range(50):
                # plafond : sans effet a la solution, ou T <= Ts < T_in_air
                T_face = min(0.5 * (T[-1] + T1), self.T_in_air)
                T2 = T[-1] + q * dx / (k_f + self.Lsv * mu * self._f(T_face))
                fini = abs(T2 - T1) < 1e-10
                T1 = T2
                if fini:
                    break
            T.append(T1)
        return T

    def _resoudre(self, ref):
        """Ferme air, givre, tube et frigoporteur pour l'etat (delta_f, rho_f)."""
        rho_ref, mu_ref, k_ref, Cp_ref = ref
        g = self.geom
        g.delta_f = self.delta_f
        g.calculate()
        A = g.A_T * g.N_T
        # air (tubes en parallele : voir l'ecart VA21)
        V_face = self.m_a / g.N_T / (self.rho_a * g.S_face * g.L_T)
        V_max = V_face * g.S_face / g.S_min
        Re_d = g.d_r * self.rho_a * V_max / self.mu_a
        Pr = self.mu_a * self.Cp_a / self.k_a
        nusselt = (Briggs_Young_frosted if self.use_frosted_correlation
                   else Briggs_Young_dry)
        Nu = nusselt(Re_d, g.H, g.s, g.Y_eff, Pr)
        h_a = Nu * self.k_a / g.d_r
        # frigoporteur
        Re_ref = 4.0 * self.m_ref / g.N_T / (math.pi * g.d_i * mu_ref)
        Pr_ref = Cp_ref * mu_ref / k_ref
        Nu_ref = (Nu_internal_laminar_developing(Re_ref, Pr_ref, g.d_i, g.L_T)
                  if Re_ref < 2300 else
                  Nu_internal_DittusBoelter(Re_ref, Pr_ref, heating=True))
        h_i = Nu_ref * k_ref / g.d_i
        R_tube = math.log(g.d_r / g.d_i) / (2 * math.pi * g.k_tube * g.L_T * g.N_T)
        R_ref = 1.0 / (h_i * g.A_int * g.N_T)
        # givre
        k_f = Kff(self.rho_f)
        eps = self.rho_f / 917.0
        mu = (1 - eps) / (1 - 0.58 * eps)                       # eq. 2.16
        dx = self.delta_f / self.Nx_frost
        Pv_in = P_de_vap(self.T_in_air, self.HR_in)
        w_in = self._w(Pv_in)

        def bilan(Ts):
            Q_sens = (self.T_in_air - Ts) / (1 / (h_a * A)
                                             + 1 / (2 * self.m_a * self.Cp_a))
            S = supersaturation_factor(Pv_in, Pvsat(Ts), reference='surface')
            Le = Lewis_function_Hadid(S)
            m_f, h_m = 0.0, 0.0
            if S > 0:
                for _ in range(4):           # Cp_ah suit w_moy (2.59), effet < 1 %
                    w_moy = w_in - m_f / (2 * self.m_a)
                    h_m = mass_transfer_coefficient(
                        h_a, Le, self.Cp_a + w_moy * CP_VAPEUR)
                    if h_m > 0:
                        m_f = ((w_in - self._w(Pvsat(Ts)))
                               / (1 / (h_m * A) + 1 / (2 * self.m_a)))
            Q = Q_sens + self.Lsv * m_f
            T_i = self.T_in_ref + Q / (2 * self.m_ref * Cp_ref) + Q * R_ref
            T_w = T_i + Q * R_tube
            T = self._profil(T_w, Q / A, k_f, mu, dx)
            return dict(Q_sens=Q_sens, m_f=m_f, Q=Q, S=S, Le=Le, h_m=h_m, T_i=T_i,
                        T_w=T_w, T=T, residu=T[-1] - Ts)

        if not self.T_in_ref < self.T_in_air:
            raise HorsGivrageError(
                "FrostedFinnedTubeHEX : frigoporteur a %.2f degC, pas plus froid que "
                "l'air (%.2f degC)" % (self.T_in_ref - 273.15, self.T_in_air - 273.15))
        # residu decroissant avec Ts : > 0 au frigoporteur, < 0 a l'air
        Ts = brentq(lambda t: bilan(t)['residu'], self.T_in_ref, self.T_in_air,
                    xtol=1e-9)
        if Ts >= 273.15:
            raise HorsGivrageError(
                "FrostedFinnedTubeHEX : surface a %.2f degC, au-dessus de 0 degC. Le "
                "modele ne decrit ni la condensation ni la fonte du givre."
                % (Ts - 273.15))
        b = bilan(Ts)
        diffuse = (A * mu * self._f(0.5 * (b['T'][-1] + b['T'][-2]))
                   * (b['T'][-1] - b['T'][-2]) / dx)
        b.update(Ts=Ts, m_rho=min(diffuse, b['m_f']), A=A, w_in=w_in, V_face=V_face,
                 V_max=V_max, Re_d=Re_d, Pr=Pr, Nu=Nu, h_a=h_a, h_i=h_i, Re_ref=Re_ref,
                 Cp_ref=Cp_ref)
        return b

    def _calculate_hadid(self):
        if self.Nx_frost < 2 or int(self.n_substeps_frost) < 1:
            raise ValueError("FrostedFinnedTubeHEX : Nx_frost >= 2 et "
                             "n_substeps_frost >= 1 requis")
        if min(self.m_a, self.m_ref, self.delta_f, self.rho_f) <= 0:
            raise ValueError("FrostedFinnedTubeHEX : m_a, m_ref, delta_f et rho_f "
                             "doivent etre > 0")
        ref = self._proprietes_ref()
        n = int(self.n_substeps_frost)
        dt = self.t / n
        etat = (self.delta_f, self.rho_f, self.Frost)
        try:
            for _ in range(n):
                b = self._resoudre(ref)
                # eq. 2.13 ; dans cet ordre, delta_f rho_f gagne exactement m_f dt / A
                self.delta_f += dt * (b['m_f'] - b['m_rho']) / (b['A'] * self.rho_f)
                self.rho_f += dt * b['m_rho'] / (b['A'] * self.delta_f)
                self.Frost += dt * b['m_f']
                if self.rho_f > 917.0:
                    raise ValueError("FrostedFinnedTubeHEX : givre plus dense que la "
                                     "glace (%.0f kg/m3) ; reduire t" % self.rho_f)
            b = self._resoudre(ref)                 # flux publies : etat de fin de pas
        except Exception:
            self.delta_f, self.rho_f, self.Frost = etat
            raise
        g = self.geom
        self._initialized = True
        self.T_frost = b['T']
        self.V_face, self.V_max, self.Re_d, self.Pr = (
            b['V_face'], b['V_max'], b['Re_d'], b['Pr'])
        self.Nu_air, self.h_a, self.h_m = b['Nu'], b['h_a'], b['h_m']
        self.S_super, self.Le_f = b['S'], b['Le']
        self.h_i, self.Re_ref = b['h_i'], b['Re_ref']
        self.Q_sens, self.m_f, self.Q_total = b['Q_sens'], b['m_f'], b['Q']
        self.Q_lat = self.Lsv * self.m_f
        self.T_s_givre, self.T_p, self.T_i = b['Ts'], b['T_w'], b['T_i']
        self.residual = abs(b['residu'])
        self.T_out_air = self.T_in_air - self.Q_sens / (self.m_a * self.Cp_a)
        self.T_out_ref = self.T_in_ref + self.Q_total / (self.m_ref * b['Cp_ref'])
        w_out = b['w_in'] - self.m_f / self.m_a
        self.HR_out = w_out * self.P_air / (0.62198 + w_out) / Pvsat(self.T_out_air)
        if self.S_super > 3.0:
            warnings.warn(
                "FrostedFinnedTubeHEX : S = %.1f, au-dela de 3, limite de la figure "
                "2.34 ; fonction de Lewis extrapolee vers 0,79" % self.S_super,
                RuntimeWarning, stacklevel=3)
        if self.T_out_air < self.T_s_givre:
            warnings.warn(
                "FrostedFinnedTubeHEX : air de sortie plus froid que la surface ; la "
                "moyenne entree/sortie de la these ne convient pas a un element aussi "
                "grand, le decouper.", RuntimeWarning, stacklevel=3)
        self._signaler_sursaturation()
        # eq. 2.92 : Reynolds sur d_v (p. 115)
        d_v = hydraulic_diameter_Vampola(g.A_tube, g.A_fin, g.d_r, g.N_fin)
        self.dP_air = Vampola_dP_frosted(
            self.Re_d * d_v / g.d_r, g.P_t, g.d_r, g.s, g.Y_eff, d_v, g.H,
            self.rho_a, self.V_max)
        self._publier()

    # ------------------------------------------------------------------
    def calculate(self):
        """Avance d'un pas ``t``."""
        if self.couplage == 'hadid_2012':
            return self._calculate_hadid()
        if self.couplage == 'historique':
            return self._calculate_historique()
        raise ValueError("FrostedFinnedTubeHEX : couplage %r inconnu, attendu : %s"
                         % (self.couplage, ', '.join(COUPLAGES)))

    def _calculate_historique(self):
        """Ancien calcul, garde au bit pres (voir la docstring du module)."""
        if not self._initialized:
            self._init_state()

        # ====== 1. Geometrie courante (avec Y_eff = Y0 + 2*delta_f) ======
        self.geom.delta_f = self.delta_f
        self.geom.calculate()
        g = self.geom

        # ====== 2. Vitesses cote air ======
        # Section frontale par tube : S_face * L_T
        # m_a est le debit total sur toute la maquette (N_T tubes)
        # Pour 1 tube : m_a_tube = m_a / N_T
        S_face_tube = g.S_face * g.L_T          # m2 par tube
        S_min_tube = g.S_min * g.L_T            # m2 par tube
        # Vitesse frontale (sur section S_face)
        # Si on traite l'echangeur entier : S_face_total = S_face * L_T * N_T_par_rangee
        # mais on travaille par tube ici
        m_a_tube = self.m_a / g.N_T
        self.V_face = m_a_tube / (self.rho_a * S_face_tube)
        self.V_max = self.V_face * (g.S_face / g.S_min)

        # ====== 3. Re, Pr cote air ======
        self.Re_d = g.d_r * self.rho_a * self.V_max / self.mu_a
        Cp_air_humid = self.Cp_a   # approximation : Cp humid air ~ Cp dry air
        self.Pr = self.mu_a * Cp_air_humid / self.k_a

        # ====== 4. Coefficient h_a (selon regime) ======
        if self.use_frosted_correlation:
            self.Nu_air = Briggs_Young_frosted(
                self.Re_d, g.H, g.s, g.Y_eff, self.Pr)
        else:
            self.Nu_air = Briggs_Young_dry(
                self.Re_d, g.H, g.s, g.Y_eff, self.Pr)
        self.h_a = self.Nu_air * self.k_a / g.d_r

        # ====== 5. Coefficient h_i refrigerant ======
        # On utilise les proprietes CoolProp si possible
        try:
            rho_ref = ThermoPropsSI('D', 'P', self.P_ref, 'T', self.T_in_ref, self.fluid_ref)
            mu_ref = ThermoPropsSI('V', 'P', self.P_ref, 'T', self.T_in_ref, self.fluid_ref)
            k_ref = ThermoPropsSI('L', 'P', self.P_ref, 'T', self.T_in_ref, self.fluid_ref)
            Cp_ref = ThermoPropsSI('C', 'P', self.P_ref, 'T', self.T_in_ref, self.fluid_ref)
        except Exception:
            # fallback saumure Temper-55 type
            rho_ref, mu_ref, k_ref, Cp_ref = 1100.0, 0.01, 0.4, 3060.0
            warnings.warn(
                "FrostedFinnedTubeHEX (historique) : proprietes de %r introuvables, "
                "remplacees par des constantes sans source" % (self.fluid_ref,),
                RuntimeWarning, stacklevel=3)

        m_ref_tube = self.m_ref / g.N_T
        V_ref = m_ref_tube / (rho_ref * math.pi * g.d_i ** 2 / 4)
        self.Re_ref = rho_ref * V_ref * g.d_i / mu_ref
        Pr_ref = Cp_ref * mu_ref / k_ref

        if self.Re_ref < 2300:
            Nu_ref = Nu_internal_laminar_developing(
                self.Re_ref, Pr_ref, g.d_i, g.L_T)
        else:
            Nu_ref = Nu_internal_DittusBoelter(self.Re_ref, Pr_ref, heating=True)
        self.h_i = Nu_ref * k_ref / g.d_i

        # ====== 6. Pression de vapeur entree air & calcul iteratif Ts =====
        Pv_in = P_de_vap(self.T_in_air, self.HR_in)
        w_in = Humid_absolue(Pv_in, self.HR_in)

        # Iteration sur Ts pour resoudre couplage Q_sens = Q_lat = Q via UA
        # Approche simplifiee : on suppose Ts ≈ T_frost[N-1] (lagged)
        if self.T_frost is None:
            Ts = self.T_in_ref + 5.0
        else:
            Ts = self.T_frost[-1]

        # Fonction de Lewis recalee
        Pvsat_Ts = Pvsat(Ts)
        self.S_super = supersaturation_factor(Pv_in, Pvsat_Ts)
        self.Le_f = Lewis_function_Hadid(self.S_super)
        self.h_m = mass_transfer_coefficient(self.h_a, self.Le_f, Cp_air_humid)

        # ====== 7. Flux Q_sens et Q_lat (sur la maquette entiere) ======
        N_rows = 1   # Single tube model. Pour multi-rangees = N_T (en parallele air)
        A_T_total = g.A_T * g.N_T

        self.Q_sens = self.h_a * A_T_total * (self.T_in_air - Ts)
        w_s = Humid_absolue(Pvsat_Ts, 1.0)
        self.Q_lat = self.h_m * A_T_total * self.Lsv * (w_in - w_s)
        self.m_f = self.Q_lat / self.Lsv

        # ====== 8. Air sortie (refroidissement + deshumidification) =====
        self.Q_total = self.Q_sens + self.Q_lat
        # Corrigé le 28/09/2026 : seule la chaleur SENSIBLE abaisse la
        # température de l'air. La chaleur latente est celle de la vapeur qui
        # se dépose en givre : elle quitte l'air avec l'eau (w_out < w_in) et
        # est cédée à la paroi, donc au frigoporteur (T_out_ref, qui reçoit
        # bien Q_total). L'ancienne formule retranchait Q_total : air à
        # −2,49 °C au lieu de ≈ +1,8 °C et HR_out = 1,89 sur l'exemple du guide.
        self.T_out_air = self.T_in_air - self.Q_sens / (self.m_a * Cp_air_humid)
        # Humidite sortie :  m_f = m_a * (w_in - w_out)
        w_out = w_in - self.m_f / self.m_a
        # Conversion w_out -> HR_out a T_out_air
        Pvsat_out = Pvsat(self.T_out_air)
        if Pvsat_out > 0:
            self.HR_out = (w_out * 101325) / (0.62198 + w_out) / Pvsat_out
        else:
            self.HR_out = 0.0
        # ÉCART CONNU, DIT (28/09/2026) : le modèle est à paramètres localisés
        # (Q_sens sur T_in_air - Ts, sans profil le long de la batterie) ;
        # même avec T_out_air corrigé, l'état de sortie peut être SURSATURÉ
        # (HR_out = 1,35 sur l'exemple du guide). Il n'est pas masqué :
        # drapeau publié et avertissement explicite.
        self._signaler_sursaturation()

        # ====== 9. Couplage paroi : R_air + R_givre + R_paroi + R_ref ======
        # On calcule la temperature paroi Tp via UA equivalent
        # R_air = 1/(h_a*A_T) ; R_givre = delta_f/(K_ff*A_T) ;
        # R_tube = ln(d_r/d_i)/(2pi*k_tube*L_T*N_T)
        # R_ref = 1/(h_i*A_int*N_T)
        R_air = 1.0 / (self.h_a * A_T_total)
        R_givre = (self.delta_f / (Kff(self.rho_f) * A_T_total)
                   if self.delta_f > 1e-9 else 0.0)
        R_tube = (math.log(g.d_r / g.d_i)
                  / (2.0 * math.pi * g.k_tube * g.L_T * g.N_T))
        R_ref = 1.0 / (self.h_i * g.A_int * g.N_T)
        # Bilan : Q_sens = (T_in_air - T_out_ref) / (R_total)
        # On prend Ts = T_in_air - Q_sens*R_air, Tp = Ts - Q_sens*R_givre
        Ts_calc = self.T_in_air - self.Q_sens * R_air
        Tp_calc = Ts_calc - self.Q_sens * R_givre
        T_int_paroi_calc = Tp_calc - self.Q_sens * R_tube
        self.T_p = Tp_calc
        self.T_s_givre = Ts_calc

        # T sortie refrigerant
        self.T_out_ref = self.T_in_ref + self.Q_total / (self.m_ref * Cp_ref)

        # ====== 10. Croissance givre 1D (solveur fsolve) =====
        try:
            T_new, m_f_check, m_rho, m_delta = self._solve_frost_profile(
                self.T_p, A_T_total, self.Q_sens, self.Q_lat)
            self.T_frost = T_new
        except Exception:
            # fallback : pas de mise a jour si solveur echoue
            m_rho, m_delta = self.m_f * 0.5, self.m_f * 0.5

        # Integration Euler explicite des etats dynamiques
        if A_T_total > 0 and self.rho_f > 0:
            self.delta_f += self.t * m_delta / (A_T_total * self.rho_f)
        if A_T_total > 0 and self.delta_f > 0:
            self.rho_f += self.t * m_rho / (A_T_total * self.delta_f)
        self.Frost += self.t * self.m_f

        # Securisation
        self.delta_f = max(self.delta_f, 1e-7)
        self.rho_f = max(10.0, min(self.rho_f, 917.0 * 0.95))

        # ====== 11. Perte de pression (Vampola modifiee Hadid) =====
        d_v = hydraulic_diameter_Vampola(g.A_tube, g.A_fin, g.d_r, g.N_fin)
        try:
            self.dP_air = Vampola_dP_frosted(
                self.Re_d, g.P_t, g.d_r, g.s, g.Y_eff,
                d_v, g.H, self.rho_a, self.V_max)
        except Exception:
            self.dP_air = Robinson_Briggs_dP_dry(
                self.Re_d, g.P_t, g.P_d, g.d_r, self.rho_a, self.V_max)

        self._publier()

    def _signaler_sursaturation(self):
        self.sursature_out = self.HR_out > 1.0
        if self.sursature_out:
            warnings.warn(
                "FrostedFinnedTubeHEX : air de sortie sursaturé (HR_out = %.3f "
                "à %.2f °C) -- limite du modèle à paramètres localisés ; "
                "T_out_air et HR_out ne sont pas à reprendre dans un "
                "dimensionnement." % (self.HR_out, self.T_out_air - 273.15),
                RuntimeWarning, stacklevel=4)

    def _publier(self):
        self.df = pd.DataFrame(
            {'FrostedFinnedTubeHEX': [
                self.Timestamp,
                self.delta_f * 1000, self.rho_f, self.Frost * 1000,
                self.T_in_air - 273.15, self.T_out_air - 273.15,
                self.T_in_ref - 273.15, self.T_out_ref - 273.15,
                self.T_s_givre - 273.15, self.T_p - 273.15,
                self.HR_in, self.HR_out, self.S_super, self.Le_f,
                self.V_face, self.V_max, self.Re_d, self.Re_ref,
                self.h_a, self.h_m, self.h_i,
                self.Q_sens, self.Q_lat, self.Q_total,
                self.dP_air, self.m_f * 1e6,
                self.geom.A_T, self.geom.s * 1000, self.geom.Y_eff * 1000]},
            index=['Timestamp',
                   'delta_f_mm', 'rho_f', 'Frost_g',
                   'Tair_in_degC', 'Tair_out_degC',
                   'Tref_in_degC', 'Tref_out_degC',
                   'Ts_givre_degC', 'Tp_paroi_degC',
                   'HR_in', 'HR_out', 'S_super', 'Le_f',
                   'V_face', 'V_max', 'Re_d_air', 'Re_ref',
                   'h_a_W_m2K', 'h_m_kg_m2s', 'h_i_W_m2K',
                   'Q_sens_W', 'Q_lat_W', 'Q_total_W',
                   'dP_air_Pa', 'm_f_mg_s',
                   'A_T_m2', 's_mm', 'Y_eff_mm'])
