"""
Peng-Robinson EOS - From-scratch implementation with kij.

Uses thermo library only for critical properties (Tc, Pc, omega) and
ideal gas Cp correlations. All EOS calculations (mixing rules, cubic
solver, fugacity coefficients, departure enthalpies) are from scratch
with binary interaction parameters from kij_peng_robinson.

Reference: Chapitre 5 - Equation d'etat de Peng-Robinson
"""

import os
import sys
import numpy as np

_src_dir = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
if _src_dir not in sys.path:
    sys.path.insert(0, _src_dir)

from thermo import ChemicalConstantsPackage
from kij_peng_robinson import build_kij_matrix, COMP_INDEX
from ThermodynamicCycles.FluidPort.peng_robinson import R as R_SI
from ThermodynamicCycles.FluidPort.peng_robinson import _solve_cubic_Z

#: Constante des gaz parfaits. Le module portait 8.314, une TRONCATURE : depuis
#: la redefinition du SI de 2019, R vaut EXACTEMENT 8.314 462 618 153 24
#: J/mol/K (produit de N_A et k_B, tous deux fixes par definition). La valeur
#: exacte est desormais partagee avec le backend Peng-Robinson.
#: Effet mesure sur la colonne Deethanizer (cas 1) : QC 9.0e-6, QR 2.7e-6,
#: T_tete 1.7e-7 en relatif -- negligeable, mais ce n'etait pas une raison de
#: garder deux constantes differentes dans le meme depot.
R = R_SI
SQRT2 = np.sqrt(2.0)

_NAME_MAP = {
    "C1": "methane", "C2": "ethane", "C3": "propane",
    "iC4": "isobutane", "nC4": "butane",
    "iC5": "isopentane", "nC5": "pentane",
    "C6": "hexane", "C7": "heptane", "C8": "octane",
    "C9": "nonane", "C10": "decane", "C11": "undecane", "C12": "dodecane",
    "CO2": "carbon dioxide", "N2": "nitrogen",
}

COMPONENT_DB = {
    "C1": {"Mw": 16.04}, "C2": {"Mw": 30.07}, "C3": {"Mw": 44.10},
    "iC4": {"Mw": 58.12}, "nC4": {"Mw": 58.12},
    "iC5": {"Mw": 72.15}, "nC5": {"Mw": 72.15},
    "C6": {"Mw": 86.18}, "C7": {"Mw": 100.21}, "C8": {"Mw": 114.23},
    "C9": {"Mw": 128.25}, "C10": {"Mw": 142.28}, "C11": {"Mw": 156.31},
    "C12": {"Mw": 170.34}, "CO2": {"Mw": 44.01}, "N2": {"Mw": 28.01},
}


