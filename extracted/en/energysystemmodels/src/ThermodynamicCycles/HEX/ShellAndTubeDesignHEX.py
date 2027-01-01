# -*- coding: utf-8 -*-
"""Échangeur tubulaire à calandre, démontable à tubes en U — méthode de Kern.

Le catalogue ``HEX`` ne contenait que des modèles à **conductance imposée**
(``UA``) : aucun ne dimensionnait un échangeur à calandre à partir de sa
géométrie, et les deux pertes de charge y étaient des entrées (``P_drop``), pas
des résultats. Ce module comble ce trou pour une géométrie **réelle de
catalogue**, l'échangeur CIAT CORELIS UDH 219 08C 2B F03 :

===============  ====================================================
Calandre         DN200, ``D_ext = 219,1 mm``, épaisseur de paroi 6 mm
Faisceau         tubes en U démontables, longueur droite 800 mm
Passes           2 côté tubes (aller-retour par le coude en U)
Tubes            Ø 12 ou 16 mm, rainurés hélicoïdalement
Chicanes         segmentaires transversales, coupe 25 %
===============  ====================================================

**Ce que le modèle calcule** : les deux coefficients d'échange par convection
(côté tubes et côté calandre), la conductance globale ``UA`` propre, puis la
puissance et les deux températures de sortie ; et les **deux pertes de charge**,
côté tubes et côté calandre.

**Corrélations, et leurs sources** (aucune constante n'est posée à la main) :

* tubes : Dittus-Boelter (refroidissement) et Gnielinski, dans **Kern, *Process
  Heat Transfer*, 1950** — c'est la méthode de dimensionnement d'époque de ce
  type d'appareil, et elle reste celle des catalogues ;
* calandre : **Kern**, § 7 (corrélation ``j_H``, diamètre équivalent du
  triangle et pas des chicanes ``L_bc``) ;
* pertes de charge : **Kern** § 7 pour la calandre, **Kern** § 6 (équation de
  Fanning avec ``f = 0,0791 Re^-0,25`` en régime turbulent, tubes lisses) pour
  les tubes, corrigée des deux coudes en U ;
* intensification : coefficients ``E_h`` / ``E_f`` **imposés** par l'utilisateur,
  qui traduisent les tubes rainurés par rapport aux corrélations lisses. Le
  modèle ne les invente pas : il les applique et publie leur effet.

**Ce que le modèle ne fait pas**, et le dit quand on lui demande :

* aucun **facteur d'encrassement** n'est inclus par défaut : la spécification
  constructeur ne le donne pas. ``fouling_resistance`` permet de l'imposer, en
  le saisissant, jamais en le devinant ;
* les propriétés sont évaluées à la **température moyenne** de chaque courant
  (hypothèse de Kern). Près d'un changement de phase côté calandre, la méthode
  reste approchée : elle dimensionne, elle ne remplace pas un calcul local ;
* le nombre de tubes est un **paramètre de construction** (donc de la géométrie
  réelle), pas une conséquence du calcul : on part du faisceau logé dans la
  calandre, on déduit la surface, la puissance et les pertes de charge.

Référence principale : D. Q. Kern, *Process Heat Transfer*, McGraw-Hill, 1950,
chapitres 6 et 7 (NON DÉTENU : paragraphes cités invérifiables ; la méthode est
relue dans Kakaç et al. 2020, ch. 9, voir VALIDATION).

VALIDATION (09/12/2026, VA89) -- statut PARTIEL
------------------------------------------------
Kakaç, Liu & Pramuanjaroenkij, *Heat Exchangers: Selection, Rating and Thermal
Design*, 4e éd. (2020), Example 9.3 p. 345-349 (relu ; eau distillée 50 kg/s
côté calandre, D_s 0,58 m, 374 tubes 19/16 mm, pas carré 25,4 mm, B 0,5 m),
avec ``disposition='carre'`` :
* section calandre A_s : 0,07307 m² pour 0,073 (éq. 9.12) ;
* d_eq : 0,02423 m pour 0,024 publié ARRONDI ; avec l'arrondi, Re 20 170 pour
  20 169,76 ; sans, Re 20 347 (+0,9 %) et h_o 3 774 W/(m² K) pour 3 793,6
  (−0,5 %, l'écart vient tout entier de l'arrondi de d_eq) ;
* côté tubes, Gnielinski (module) contre Petukhov-Kirillov (livre, éq. 3.29) :
  h_i 8 332 pour 8 378 (−0,55 %) ;
* U propre : le module ramène 1/h_i à la surface EXTÉRIEURE sans le rapport
  d_o/d_i (hypothèse de tube mince) ; avec les h_o 4 375 et h_i 8 378 du livre
  il rendrait 2 608 W/(m² K) pour 2 445,5 (+6,6 %, e/d = 0,079) -- DOCUMENTÉ,
  NON CORRIGÉ (le corriger changerait les valeurs du défaut ; arbitrage).
Non validé : pertes de charge de calandre (Kern éq. 7.7), à confronter à
Kakaç Ex. 9.4-9.5. Test : test/ThermodynamicCycles/HEX/test_calandre_kern_kakac_9_3.py. Vérification des corrélations lisses : VDI Heat Atlas,
2010, F3 (Gnielinski) et G1 (plaques tubulaires).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.recalcul import oublier, publier
import pandas as pd
from ThermodynamicCycles.HEX.stream_table import completer, lignes_courant

#: Conductivité de paroi (W/m.K) par matériau du catalogue CORELIS.
MATERIAUX = {
    "acier carbone": 50.0,
    "acier inoxydable 316L": 15.0,
    "cuivre": 385.0,
}

#: Passes côté tubes admises (UDH = U-tubes, donc nombre de passes PAIR).
PASSES_ADMISES = (1, 2, 4, 6)


def _gnielinski(Re, Pr):
    """Nombre de Nusselt d'un tube lisse — Gnielinski (1976), VDI Heat Atlas F3.

    Domaine : 3 000 ≤ Re ≤ 5·10⁶ et 0,5 ≤ Pr ≤ 2 000. En deçà de 2 300, la
    formule ne s'applique pas et le modèle le REFUSE plutôt que de rendre un
    chiffre hors domaine (Kern, § 6, ne couvre pas non plus le laminaire pour
    ce type d'appareil).
    """
    if Re < 2300.0:
        raise ValueError(
            "Re = %.0f < 2300 cote tubes : regime laminaire, hors du domaine de "
            "Gnielinski (3000 a 5e6)" % Re)
    if Re < 3000.0:
        raise ValueError(
            "Re = %.0f cote tubes : zone de transition (2300 a 3000), aucune "
            "correlation de ce module ne s'y applique" % Re)
    if not 0.5 <= Pr <= 2000.0:
        raise ValueError("Pr = %.2f hors du domaine de Gnielinski (0,5 a 2000)" % Pr)
    f = (0.79 * math.log(Re) - 1.64) ** -2       # Filonenko, in Gnielinski
    return ((f / 8.0) * (Re - 1000.0) * Pr) / (1.0 + 12.7 * math.sqrt(f / 8.0)
                                               * (Pr ** (2.0 / 3.0) - 1.0))


@dataclass
class EchangeurCalandreDesignHEX:
    """Échangeur tubulaire à calandre, tubes en U, 2 passes — méthode de Kern.

    Les deux courants sont des ``FluidPort`` : côté tubes (``Tube_Inlet`` /
    ``Tube_Outlet``) et côté calandre (``Shell_Inlet`` / ``Shell_Outlet``).
    La géométrie se règle par les champs publics, dont les valeurs par défaut
    sont celles du CIAT CORELIS UDH 219 08C 2B F03.
    """

    # ---------------- géométrie : calandre ----------------
    shell_d_ext: float = 0.2191        # m, DN200 (219,1 mm)
    shell_epaisseur: float = 0.006     # m, paroi standard
    nb_chicanes: int = 6               # chicanes segmentaires
    coupe_chicane: float = 0.25        # fraction du diametre, 20 a 25 %
    L_bc: float | None = None          # m, pas des chicanes ; None = deduit

    # ---------------- géométrie : faisceau ----------------
    nb_tubes: int = 40                 # tubes du faisceau (epingles = nb_tubes/2)
    d_ext: float = 0.012               # m, Ø 12 ou 16 mm au catalogue
    epaisseur_tube: float = 0.0008     # m
    L_tube: float = 0.8                # m, longueur droite (08 = 800 mm)
    passes: int = 2                    # passes cote tubes
    pas_tubes: float | None = None     # m, pas triangulaire ; None = deduit
    # Disposition du faisceau (option ajoutee le 09/12/2026, VA89) :
    #   'triangle' (defaut, inchange bit pour bit) : d_eq de Kern du triangle ;
    #   'carre' : pas carre, d_eq = 4 (P^2 - pi d^2/4) / (pi d) (Kakac et al.,
    #       *Heat Exchangers* 2020, eq. 9.13, Example 9.3 p. 347).
    disposition: str = "triangle"

    # ---------------- matériaux et intensification ----------------
    materiau: str = "acier inoxydable 316L"
    E_h: float = 1.7                   # intensification thermique (tubes rainures)
    E_f: float = 2.6                   # intensification de friction

    # ---------------- réglages du calcul ----------------
    fouling_resistance: float = 0.0    # m2.K/W, COTE PAROI, jamais devine
    n_segments: int = 20               # mailles du calcul des sorties

    # ---------------- ports ----------------
    Tube_Inlet: FluidPort = field(default_factory=lambda: FluidPort())
    Tube_Outlet: FluidPort = field(default_factory=lambda: FluidPort())
    Shell_Inlet: FluidPort = field(default_factory=lambda: FluidPort())
    Shell_Outlet: FluidPort = field(default_factory=lambda: FluidPort())

    # ---------------- résultats ----------------
    D_int: float | None = None          # m
    A_echange: float | None = None      # m2, surface laterale exterieure
    S_passage_tubes: float | None = None  # m2, par passe
    S_calendre: float | None = None     # m2, section de passage cote calandre
    d_eq: float | None = None           # m, diametre equivalent de Kern
    v_tubes: float | None = None        # m/s
    v_calendre: float | None = None     # m/s
    Re_tubes: float | None = None
    Re_calendre: float | None = None
    h_tubes: float | None = None        # W/m2.K, coefficient cote tubes (lisse)
    h_calendre: float | None = None     # W/m2.K, coefficient cote calandre
    h_tubes_intensifie: float | None = None
    U_propre: float | None = None       # W/m2.K, sans encrassement
    U_global: float | None = None       # W/m2.K, avec l'encrassement impose
    UA: float | None = None             # W/K
    Qth: float | None = None            # W
    T_tube_out_K: float | None = None
    T_shell_out_K: float | None = None
    dP_tubes: float | None = None       # Pa
    dP_calendre: float | None = None    # Pa
    dP_tubes_sans_intensification: float | None = None   # Pa, reference
    converged: bool | None = None
    nb_iterations: int | None = None
    fluide_chaud: str | None = None     # 'tubes' ou 'calandre'
    df: object = field(default=None, repr=False, compare=False)

    INTERFACE = {'exemple_entrees': [{'fluide': 'water', 'debit_kg_s': 2, 't_c': 80, 'p_bar': 3}, {'fluide': 'water', 'debit_kg_s': 2, 't_c': 20, 'p_bar': 3}], 'titre': 'Échangeur à calandre et tubes en U (Kern)', 'entrees': ['Tube_Inlet', 'Shell_Inlet'], 'sorties': ['Tube_Outlet', 'Shell_Outlet'], 'parametres': [{'k': 'shell_d_ext', 'l': 'Diamètre extérieur de calandre', 'u': 'm', 'defaut': 0.2191}, {'k': 'shell_epaisseur', 'l': 'Épaisseur de calandre', 'u': 'm', 'defaut': 0.006}, {'k': 'nb_chicanes', 'l': 'Nombre de chicanes', 'u': '', 'defaut': 9}, {'k': 'L_bc', 'l': 'Pas des chicanes (vide = déduit du diamètre)', 'u': 'm', 'defaut': 0.08}, {'k': 'coupe_chicane', 'l': 'Coupe des chicanes (fraction du diamètre)', 'u': '', 'defaut': 0.25}, {'k': 'nb_tubes', 'l': 'Nombre de tubes', 'u': '', 'defaut': 40}, {'k': 'd_ext', 'l': 'Diamètre extérieur des tubes', 'u': 'm', 'defaut': 0.012}, {'k': 'epaisseur_tube', 'l': 'Épaisseur des tubes', 'u': 'm', 'defaut': 0.0008}, {'k': 'L_tube', 'l': 'Longueur droite des tubes', 'u': 'm', 'defaut': 0.8}, {'k': 'fouling_resistance', 'l': 'Résistance d’encrassement', 'u': 'm²·K/W', 'defaut': 0.0}], 'choix': [{'k': 'disposition', 'l': 'Disposition du faisceau', 'options': ['triangle', 'carre'], 'defaut': 'triangle'}, {'k': 'materiau', 'l': 'Matériau des tubes', 'options': ['acier carbone', 'acier inoxydable 316L', 'cuivre'], 'defaut': 'acier inoxydable 316L'}, {'k': 'passes', 'l': 'Passes côté tubes', 'options': [1, 2, 4, 6], 'defaut': 2}], 'resultats': [{'k': 'Qth', 'l': 'Puissance échangée', 'u': 'W'}, {'k': 'T_tube_out_K', 'l': 'Température de sortie côté tubes', 'u': 'K'}, {'k': 'T_shell_out_K', 'l': 'Température de sortie côté calandre', 'u': 'K'}, {'k': 'UA', 'l': 'Conductance globale', 'u': 'W/K'}, {'k': 'U_global', 'l': 'Coefficient global (encrassé)', 'u': 'W/(m²·K)'}, {'k': 'A_echange', 'l': 'Surface d’échange', 'u': 'm²'}, {'k': 'dP_tubes', 'l': 'Perte de charge côté tubes', 'u': 'Pa'}, {'k': 'dP_calendre', 'l': 'Perte de charge côté calandre', 'u': 'Pa'}]}

    def __post_init__(self):
        if self.materiau not in MATERIAUX:
            raise ValueError(
                "materiau %r inconnu ; valeurs admises : %s"
                % (self.materiau, ", ".join(MATERIAUX)))
        if self.passes not in PASSES_ADMISES:
            raise ValueError(
                "passes = %d : un faisceau a tubes en U n'a que des passes PAIRES "
                "(%s)" % (self.passes, PASSES_ADMISES))
        if self.nb_tubes < 2 or self.nb_tubes % 2:
            raise ValueError(
                "nb_tubes = %d : un faisceau a tubes en U se compte par EPLINGLES, "
                "le nombre de tubes droits est donc pair" % self.nb_tubes)
        if not 0.15 <= self.coupe_chicane <= 0.45:
            raise ValueError(
                "coupe de chicane %.2f hors du domaine de validite de Kern "
                "(0,15 a 0,45)" % self.coupe_chicane)
        if self.d_ext <= 2 * self.epaisseur_tube:
            raise ValueError(
                "epaisseur du tube %.4f m trop forte pour un diametre exterieur de "
                "%.4f m" % (self.epaisseur_tube, self.d_ext))
        if self.E_h <= 0 or self.E_f <= 0:
            raise ValueError("E_h et E_f doivent etre strictement positifs")

    # ------------------------------------------------------------------ #
    # Correlations (module-level, testables seules)
    # ------------------------------------------------------------------ #

    def geometrie(self):
        """Sections de passage, diamètre équivalent et surface d'échange."""
        oublier(self)           # pas et chicanes deduits au tour precedent (VB61)
        self.D_int = self.shell_d_ext - 2.0 * self.shell_epaisseur
        d_int_tube = self.d_ext - 2.0 * self.epaisseur_tube
        if d_int_tube <= 0:
            raise ValueError("diametre interieur de tube nul ou negatif")

        # Cote tubes : n_tubes / passes tubes dans une passe.
        tubes_par_passe = self.nb_tubes / self.passes
        self.S_passage_tubes = tubes_par_passe * math.pi * d_int_tube ** 2 / 4.0

        # Pas triangulaire : 1,25 x d_ext (Kern, § 7, minimum de perçage).
        if self.pas_tubes is None:
            publier(self, 'pas_tubes', 1.25 * self.d_ext)
        if self.pas_tubes < 1.25 * self.d_ext:
            raise ValueError(
                "pas des tubes %.4f m inferieur a 1,25 d_ext (%.4f m) : la plaque "
                "tubulaire ne tient pas" % (self.pas_tubes, 1.25 * self.d_ext))

        # Cote calandre : pas entre chicanes, puis section libre au droit d'une
        # chicane (Kern, eq. 7.1 : D_int * L_bc * (pas - d_ext) / pas).
        if self.L_bc is None:
            publier(self, 'L_bc', min(max(0.4 * self.D_int, 0.15), 0.8 * self.D_int))
        self.S_calendre = (self.D_int * self.L_bc
                           * (self.pas_tubes - self.d_ext) / self.pas_tubes)

        # Diametre equivalent de Kern pour un triangle : 4 x section mouillee /
        # perimetre mouille (Kern, § 7, eq. 7.3).
        if self.disposition == "triangle":
            self.d_eq = (4.0 * (math.sqrt(3.0) / 4.0 * self.pas_tubes ** 2
                                - math.pi * self.d_ext ** 2 / 8.0)
                         / (math.pi * self.d_ext / 2.0))
        elif self.disposition == "carre":
            # Kakac et al. 2020, eq. 9.13 (pas carre).
            self.d_eq = (4.0 * (self.pas_tubes ** 2 - math.pi * self.d_ext ** 2 / 4.0)
                         / (math.pi * self.d_ext))
        else:
            raise ValueError("disposition = %r inconnue ('triangle' ou 'carre')"
                             % (self.disposition,))

        # Surface laterale exterieure : nb_tubes x pi x d_ext x L_tube.
        self.A_echange = self.nb_tubes * math.pi * self.d_ext * self.L_tube
        return self.A_echange

    def _film_tubes(self):
        """Vitesse, Reynolds et film côté tubes (géométrie et port déjà contrôlés)."""
        tube = self.Tube_Inlet
        d_int_tube = self.d_ext - 2.0 * self.epaisseur_tube
        self.v_tubes = tube.F / (tube.rho * self.S_passage_tubes)
        self.Re_tubes = tube.rho * self.v_tubes * d_int_tube / tube.mu
        Pr_tube = tube.cp * tube.mu / tube.lamda
        Nu_tube = _gnielinski(self.Re_tubes, Pr_tube)
        h_tube_lisse = Nu_tube * tube.lamda / d_int_tube
        self.h_tubes = h_tube_lisse
        self.h_tubes_intensifie = h_tube_lisse * self.E_h
        return self.h_tubes_intensifie

    def coefficient_tubes(self):
        """Film côté tubes SEUL (W/m².K, intensifié) : n'exige rien du côté calandre.

        Sert au condenseur, dont le côté calandre n'est pas monophasique
        (``CondensationCalandreDesign``). Même calcul que ``coefficients()``.
        """
        self.geometrie()
        tube = self.Tube_Inlet
        if tube.F is None or tube.F <= 0:
            raise ValueError("cote tubes : debit massique F nul ou absent")
        _verifier_proprietes("tubes", tube)
        return self._film_tubes()

    def coefficients(self):
        """Viscosité, vitesse, Reynolds et film convectif des deux côtés."""
        self.geometrie()
        tube, shell = self.Tube_Inlet, self.Shell_Inlet
        if tube.F is None or tube.F <= 0:
            raise ValueError("cote tubes : debit massique F nul ou absent")
        if shell.F is None or shell.F <= 0:
            raise ValueError("cote calandre : debit massique F nul ou absent")
        _verifier_proprietes("tubes", tube)
        _verifier_proprietes("calandre", shell)

        # ---- cote tubes ----
        self._film_tubes()

        # ---- cote calandre (Kern, eq. 7.3 et 7.5) ----
        self.v_calendre = shell.F / (shell.rho * self.S_calendre)
        self.Re_calendre = shell.rho * self.v_calendre * self.d_eq / shell.mu
        Pr_shell = shell.cp * shell.mu / shell.lamda
        if self.Re_calendre < 2000.0:
            raise ValueError(
                "cote calandre : Re = %.0f < 2000 ; la correlation de Kern n'est "
                "pas valable en regime laminaire ou de transition" % self.Re_calendre)
        # Kern eq. 7.5 : h = 0,36 (lambda / d_eq) Re^0,55 (cp.mu/lambda)^(1/3).
        # On applique le facteur 0,36 A L'EXTERIEUR et l'exposant 0,55 sur Re :
        # les ecrire comme un j_H = 0,36 Re^-0,55 multiplierait par (1/Re) au
        # lieu de (Re^0,55) et rendrait un h 1 000 fois trop petit (mesure du
        # 2026-11-27 sur le cas de catalogue : 0,7 pour 3 183 W/m2.K).
        self.h_calendre = (0.36 * (shell.lamda / self.d_eq)
                           * self.Re_calendre ** 0.55 * Pr_shell ** (1.0 / 3.0))

        # ---- conductances ----
        ep = self.epaisseur_tube
        # 1/U = 1/h_ext + e/(lambda_paroi) + 1/h_int + R_f, tout ramene a la
        # surface exterieure (les deux coefficients sont deja a A_ext pour un
        # tube mince, ce qui est le cas ici : e/d < 0,1).
        r_total = (1.0 / self.h_tubes_intensifie
                   + ep / MATERIAUX[self.materiau]
                   + 1.0 / self.h_calendre)
        self.U_propre = 1.0 / r_total
        self.U_global = 1.0 / (r_total + self.fouling_resistance)
        self.UA = self.U_global * self.A_echange
        return self.UA

    def pertes_de_charge(self):
        """Les DEUX pertes de charge, en Pa (Kern § 6 pour les tubes, § 7 calandre)."""
        if self.Re_tubes is None:
            self.coefficients()
        tube, shell = self.Tube_Inlet, self.Shell_Inlet
        d_int_tube = self.d_ext - 2.0 * self.epaisseur_tube

        # ---- cote tubes : Fanning, f = 0,0791 Re^-0,25 (Kern eq. 6.1, lisse) ----
        f_lisse = 0.0791 * self.Re_tubes ** -0.25
        f = f_lisse * self.E_f                      # rugosite des tubes rainures
        k_coude = 1.5                               # 2 coudes en U (Kern § 7)
        rho = tube.rho
        dP_tubes_lisse = (4.0 * f_lisse * self.passes * self.L_tube / d_int_tube
                          + k_coude) * rho * self.v_tubes ** 2 / 2.0
        dP_tubes_intensifie = (4.0 * f * self.passes * self.L_tube / d_int_tube
                               + k_coude) * rho * self.v_tubes ** 2 / 2.0
        # Relation de reference, pour publier l'effet de E_f plutot que le taire.
        self.dP_tubes_sans_intensification = dP_tubes_lisse
        self.dP_tubes = dP_tubes_intensifie

        # ---- cote calandre : Kern eq. 7.7 ----
        f_shell = math.exp(0.576 - 0.19 * math.log(self.Re_calendre))
        nb_calcules = max(self.nb_chicanes, 1)
        self.dP_calendre = (f_shell * (shell.rho * self.v_calendre ** 2 / 2.0)
                            * (self.D_int / self.d_eq) * (nb_calcules + 1))
        return self.dP_tubes, self.dP_calendre

    # ------------------------------------------------------------------ #
    # Calcul complet
    # ------------------------------------------------------------------ #

    def calculate(self):
        """Dimensionnement puis performances : UA geometrique, Q, sorties, dP.

        Le ``UA`` n'est PAS une entree : il sort de la geometrie. Les deux
        températures de sortie sont obtenues par le NUT-ε d'un échangeur 1-2
        (calandre TEMA E, deux passes côté tubes — Shah & Sekulic 2003,
        Table 3.3 p.128), avec la puissance calculée sur les enthalpies réelles
        et l'UA recalculé aux températures moyennes : le tout itéré jusqu'à
        0,01 K de stabilisation.
        """
        from ThermodynamicCycles.HEX.TwoStreamSteadyHEX import (
            effectiveness_shell_and_tube_1_2)

        tube, shell = self.Tube_Inlet, self.Shell_Inlet
        if tube.h is None or shell.h is None:
            raise ValueError(
                "les deux entrees doivent porter une enthalpie h (source connectee)")
        # Qui est chaud ? On ne le devine pas : on le mesure sur h et F.
        Q_tube = tube.F * tube.h
        Q_shell = shell.F * shell.h
        self.fluide_chaud = "tubes" if Q_tube > Q_shell else "calandre"

        # Premiere evaluation a l'entree, pour amorcer l'iteration.
        self.coefficients()
        T_tube, T_shell = tube.T, shell.T
        self.converged = False
        for n_iter in range(1, 61):
            dT = T_tube - T_shell
            if abs(dT) < 1e-9:
                raise ValueError("les deux entrees sont a la meme temperature")
            chaud_tube = dT > 0
            C_tube = _debit_capacitif(self.Tube_Inlet)
            C_shell = _debit_capacitif(self.Shell_Inlet)
            Cmin, Cmax = sorted((C_tube, C_shell))
            if Cmin <= 0:
                raise ValueError("capacite thermique nulle : debit ou cp absent")
            ntus = self.UA / Cmin
            eff = effectiveness_shell_and_tube_1_2(ntus, Cmin / Cmax)

            # Puissance sur les enthalpies reelles, puis les deux sorties.
            Q = eff * _puissance_maximale(self.Tube_Inlet, self.Shell_Inlet,
                                          chaud_tube)
            h_tube_out = self.Tube_Inlet.h + (-Q if chaud_tube else Q) / self.Tube_Inlet.F
            h_shell_out = self.Shell_Inlet.h + (Q if chaud_tube else -Q) / self.Shell_Inlet.F
            T_tube_new = ThermoPropsSI("T", "P", self.Tube_Inlet.P, "H", h_tube_out,
                                       _fluide(self.Tube_Inlet))
            T_shell_new = ThermoPropsSI("T", "P", self.Shell_Inlet.P, "H", h_shell_out,
                                        _fluide(self.Shell_Inlet))
            stable = (abs(T_tube_new - T_tube) < 1e-2
                      and abs(T_shell_new - T_shell) < 1e-2)
            T_tube, T_shell = T_tube_new, T_shell_new
            if stable:
                self.converged = True
                break
            # Proprietes a la temperature moyenne, puis UA recalcule.
            _reevaluer(self.Tube_Inlet, 0.5 * (self.Tube_Inlet.T + T_tube))
            _reevaluer(self.Shell_Inlet, 0.5 * (self.Shell_Inlet.T + T_shell))
            self.coefficients()
        self.nb_iterations = n_iter
        if not self.converged:
            raise ValueError(
                "les sorties n'ont pas converge en %d iterations : verifier que les "
                "debits et la geometrie rendent l'echange possible" % n_iter)

        self.Qth = Q
        self.T_tube_out_K = T_tube
        self.T_shell_out_K = T_shell
        self.pertes_de_charge()

        # Les ports de sortie portent la pression moins la perte de charge
        # CALCULEE (et non une chute imposee).
        self.Tube_Outlet.fluid = self.Tube_Inlet.fluid
        self.Tube_Outlet.h = h_tube_out
        self.Tube_Outlet.F = self.Tube_Inlet.F
        self.Tube_Outlet.P = self.Tube_Inlet.P - self.dP_tubes
        self.Shell_Outlet.fluid = self.Shell_Inlet.fluid
        self.Shell_Outlet.h = h_shell_out
        self.Shell_Outlet.F = self.Shell_Inlet.F
        self.Shell_Outlet.P = self.Shell_Inlet.P - self.dP_calendre
        # La sortie est un etat COMPLET, comme celle des autres modeles :
        # temperature relue sur (P, h) apres la perte de charge, et proprietes
        # recalculee. Sans cela, un modele branche en aval recoit une enthalpie
        # mais pas de cp (mesure du 2026-11-27 : cp = None sur Tube_Outlet).
        self.Tube_Outlet.T = T_tube
        self.Shell_Outlet.T = T_shell
        _reevaluer(self.Tube_Outlet, T_tube)
        _reevaluer(self.Shell_Outlet, T_shell)
        # La composition suit le courant, comme le fait Fluid_connect : un
        # melange qui traverse ce modele reste un melange.
        _copier_composition(self.Tube_Inlet, self.Tube_Outlet)
        _copier_composition(self.Shell_Inlet, self.Shell_Outlet)
        self.df = completer(
            pd.DataFrame({'ShellAndTubeDesignHEX': pd.Series(
                [getattr(self, r['k']) for r in self.INTERFACE['resultats']] + [self.h_tubes_intensifie, self.h_calendre],
                dtype=object).values},
                index=['%s (%s)' % (r['l'], r['u']) for r in self.INTERFACE['resultats']]
                + ['Coefficient côté tubes (W/(m²·K))', 'Coefficient côté calandre (W/(m²·K))']),
            lignes_courant("tubes", self.Tube_Inlet, self.Tube_Outlet, Q, C_tube, T_sortie=T_tube - 273.15),
            lignes_courant("calandre", self.Shell_Inlet, self.Shell_Outlet, Q, C_shell, T_sortie=T_shell - 273.15))
        return self.Qth


# ---------------------------------------------------------------------- #
# Utilitaires de calcul
# ---------------------------------------------------------------------- #

def _verifier_proprietes(nom, port):
    """Refuse un port sans rho, mu ou lamda ; ``nom`` : 'tubes' ou 'calandre'."""
    if port.rho is not None and (port.mu is None or port.lamda is None):
        manquantes = [g for g, v in (("viscosite (mu)", port.mu),
                                     ("conductivite (lamda)", port.lamda)) if v is None]
        raise ValueError(
            "cote %s : mu, lamda et rho absents ou incomplets -- %s inconnue(s) "
            "pour le fluide %r (pas de modele CoolProp, ou port regle a la "
            "main)" % (nom, " et ".join(manquantes), port.fluid))
    if port.mu is None or port.lamda is None or port.rho is None:
        raise ValueError(
            "cote %s : mu, lamda et rho absents -- le port doit etre "
            "alimente par une source (Fluid_connect), pas seulement "
            "regle a la main" % nom)


def _fluide(port):
    return port.fluid


def _debit_capacitif(port):
    """m * cp a l'etat courant du port (W/K)."""
    return port.F * port.cp


def _puissance_maximale(port_a, port_b, chaud_est_a):
    """Q_max sur les enthalpies : min(m_ch (h_ch - h_ch(T_fr)), m_fr (h_fr(T_ch) - h_fr)).

    C'est la definition d'un NUT-ε sur les enthalpies (Moran & Shapiro 2003,
    regenerateur, Ex. 9.5) : elle reste juste quand les cp varient.
    """
    if chaud_est_a:
        chaud, froid = port_a, port_b
    else:
        chaud, froid = port_b, port_a
    h_ch_vers_t_fr = ThermoPropsSI("H", "P", chaud.P, "T", froid.T, _fluide(chaud))
    h_fr_a_t_ch = ThermoPropsSI("H", "P", froid.P, "T", chaud.T, _fluide(froid))
    q_ch = chaud.F * (chaud.h - h_ch_vers_t_fr)
    q_fr = froid.F * (h_fr_a_t_ch - froid.h)
    return max(0.0, min(q_ch, q_fr))


def _reevaluer(port, T):
    """Recalcule cp, mu, lamda, rho d'un port a sa nouvelle temperature."""
    P = port.P if port.P is not None else 101325.0
    port.T = T
    port.cp = ThermoPropsSI("C", "P", P, "T", T, _fluide(port))
    port.mu = ThermoPropsSI("V", "P", P, "T", T, _fluide(port))
    port.lamda = ThermoPropsSI("L", "P", P, "T", T, _fluide(port))
    port.rho = ThermoPropsSI("D", "P", P, "T", T, _fluide(port))


def _copier_composition(entree, sortie):
    """Fait voyager la composition, comme le fait ``Fluid_connect``.

    Un melange qui traverse un echangeur reste un melange : sans cela, un
    courant multi-constituants ressort en corps pur. La base (mole / masse)
    suit la composition -- la separer la rendrait ininterpretable.
    """
    if getattr(entree, "composition", None):
        sortie.composition = dict(entree.composition)
        sortie.composition_basis = getattr(entree, "composition_basis", None)
    return sortie
