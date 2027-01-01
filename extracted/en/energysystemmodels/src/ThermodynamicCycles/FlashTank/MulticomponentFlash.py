# -*- coding: utf-8 -*-
"""Ballon de flash MULTI-CONSTITUANTS (equilibre liquide-vapeur a T et P).

`FlashTank` partage un CORPS PUR entre vapeur et liquide satures. Ce modele-ci
partage un MELANGE de C constituants : c'est le premier appareil qui exploite la
composition transportee par les ports (boucle 2026-09-14, it. 20) et les
coefficients de fugacite dont la coherence a ete etablie en it. 21.

    Inlet  --->  |FLASH|  ---> Outlet_vapor   (V, y_i)
                    |
                    v
                Outlet_liquid                 (L, x_i)

Equations : Rachford-Rice (voir `rachford_rice.py` et Seader, Henley & Roper,
*Separation Process Principles*, 3e ed., Wiley 2011, Table 4.4) :

    V = Psi . F ,  L = (1 - Psi) . F          eq. (4) et (7)
    x_i = z_i / (1 + Psi (K_i - 1))           eq. (5)
    y_i = K_i x_i                             eq. (6)

LE MODELE TRAVAILLE EN MOLES, ET LE DIT
---------------------------------------
Rachford-Rice est un bilan MOLAIRE : Psi est un taux de vaporisation molaire et
les K_i sont des rapports de fractions molaires. Le modele exige donc une
composition d'entree en base 'mole' et publie des debits MOLAIRES. Les ports du
depot portent, eux, un debit MASSIQUE : passer de l'un a l'autre demande les
masses molaires de chaque espece. Elles se fournissent par `molar_masses`
(kg/mol) ; sans elles, les debits massiques des sorties restent a None plutot
que d'etre remplis avec des moles deguisees en kilogrammes.

D'ou viennent les K
-------------------
* `K_values` impose : rapports d'equilibre connus (abaque, correlation, mesure).
  C'est le mode de l'exemple 4.1 de Seader, ou les K sont lus sur la Figure 2.4.
* sinon, ils sont demandes a une equation d'etat (`eos`) exposant
  `K_values(T, P, x, y)` -- `Distillation.PengRobinson.PengRobinsonEOS` en est
  une. Les K dependant alors de x et y, la resolution alterne flash et mise a
  jour des K jusqu'a point fixe.

Convergence (corrigee le 23/12/2026, VB63)
------------------------------------------
La substitution successive est lente pres du point critique (153 tours pour
CH4/C3H8 75/25 a 270 K et 95 bar, 1437 a 99 bar). La boucle s'arretait a 50 tours
sans le dire (98 bar : 0,5426 pour 0,5320). ``calculate`` va desormais jusqu'a
2000 tours (la limite du test de stabilite), publie ``converged`` et ``residual``
(egalite des fugacites, max |ln(K_i(x, y) / K_i)|) et leve
``FlashNotConvergedError`` si la variation de Psi n'est pas passee sous ``tol``.
Ancien calcul : ``calculate(max_iter=50, accept_unconverged=True)``, qui rend la
derniere iteree avec ``converged = False``.

VALIDATION (test/Reference/test_vb63_vb67_corrections.py) : Gmehling 2019,
Example 5.11 p. 238-242 (N2-CH4, 144,26 K, SRK, k12 = 0,0267, x1 = 0,2152) :
P = 20,599 bar (publie 20,733), y1 = 0,5889 (publie 0,5893).

LIMITE : sans ``stability_check``, une substitution qui glisse vers la solution
triviale (K -> 1) leve ``SinglePhaseError`` avec un nom de phase sans valeur (signe
d'un ecart de 1e-9). Pour nommer la phase, utiliser ``stability_check``.
"""

from __future__ import annotations

import math

import pandas as pd

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort
from ThermodynamicCycles.results_frame import build_df, finalize_df
from ThermodynamicCycles.FlashTank import rachford_rice


class FlashNotConvergedError(ValueError):
    """La substitution successive n'a pas atteint de point fixe."""