class PengRobinsonEOS:
    """From-scratch PR EOS with binary interaction parameters (kij)."""

    def __init__(self, component_names):
        #: Instrumentation de la racine liquide fabriquee (voir _solve_cubic).
        self.cubic_calls = 0
        self.virtual_root_calls = 0
        #: True -> lever plutot que fabriquer une racine liquide inexistante.
        self.strict_roots = False
        #: Traitement du cas a UNE SEULE racine reelle. Voir `_solve_cubic`.
        #: 'poling'  : la racine unique sert aux deux phases (defaut) ;
        #: 'legacy'  : partie reelle de la paire complexe, ou Z * 0.15.
        self.root_policy = 'poling'
        self.names = list(component_names)
        self.nc = len(self.names)

        # Critical properties, Cp_ig, and Hvap from thermo database
        thermo_names = [_NAME_MAP[n] for n in self.names]
        constants, props = ChemicalConstantsPackage.from_IDs(thermo_names)
        self.Tc = np.array(constants.Tcs)
        self.Pc = np.array(constants.Pcs)
        self.omega = np.array(constants.omegas)
        self.Mw = np.array([COMPONENT_DB[n]["Mw"] for n in self.names])
        self._Cp_ig = props.HeatCapacityGases
        self._Hvap = props.EnthalpyVaporizations

        # kij submatrix for our components
        full_kij = build_kij_matrix()
        self.kij = np.zeros((self.nc, self.nc))
        for i, ni in enumerate(self.names):
            for j, nj in enumerate(self.names):
                self.kij[i, j] = full_kij[COMP_INDEX[ni], COMP_INDEX[nj]]

        # PR pure-component constants
        self._recompute_pure_constants()

    def _recompute_pure_constants(self):
        """a_i(Tc), b_i et kappa(omega) -- a rappeler apres tout changement de
        Tc, Pc ou omega, faute de quoi le changement reste sans effet."""
        self.ai0 = 0.45724 * R**2 * self.Tc**2 / self.Pc
        self.bi = 0.07780 * R * self.Tc / self.Pc
        self.kappa = 0.37464 + 1.54226 * self.omega - 0.26992 * self.omega**2

    #: Pont de nomenclature vers la table du backend (cf. it. 40).
    PONT_BACKEND = {'C1': 'CH4', 'C2': 'C2H6', 'C3': 'C3H8',
                    'nC4': 'n-Butane', 'CO2': 'CO2', 'N2': 'N2'}

    def use_poling_constants(self):
        """Remplace Tc, Pc et omega par ceux de Poling, quand ils existent.

        POURQUOI CE N'EST PAS LE DEFAUT
        -------------------------------
        Les deux jeux sont TRACES, et c'est ce que l'it. 47 a etabli :

        * ce module lit `chemicals`, dont la methode par defaut est **HEOS**
          (valeurs de reference issues des equations d'etat de Helmholtz,
          identiques a IUPAC pour le methane) -- `chemicals.critical.Tc_methods`
          les nomme et en offre neuf ;
        * le backend lit **Poling, Prausnitz & O'Connell, 5e ed., Annexe A**,
          verifiee corps par corps en it. 30.

        Deux references publiees qui different dans les derniers chiffres : le
        plus gros ecart est le propane, +0,060 K sur Tc. Aucune n'est << la
        bonne >>.

        ET L'OBSTACLE A L'UNIFICATION, QUI EST AILLEURS
        ----------------------------------------------
        La table du backend ne porte que **6 des 16 corps** de la colonne. Les
        dix autres -- iC4, iC5, nC5, C6 a C12 -- n'y sont pas. Unifier de force
        laisserait dix corps sans constante tracee : ce serait un recul.

        Cette methode fait donc le remplacement PARTIEL, explicitement, et rend
        la liste des corps touches et celle des corps laisses. L'appelant voit
        ce qu'il obtient.
        """
        from ThermodynamicCycles.FluidPort import peng_robinson as backend

        remplaces, laisses = [], []
        for i, nom in enumerate(self.names):
            cible = self.PONT_BACKEND.get(nom)
            if cible is None or cible not in backend.COMPONENTS:
                laisses.append(nom)
                continue
            constantes = backend.COMPONENTS[cible]
            self.Tc[i] = constantes['Tc']
            self.Pc[i] = constantes['Pc']
            self.omega[i] = constantes['w']
            remplaces.append(nom)
        self._recompute_pure_constants()
        return {'remplaces': remplaces, 'laisses': laisses}

    # ================================================================
    # Alpha function and derivative
    # ================================================================
    def _alpha(self, T):
        """alpha_i(T) = [1 + kappa*(1 - sqrt(T/Tc))]^2"""
        f = 1.0 + self.kappa * (1.0 - np.sqrt(max(T, 1.0) / self.Tc))
        return f * f

    def _dalpha_dT(self, T):
        """d(alpha_i)/dT"""
        T = max(T, 1.0)
        sqrt_Tr = np.sqrt(T / self.Tc)
        f = 1.0 + self.kappa * (1.0 - sqrt_Tr)
        return -self.kappa * f / np.sqrt(T * self.Tc)

    # ================================================================
    # Mixing rules with kij
    # ================================================================
    def _mix_params(self, z, T):
        """
        Compute a_m, b_m, da_m/dT with van der Waals one-fluid mixing rules.
        Returns (am, bm, dam_dT, ai_T, aij).
        """
        z = np.asarray(z, dtype=float)
        z = np.maximum(z, 1e-30)
        z = z / np.sum(z)

        alpha = self._alpha(T)
        ai_T = self.ai0 * alpha
        sqrt_ai = np.sqrt(np.maximum(ai_T, 0.0))

        # a_ij = sqrt(ai*aj) * (1-kij)
        aij = np.outer(sqrt_ai, sqrt_ai) * (1.0 - self.kij)

        am = z @ aij @ z
        bm = z @ self.bi

        # da_m/dT for enthalpy departure
        dalpha = self._dalpha_dT(T)
        dai_T = self.ai0 * dalpha

        nc = self.nc
        daij = np.zeros((nc, nc))
        for i in range(nc):
            for j in range(nc):
                sij = sqrt_ai[i] * sqrt_ai[j]
                if sij > 1e-30:
                    daij[i, j] = (1.0 - self.kij[i, j]) * \
                        (dai_T[i] * ai_T[j] + ai_T[i] * dai_T[j]) / (2.0 * sij)
        dam_dT = z @ daij @ z

        return am, bm, dam_dT, ai_T, aij

    # ================================================================
    # Cubic solver
    # ================================================================
    def _solve_cubic(self, A, B):
        """Racines de la cubique de Peng-Robinson. Rend ``(Z_V, Z_L)``.

        LE CALCUL DES RACINES EST DELEGUE au backend
        (`ThermodynamicCycles.FluidPort.peng_robinson._solve_cubic_Z`, forme de
        Cardan) : c'est la meme cubique, et les deux ecritures ont ete
        confrontees sur 4 000 couples (A, B) tires au hasard -- **accord a
        1,3e-15**, soit la precision machine. Ce qui reste ici, et qui est
        propre a la colonne, c'est la POLITIQUE DE SELECTION des racines.

        UNE SEULE RACINE REELLE : CE QUE LA SOURCE DIT
        ----------------------------------------------
        B.E. Poling, J.M. Prausnitz, J.P. O'Connell, *The Properties of Gases
        and Liquids*, 5e ed., McGraw-Hill, 2001, **§8.12, p.8.127** (exemplaire
        detenu), a propos de la Figure 8-21 :

            << Since this is a cubic EoS, there are always three volume roots,
            but there are regions where two are complex conjugates and
            therefore **not real**. [...] Outside of this region there is only
            one real root. >>

        Et sur ce qui arrive alors -- le *trivial-root problem* :

            << [...] the volume of the phase with the current vapor composition
            is actually that of a liquid of the same composition or vice versa.
            [...] The result is **incorrect fugacities for the desired phase**
            [...]. This phase misidentification can best be avoided by using
            **accurate initial guesses** for the iterative solution. >>

        La source est donc explicite sur deux points : hors de la region a
        trois racines il n'y en a **qu'une**, la paire complexe n'etant PAS
        reelle ; et le remede au probleme de phase est un meilleur point de
        depart, pas une seconde racine fabriquee.

        `root_policy = 'poling'` (DEFAUT) applique cela : la racine unique --
        seul volume qui satisfait l'equation d'etat -- sert aux deux phases.

        ⚠️ `root_policy = 'legacy'` : LE COMPORTEMENT HISTORIQUE, CONSERVE
        ------------------------------------------------------------------
        Il fabriquait une racine liquide a partir de la partie reelle de la
        paire complexe, ou a defaut ``Z_reel * 0.15``. Aucune source ne
        justifie ces deux regles, et la premiere est **contredite** par la
        phrase ci-dessus : ces racines ne sont pas reelles.

        **MESURE DECISIVE** : la branche est prise dans **36 %, 43 % et 48 %**
        des appels des cas 1, 2 et 3 de la colonne -- et pourtant les deux
        politiques donnent le **meme resultat a 3e-15 pres** sur les trois. La
        racine fabriquee etait donc calculee et **jamais consommee** : le
        solveur ne demandait jamais la phase dont la racine etait inventee.
        Changer de defaut est donc gratuit sur les cas publies, et retire une
        invention du chemin de calcul.

        Comptage conserve : `self.cubic_calls`, `self.virtual_root_calls`.
        `self.strict_roots = True` leve au lieu de choisir.
        """
        self.cubic_calls += 1
        reelles = _solve_cubic_Z(A, B)

        c2 = -(1.0 - B)
        c1 = A - 3.0 * B * B - 2.0 * B
        c0 = -(A * B - B * B - B * B * B)

        real_roots = list(reelles)
        complex_real_part = None
        if len(real_roots) < 2:
            roots = np.roots([1.0, c2, c1, c0])
            real_roots = []
            for r in roots:
                if abs(r.imag) < 1e-8 and r.real > 0:
                    real_roots.append(r.real)
                elif complex_real_part is None and r.real > 0:
                    complex_real_part = r.real

        if len(real_roots) < 2:
            self.virtual_root_calls += 1
            if self.strict_roots:
                raise ValueError(
                    "Peng-Robinson : la cubique n'a qu'une racine reelle a "
                    "A = %.6g, B = %.6g -- il n'existe pas de phase liquide. "
                    "Le mode strict refuse de choisir a la place de "
                    "l'utilisateur." % (A, B))
            if self.root_policy == 'poling':
                # Poling p.8.127 : hors de la region a trois racines, la seule
                # racine reelle est le seul volume qui satisfait l'equation.
                # Elle sert donc aux deux phases -- et le << trivial root >>
                # qui en decoule se corrige par un meilleur point de depart,
                # pas par une racine fabriquee.
                Z = real_roots[0] if real_roots else max(B + 0.01, 0.3)
                return Z, Z

        if len(real_roots) >= 2:
            real_roots.sort()
            Z_V = real_roots[-1]
            Z_L = max(real_roots[0], B + 1e-6)
            return Z_V, Z_L

        if len(real_roots) == 1:
            Z_real = real_roots[0]
            if complex_real_part is not None and complex_real_part > B:
                Z_virtual = max(complex_real_part, B + 1e-6)
                if Z_real > Z_virtual:
                    return Z_real, Z_virtual
                else:
                    return Z_virtual, Z_real
            return Z_real, max(B + 1e-6, Z_real * 0.15)

        Z = max(B + 0.01, 0.3)
        return Z, Z

    # ================================================================
    # Fugacity coefficients
    # ================================================================
    def ln_fugacity_coefficients(self, T, P, z, phase='vapor'):
        """
        Compute ln(phi_i) for each component.

        ATTENTION AU NOM. Cette methode s'appelait `fugacity_coefficients` et
        rendait des ln(phi) -- des valeurs NEGATIVES -- tandis que
        `ThermodynamicCycles/FluidPort/peng_robinson.fugacity_coefficients`
        rend des phi. Le meme nom pour deux grandeurs distantes d'une
        exponentielle, dans le meme depot : deplacer un appel de l'un a l'autre
        introduisait une erreur silencieuse d'un facteur e^x (phi = 0,79 contre
        ln phi = -0,23 sur l'ethane d'un gaz naturel a 250 K et 20 bar).
        `fugacity_coefficients` existe toujours et rend desormais bien des phi.

        ln(phi_i) = (bi/bm)(Z-1) - ln(Z-B)
                   - A/(2*sqrt(2)*B) * [2*sum_j(zj*aij)/am - bi/bm]
                     * ln[(Z+(1+sqrt2)*B)/(Z+(1-sqrt2)*B)]
        """
        am, bm, _, ai_T, aij = self._mix_params(z, T)

        A = am * P / (R * T) ** 2
        B = bm * P / (R * T)

        Z_V, Z_L = self._solve_cubic(A, B)
        Z = Z_V if phase == 'vapor' else Z_L

        z = np.maximum(np.asarray(z, dtype=float), 1e-30)
        z = z / np.sum(z)

        sum_za = aij @ z  # sum_j z_j*a_ij for each i

        zmB = max(Z - B, 1e-30)
        arg = max(Z + (1.0 + SQRT2) * B, 1e-30) / max(Z + (1.0 - SQRT2) * B, 1e-30)
        ln_ratio = np.log(max(arg, 1e-30))

        fac = A / (2.0 * SQRT2 * max(B, 1e-30))
        am_safe = max(am, 1e-30)
        bm_safe = max(bm, 1e-30)

        ln_phi = np.zeros(self.nc)
        for i in range(self.nc):
            bi_bm = self.bi[i] / bm_safe
            ln_phi[i] = (bi_bm * (Z - 1.0)
                         - np.log(zmB)
                         - fac * (2.0 * sum_za[i] / am_safe - bi_bm) * ln_ratio)

        return ln_phi

    def fugacity_coefficients(self, T, P, z, phase='vapor'):
        """Coefficients de fugacite phi_i (adimensionnels, > 0).

        Meme grandeur, meme nom et meme convention de signe que
        `FluidPort/peng_robinson.fugacity_coefficients`.
        """
        return np.exp(np.clip(
            self.ln_fugacity_coefficients(T, P, z, phase), -50, 50))

    def K_values(self, T, P, x, y):
        """K_i = phi_L_i / phi_V_i (Seader, *Separation Process Principles*,
        3e ed., Wiley 2011, eq. 2-26, p.46)."""
        ln_phi_L = self.ln_fugacity_coefficients(T, P, x, 'liquid')
        ln_phi_V = self.ln_fugacity_coefficients(T, P, y, 'vapor')
        return np.exp(np.clip(ln_phi_L - ln_phi_V, -50, 50))

    def K_values_wilson(self, T, P):
        """Wilson correlation for initial K estimates."""
        return (self.Pc / P) * np.exp(5.373 * (1.0 + self.omega) * (1.0 - self.Tc / T))

    # ================================================================
    # Enthalpy
    # ================================================================
    def enthalpy_departure(self, T, P, z, phase='vapor'):
        """
        PR departure enthalpy (J/mol).

        H_dep = RT(Z-1) + (T*da/dT - a)/(2*sqrt(2)*b)
                * ln[(Z+(1+sqrt2)*B)/(Z+(1-sqrt2)*B)]
        """
        am, bm, dam_dT, _, _ = self._mix_params(z, T)

        A = am * P / (R * T) ** 2
        B = bm * P / (R * T)

        Z_V, Z_L = self._solve_cubic(A, B)
        Z = Z_V if phase == 'vapor' else Z_L

        arg = max(Z + (1.0 + SQRT2) * B, 1e-30) / max(Z + (1.0 - SQRT2) * B, 1e-30)
        ln_ratio = np.log(max(arg, 1e-30))

        H_dep = R * T * (Z - 1.0)
        if bm > 1e-30:
            H_dep += (T * dam_dT - am) / (2.0 * SQRT2 * bm) * ln_ratio

        return H_dep

    def ideal_gas_enthalpy(self, T, z):
        """Ideal gas enthalpy (J/mol) from Cp_ig integration, T_ref=298.15 K."""
        z = np.maximum(np.asarray(z, dtype=float), 1e-30)
        z = z / np.sum(z)
        T_ref = 298.15
        H_ig = 0.0
        for i in range(self.nc):
            if z[i] > 1e-20:
                try:
                    H_ig += z[i] * self._Cp_ig[i].T_dependent_property_integral(T_ref, T)
                except Exception:
                    H_ig += z[i] * 35.0 * (T - T_ref)  # rough fallback
        return H_ig

    def mixture_enthalpy(self, T, P, z, phase='vapor'):
        """Total mixture enthalpy (J/mol) = H_ig + H_dep (PR EOS)."""
        return self.ideal_gas_enthalpy(T, z) + self.enthalpy_departure(T, P, z, phase)

    def pure_component_enthalpy(self, T, P, z, phase='vapor'):
        """
        Mixture enthalpy from pure component enthalpies (ideal mixing).

        This is the approach used by ProSim, Mixprops, and similar tools:
        - Vapor: H = sum_i z_i * H_ig_i(T)
        - Liquid: h = sum_i z_i * [H_ig_i(T) - dHvap_i(T)]

        For supercritical components (T >= Tc_i), dHvap = 0 so h_i = H_ig_i.
        Cp_ig and dHvap correlations from DIPPR (via thermo library).
        """
        z = np.maximum(np.asarray(z, dtype=float), 1e-30)
        z = z / np.sum(z)
        T_ref = 298.15

        H = 0.0
        for i in range(self.nc):
            if z[i] < 1e-20:
                continue

            # Ideal gas enthalpy: integral(Cp_ig, T_ref, T)
            try:
                H_ig_i = self._Cp_ig[i].T_dependent_property_integral(T_ref, T)
            except Exception:
                H_ig_i = 35.0 * (T - T_ref)

            if phase == 'liquid' and T < self.Tc[i]:
                # Subcritical: subtract latent heat of vaporization
                try:
                    dHvap = self._Hvap[i].T_dependent_property(T)
                    if dHvap is not None and dHvap > 0:
                        H += z[i] * (H_ig_i - dHvap)
                    else:
                        H += z[i] * H_ig_i
                except Exception:
                    H += z[i] * H_ig_i
            else:
                # Vapor, or supercritical liquid component
                H += z[i] * H_ig_i

        return H

    # ================================================================
    # Flash TP (Rachford-Rice + successive substitution)
    # ================================================================
    def flash_TP(self, T, P, z):
        """TP flash. Returns (VF, x, y, K)."""
        z = np.maximum(np.asarray(z, dtype=float), 1e-30)
        z = z / np.sum(z)

        K = self.K_values_wilson(T, P)

        for outer in range(30):
            if np.sum(z * K) <= 1.0:
                return 0.0, z.copy(), z.copy(), K
            if np.sum(z / K) <= 1.0:
                return 1.0, z.copy(), z.copy(), K

            VF = 0.5
            for _ in range(100):
                Km1 = K - 1.0
                d = 1.0 + VF * Km1
                f = np.sum(z * Km1 / d)
                df = -np.sum(z * Km1 ** 2 / d ** 2)
                if abs(df) < 1e-30:
                    break
                dV = -f / df
                VF = np.clip(VF + dV, 1e-10, 1.0 - 1e-10)
                if abs(dV) < 1e-12:
                    break

            d = 1.0 + VF * (K - 1.0)
            x = z / d
            x /= np.sum(x)
            y = K * x
            y /= np.sum(y)

            K_new = self.K_values(T, P, x, y)
            if np.max(np.abs(np.log(np.maximum(K_new, 1e-30) / np.maximum(K, 1e-30)))) < 1e-6:
                K = K_new
                break
            K = 0.5 * K + 0.5 * K_new

        d = 1.0 + VF * (K - 1.0)
        x = z / d
        x /= np.sum(x)
        y = K * x
        y /= np.sum(y)
        return VF, x, y, K

    # ================================================================
    # Bubble point temperature
    # ================================================================
    def bubble_T(self, P, x, T_guess=None):
        """Bubble point T by Newton-Raphson with PR K-values."""
        x = np.maximum(np.asarray(x, dtype=float), 1e-30)
        x = x / np.sum(x)

        T = float(T_guess) if T_guess else np.dot(x, self.Tc) * 0.7
        y = x.copy()

        for _ in range(60):
            K = self.K_values(T, P, x, y)
            y = K * x
            ys = np.sum(y)
            y = y / max(ys, 1e-30)
            f = ys - 1.0

            dT = max(0.1, abs(T) * 1e-4)
            K_p = self.K_values(T + dT, P, x, y)
            f_p = np.sum(K_p * x) - 1.0
            df = (f_p - f) / dT
            if abs(df) < 1e-30:
                break
            delta = np.clip(-f / df, -30, 30)
            T = np.clip(T + delta, 100, 700)
            if abs(delta) < 0.01:
                break

        K = self.K_values(T, P, x, y)
        y = K * x
        y /= max(np.sum(y), 1e-30)
        return T, K, y