class Object:
    INTERFACE = {
        'titre': 'Flash multiconstituant (Rachford-Rice)',
        'entrees': ['Inlet'], 'sorties': ['Outlet_liquid', 'Outlet_vapor'],
        'parametres': [
            {'k': 'F_mol', 'l': "Débit molaire d'alimentation", 'u': 'mol/s', 'defaut': None},
            {'k': 'molar_masses', 'l': 'Masses molaires par espèce', 'u': 'kg/mol', 'defaut': None},
            {'k': 'K_values', 'l': 'Coefficients de partage imposés', 'u': '-', 'defaut': None},
            {'k': 'T', 'l': 'Température', 'u': 'K', 'defaut': None},
            {'k': 'P', 'l': 'Pression', 'u': 'Pa', 'defaut': None},
            {'k': 'stability_check', 'l': 'Test de stabilité de Michelsen', 'u': '-', 'defaut': False},
            {'k': 'vapor_fraction', 'l': 'Taux de vaporisation molaire imposé', 'u': '-', 'defaut': None},
        ],
        'choix': [],
        'resultats': [
            {'k': 'psi', 'l': 'Taux de vaporisation molaire V/F', 'u': '-'},
            {'k': 'V_mol', 'l': 'Débit molaire vapeur', 'u': 'mol/s'},
            {'k': 'L_mol', 'l': 'Débit molaire liquide', 'u': 'mol/s'},
            {'k': 'x', 'l': 'Fractions molaires du liquide', 'u': '-'},
            {'k': 'y', 'l': 'Fractions molaires de la vapeur', 'u': '-'},
            {'k': 'K_effectifs', 'l': 'Coefficients de partage effectifs', 'u': '-'},
            {'k': 'converged', 'l': 'Convergence mesurée', 'u': '-'},
            {'k': 'residual', 'l': "Résidu d'équilibre", 'u': '-'},
        ],
    }

    def __init__(self):
        self.Timestamp = None
        self.Inlet = FluidPort()
        self.Outlet_vapor = FluidPort()
        self.Outlet_liquid = FluidPort()

        #: Debit molaire d'alimentation (mol/s). A defaut, il est deduit du
        #: debit massique du port et des masses molaires.
        self.F_mol = None
        #: Masses molaires (kg/mol) par espece -- necessaires pour relier les
        #: moles aux kilogrammes des ports.
        self.molar_masses = None
        #: Coefficients de partage imposes {espece: K}. Prioritaires sur `eos`.
        self.K_values = None
        #: Equation d'etat exposant K_values(T, P, x, y) (optionnelle).
        self.eos = None
        self.T = None          # K, pour l'EoS
        self.P = None          # Pa, pour l'EoS
        #: Test de stabilite de Michelsen avant le flash (si l'``eos`` expose
        #: ``stability``, p. ex. ``FlashTank.coolprop_eos.CoolPropEOS``).
        #: Une alimentation STABLE leve ``SinglePhaseError`` au lieu de laisser
        #: la substitution glisser vers la solution triviale. Defaut : False.
        self.stability_check = False
        self.stability_result = None
        #: Specification (P, V/F) : taux de vaporisation MOLAIRE impose ; T
        #: devient l'inconnue, cherchee par Brent entre ``T_bracket`` (K).
        #: Exige une ``eos`` ; None (defaut) = flash (T, P) historique.
        self.vapor_fraction = None
        self.T_bracket = (150.0, 700.0)
        self.T_residual = None     # |psi(T) - V/F impose| mesure a la solution

        # Resultats
        # psi : taux de vaporisation MOLAIRE V/F ; x, y : fractions molaires
        # du liquide et de la vapeur
        self._vider_resultats()

    def _vider_resultats(self):
        self.psi = self.V_mol = self.L_mol = self.x = self.y = None
        self.K_effectifs = None
        self.iterations = 0
        self.converged = None      # mesure : |variation de Psi| < tol
        self.residual = None       # max |ln(K(x, y) / K)| ; K imposes : |f(Psi)|
        self.df = None

    # ------------------------------------------------------------------
    def _composition_entree(self):
        composition = getattr(self.Inlet, "composition", None)
        if not composition:
            raise ValueError(
                "Flash multi-constituants : le port d'entree ne porte aucune "
                "composition. Un flash de corps pur se fait avec `FlashTank`.")
        base = getattr(self.Inlet, "composition_basis", None)
        if base != "mole":
            raise ValueError(
                "Flash multi-constituants : composition en base %r. "
                "Rachford-Rice est un bilan MOLAIRE (Seader 2011, Table 4.4) : "
                "convertir la composition en fractions molaires en amont, avec "
                "les masses molaires, plutot que de melanger les bases ici."
                % base)
        return dict(composition)

    def _debit_molaire(self, z):
        if self.F_mol is not None:
            return float(self.F_mol)
        F_masse = getattr(self.Inlet, "F", None)
        if F_masse is None:
            raise ValueError("Flash multi-constituants : aucun debit d'entree")
        if not self.molar_masses:
            raise ValueError(
                "Flash multi-constituants : le port porte un debit MASSIQUE "
                "(%.6g kg/s) et la resolution est molaire. Fournir `F_mol` ou "
                "`molar_masses` (kg/mol) -- les deduire serait les inventer."
                % F_masse)
        M_melange = math.fsum(z[e] * float(self.molar_masses[e]) for e in z)
        if M_melange <= 0:
            raise ValueError("masse molaire de melange nulle")
        return float(F_masse) / M_melange

    def _K(self, z, x, y):
        if self.K_values:
            manquants = [e for e in z if e not in self.K_values]
            if manquants:
                raise ValueError(
                    "Flash multi-constituants : K manquant pour %s"
                    % ", ".join(manquants))
            return {e: float(self.K_values[e]) for e in z}
        if self.eos is None:
            raise ValueError(
                "Flash multi-constituants : ni `K_values` impose ni `eos` "
                "fournie. Un flash sans modele d'equilibre n'a pas de sens.")
        if self.T is None or self.P is None:
            raise ValueError(
                "Flash multi-constituants : T et P sont requises pour demander "
                "les K a l'equation d'etat")
        especes = list(z)
        K = self.eos.K_values(self.T, self.P,
                              [x[e] for e in especes], [y[e] for e in especes])
        return dict(zip(especes, (float(v) for v in K)))

    # ------------------------------------------------------------------
    def calculate(self, tol=1e-10, max_iter=2000, accept_unconverged=False):
        """Resout le flash. ``accept_unconverged=True`` rend la derniere iteree
        (``converged = False``) au lieu de lever ``FlashNotConvergedError``."""
        self._vider_resultats()
        self.T_residual = None
        for port in (self.Outlet_vapor, self.Outlet_liquid):
            port.composition, port._F = None, None
        if self.vapor_fraction is not None:
            self._chercher_T(tol, max_iter, accept_unconverged)
        z = self._composition_entree()
        F_mol = self._debit_molaire(z)

        # Amorce : composition d'alimentation des deux cotes.
        x, y = dict(z), dict(z)
        self.stability_result = None
        if self.eos is not None and not self.K_values:
            x, y = self._amorce_eos(z, x, y)
        psi, converge = None, False
        for iteration in range(1, max_iter + 1):
            K = self._K(z, x, y)
            psi_precedent = psi
            psi, x, y = rachford_rice.solve(z, K)
            self.iterations = iteration
            if self.K_values:
                break
            if psi_precedent is not None and abs(psi - psi_precedent) < tol:
                converge = True
                break
        if self.K_values:
            residu = abs(rachford_rice.rachford_rice(
                psi, [z[e] for e in z], [K[e] for e in z]))
            converge = residu < 1e-8
        else:
            K_final = self._K(z, x, y)
            residu = max(abs(math.log(K_final[e] / K[e])) for e in z)
            if not converge and not accept_unconverged:
                raise FlashNotConvergedError(
                    "Flash multi-constituants : pas de point fixe apres %d iterations "
                    "(T = %.3f K, P = %.6g Pa, Psi = %.6g, residu %.3g ; region "
                    "critique ?). Augmenter max_iter." % (
                        self.iterations, self.T, self.P, psi, residu))
        self.converged, self.residual = converge, residu
        self.K_effectifs = K
        self.psi, self.x, self.y = psi, x, y
        self.V_mol = psi * F_mol
        self.L_mol = (1.0 - psi) * F_mol

        self._publier_port(self.Outlet_vapor, y, self.V_mol)
        self._publier_port(self.Outlet_liquid, x, self.L_mol)

        self.df = build_df(self, {
            "F_mol_in": F_mol,
            "psi_V_sur_F": psi,
            "V_mol": self.V_mol,
            "L_mol": self.L_mol,
            "iterations": self.iterations,
            **{"y_%s" % e: y[e] for e in y},
            **{"x_%s" % e: x[e] for e in x},
        })
        finalize_df(self)
        return self

    def _psi_a(self, T, tol, max_iter, accept_unconverged=False):
        """Taux de vaporisation du flash (T, P) ; hors du domaine diphasique,
        0 (liquide) ou 1 (vapeur) -- valeurs internes a la recherche de T,
        jamais publiees."""
        essai = Object()
        essai.Inlet.set_composition(self._composition_entree(), basis="mole")
        essai.F_mol, essai.eos, essai.T, essai.P = 1.0, self.eos, T, self.P
        try:
            return essai.calculate(tol=tol, max_iter=max_iter,
                                   accept_unconverged=accept_unconverged).psi
        except rachford_rice.SinglePhaseError as e:
            return 1.0 if e.phase == 'vapor' else 0.0

    def _chercher_T(self, tol, max_iter, accept_unconverged=False):
        """Flash (P, V/F) : T telle que psi(T) = V/F (Seader 2011, sect. 4.4 :
        la meme equation de Rachford-Rice, T inconnue)."""
        from scipy.optimize import brentq
        cible = float(self.vapor_fraction)
        if not 0.0 < cible < 1.0:
            raise ValueError("Flash (P, V/F) : V/F = %r hors de ]0, 1[ (0 et 1 sont "
                             "les points de bulle et de rosee, non traites ici)." % cible)
        if self.eos is None or self.K_values:
            raise ValueError("Flash (P, V/F) : une equation d'etat est requise "
                             "(des K imposes ne dependent pas de T).")
        if self.P is None:
            raise ValueError("Flash (P, V/F) : P est requise.")
        Tb, Th = self.T_bracket
        f = lambda T: self._psi_a(T, tol, max_iter, accept_unconverged) - cible
        # balayage par pas de 5 K depuis la borne basse, PREMIER changement de
        # signe : loin au-dessus de la rosee, une EOS peut retomber sur la
        # solution triviale et annoncer a tort un liquide (CoolProp PR,
        # n-alcanes a 7 bar, au-dela de 450 K) -- une borne haute seule mentirait
        bas, f_bas = Tb, f(Tb)
        encadre = None
        if f_bas < 0.0:
            T = Tb
            while T < Th:
                T_suiv = min(T + 5.0, Th)
                f_suiv = f(T_suiv)
                if f_suiv > 0.0:
                    encadre = (T, T_suiv)
                    break
                T = T_suiv
        if encadre is None:
            raise ValueError("Flash (P, V/F) : V/F = %.4g non encadre entre %.2f et "
                             "%.2f K ; elargir T_bracket." % (cible, Tb, Th))
        self.T = brentq(f, *encadre, xtol=1e-10, rtol=1e-14)
        self.T_residual = abs(f(self.T))

    def _amorce_eos(self, z, x, y):
        """Options d'une EOS qui les fournit (``CoolPropEOS``) : garde-fou de
        stabilite (Michelsen 1982, I) et amorce des K (eq. 28). Une EOS qui
        ne les expose pas garde l'amorce historique x = y = z."""
        if self.T is None or self.P is None:
            raise ValueError(
                "Flash multi-constituants : T et P sont requises pour demander "
                "les K a l'equation d'etat")
        especes = list(z)
        ordre = getattr(self.eos, 'species', None)
        if ordre is not None and list(ordre) != especes:
            raise ValueError(
                "Flash multi-constituants : l'ordre des especes de l'EOS (%s) "
                "differe de celui de la composition (%s)" % (list(ordre), especes))
        zl = [z[e] for e in especes]
        if self.stability_check and hasattr(self.eos, 'stability'):
            r = self.eos.stability(self.T, self.P, zl)
            self.stability_result = r
            if r['stable']:
                phase = r['feed_phase']      # None : phase unique, non nommee
                raise rachford_rice.SinglePhaseError(
                    "melange STABLE (test de Michelsen, tm_min = %.3g) : phase %s "
                    "unique, aucun flash a deux phases"
                    % (r['tm_min'], phase or "(non nommee)"), phase)
        if hasattr(self.eos, 'initial_K'):
            K0 = dict(zip(especes, self.eos.initial_K(self.T, self.P)))
            try:
                _, x, y = rachford_rice.solve(z, K0)
            except rachford_rice.SinglePhaseError:
                pass                    # amorce historique conservee
        return x, y

    def _publier_port(self, port, composition, debit_molaire):
        """Pose la composition sur le port ; le debit MASSIQUE n'est rempli que
        si les masses molaires sont connues -- sinon il reste None."""
        port.callback = None
        port.set_composition(composition, basis="mole")
        port.h = getattr(self.Inlet, "h", None)
        if self.P is not None:
            port._P = self.P
        elif getattr(self.Inlet, "P", None) is not None:
            port._P = self.Inlet.P
        if self.molar_masses:
            M = math.fsum(composition[e] * float(self.molar_masses[e])
                          for e in composition)
            port._F = debit_molaire * M
        else:
            port._F = None
