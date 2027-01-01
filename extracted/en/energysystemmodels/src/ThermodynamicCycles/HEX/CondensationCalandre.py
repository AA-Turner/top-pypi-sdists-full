# -*- coding: utf-8 -*-
"""Condensation en calandre : raccordement des corrélations publiées au modèle de Kern.

Le modèle ``EchangeurCalandreDesignHEX`` dimensionne un échangeur tubulaire par
la méthode de Kern, qui évalue les propriétés à la température moyenne et
traite le côté calandre comme un écoulement **monophasique** (``h = 0,36
lambda/d_eq Re^0,55 Pr^1/3``). Dès qu'un côté condense, cette formule n'est
plus la bonne : elle ignore la chaleur latente.

MESURE (2026-11-28), R-134a saturant à 40 °C, d = 8 mm, G = 300 kg/(m²·s),
x = 0,5 :

    Shah (2009)                 h = 3 160 W/(m²·K)
    Cavallini et al. (2006)     h = 2 866 W/(m²·K)
    Dittus-Boelter liquide seul h =   430 W/(m²·K)

soit un rapport de **7,4** entre la condensation réelle et l'approche
monophasique. Un échangeur dimensionné par Kern sur un service de condensation
sort donc 7 fois trop grand, ou n'échange pas la puissance attendue.

**Ce que ce module fait** : il prend une géométrie de calandre, un titre
d'entrée et de sortie, et calcule le coefficient de condensation côté calandre
par la corrélation publiée, puis la conductance globale et la puissance. Il ne
modifie pas ``EchangeurCalandreDesignHEX`` : il s'ajoute à côté, et réutilise
sa géométrie.

DEUX FAMILLES DE CORRÉLATIONS (``correlation``)
-----------------------------------------------
* **Autour d'un faisceau de tubes horizontaux** (le cas d'une calandre) :
  ``'faisceau_kern'`` (recommandée pour la conception, Kakaç p. 271),
  ``'faisceau_nusselt'`` (la plus prudente) et ``'faisceau_eissenberg'`` (la
  moins prudente). Coefficient d'un tube isolé de Nusselt (éq. 8.2), corrigé de
  l'écoulement du condensat sur les tubes inférieurs :
      h1  = 0,728 [rho_l (rho_l - rho_v) g h_lv k_l³ / (mu_l dT d)]^(1/4)  (8.2)
      hmN = h1 N^(-1/4)                      Nusselt                       (8.8)
      hmN = h1 N^(-1/6)                      Kern                          (8.10)
      hmN = h1 (0,60 + 0,42 N^(-1/4))        Eissenberg                    (8.12)
  d = diamètre EXTÉRIEUR du tube, dT = T_sat - T_paroi (``delta_T``), N = nombre
  de tubes dans une colonne verticale (``nb_tubes_colonne``). Les deux sont
  obligatoires : N se lit sur le plan de perçage, il n'est pas deviné.
* **À l'intérieur d'un tube** : ``'shah_2009'`` (défaut historique, inchangé) et
  ``'cavallini_2006'``. Employées ici autour des tubes avec d = d_eq, donc HORS
  de leur configuration ; un avertissement le dit à chaque calcul. Mesuré,
  R-134a, 47 °C, dT = 7 K, tubes de 19 mm en triangle : Cavallini rend 1 250,
  1 409, 1 880 et 2 652 W/(m²·K) à 0,2, 0,4, 1,0 et 2,0 kg/s ; Kern (N = 6)
  rend 1 302 à tous les débits.

PUISSANCE ET SURFACE
--------------------
``puissance`` est la puissance À ÉVACUER, débit × chaleur latente × écart de
titre : elle ne dépend pas de la surface. Ce que la surface permet se juge en
comparant ``UA`` (disponible) à ``UA_requis`` = puissance / DTLM, publié avec
``surface_requise`` quand le port ``geo.Tube_Inlet`` est complet (débit,
pression, enthalpie) ; sinon ces deux résultats valent ``None``. Un ``UA``
insuffisant est signalé.

SOURCE (``references()``) : Kakaç, Liu & Pramuanjaroenkij, *Heat Exchangers:
Selection, Rating, and Thermal Design*, 4e éd., CRC Press 2020, § 8.3.1 et
8.4.1, p. 266-273, relu sur la page.

VALIDATION (test/Reference/test_vb27_37_va115_corrections.py)
-------------------------------------------------------------
Calculé / publié, W/(m²·K), avec les propriétés imprimées p. 267 :
* Ex. 8.1 p. 266-267, tube isolé, R-134a 47 °C, paroi 40 °C, 19 mm :
  1 620,8 / 1 620,8 ;
* Ex. 8.3 p. 271-273, faisceau de 41 tubes, Kern / Nusselt / Eissenberg :
  carré (N = 6) 1 202 / 1 036 / 1 407 pour 1 202 / 1 036 / 1 407 ;
  triangle (N = 3) 1 350 / 1 232 / 1 490 pour 1 350 / 1 232 / 1 490.
La classe prend ses propriétés dans CoolProp (mu_l 1,475e-4 Pa.s et k_l
0,0717 W/(m.K) pour 1,72e-4 et 0,068 imprimés) : elle rend 1 302 pour 1 202 en
Kern, N = 6, soit +8,3 %. Écart de propriétés, non de formule.
Non validé : ``U_global``, ``UA_requis`` (définitions, contrôlées par bilan).

LIMITES du faisceau : vapeur au repos (l'effet de sa vitesse, éq. 8.13 à 8.18,
n'est pas compté), vapeur saturée pure sans incondensables, film laminaire,
tubes lisses horizontaux ; ``delta_T`` est une donnée, non rebouclée sur le
flux. Tube mince, comme le modèle de Kern (1/h_tubes non corrigé de d_ext/d_int).

**Ce qu'il ne fait pas** : il ne remplace pas un calcul local tube par tube.
Le titre varie le long du faisceau ; ici on l'intègre sur le trajet par une
moyenne de titre fournie par l'appelant, et on le dit quand il est mal posé
(chute de pression non bouclée sur le changement de titre).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from CoolProp.CoolProp import PropsSI

from HeatTransfer.FlowBoiling import G_ACCEL, SaturationProperties
from HeatTransfer.FlowCondensation import cavallini_2006, shah_2009
from ThermodynamicCycles.FluidPort.FluidPort import ThermoPropsSI

#: Corrélations de condensation À L'INTÉRIEUR d'un tube, par nom.
CORRELATIONS = {
    'shah_2009': shah_2009,
    'cavallini_2006': cavallini_2006,
}

#: Correction d'écoulement du condensat h_mN / h_1 sur une colonne de N tubes
#: (Kakaç et al. 2020, éq. 8.10, 8.8 et 8.12, p. 270-271).
CORRELATIONS_FAISCEAU = {
    'faisceau_kern': lambda N: N ** (-1.0 / 6.0),
    'faisceau_nusselt': lambda N: N ** -0.25,
    'faisceau_eissenberg': lambda N: 0.60 + 0.42 * N ** -0.25,
}

SOURCE_FAISCEAU = ("Kakac, Liu & Pramuanjaroenkij, Heat Exchangers, 4e ed., CRC Press "
                   "2020, eq. (8.2), (8.8), (8.10), (8.12), p. 266-271")

#: Débit massique par unité de surface du faisceau, au-delà duquel la chute de
#: pression n'est plus négligeable devant la pression de saturation.
G_SIGNAL = 400.0


def references():
    """Citations vérifiées des formules de faisceau."""
    from ThermodynamicCycles.References import cite
    return [cite('kakac_2020', chapter=8, page='266-273',
                 note="eq. (8.2), (8.8), (8.10), (8.12) ; Ex. 8.1 et 8.3")]


def nusselt_tube_horizontal(k_l, rho_l, rho_v, mu_l, h_lv, d, delta_T, g=G_ACCEL):
    """Coefficient moyen (W/m².K) d'un film laminaire autour d'UN tube horizontal.

    Kakaç et al. 2020, éq. (8.2) p. 266 : vapeur saturée au repos, paroi
    isotherme. ``d`` : diamètre extérieur (m) ; ``delta_T`` = T_sat - T_paroi (K) ;
    propriétés du liquide et de la vapeur à saturation, SI.
    """
    if delta_T is None or not delta_T > 0 or not d > 0:
        raise ValueError(
            "film de Nusselt : delta_T = T_sat - T_paroi (%r K) et d (%r m) "
            "doivent etre > 0" % (delta_T, d))
    return 0.728 * (rho_l * (rho_l - rho_v) * g * h_lv * k_l ** 3
                    / (mu_l * delta_T * d)) ** 0.25


@dataclass
class CondensationCalandreDesign:
    """Condensation côté calandre, corrélation publiée sur la géométrie de Kern.

    On passe l'objet ``EchangeurCalandreDesignHEX`` déjà calculé : sa géométrie
    (d_eq, S_calendre, A_echange) et son coefficient côté tubes servent ici. Le
    côté tubes reste monophasique, ce qui est le cas courant d'un condenseur à
    eau. ``geo.h_tubes_intensifie`` déjà calculé est repris tel quel ; sinon il
    est calculé depuis ``geo.Tube_Inlet`` seul (aucun débit côté calandre à
    fournir). La résistance d'encrassement est ``geo.fouling_resistance``.
    """

    geo: object
    fluide: str
    P_cond: float
    debit_massique: float
    x_entree: float = 0.9
    x_sortie: float = 0.1
    correlation: str = 'shah_2009'
    delta_T: float | None = None
    orientation: str = 'horizontal'
    nb_tubes_colonne: float | None = None   # tubes par colonne verticale (faisceau_*)

    h_condensation: float = 0.0
    h_tubes: float = 0.0
    U_global: float = 0.0
    UA: float = 0.0
    U_propre: float = 0.0               # W/m2.K, sans encrassement
    puissance: float = 0.0              # W, A EVACUER (independante de la surface)
    UA_requis: float | None = None      # W/K, puissance / DTLM
    surface_requise: float | None = None  # m2, UA_requis / U_global
    T_eau_sortie: float | None = None   # K, cote tubes, si puissance evacuee
    flux_massique: float = 0.0
    titre_moyen: float = 0.0
    regime: str = ''
    avertissements: list = None
    citations: list = None

    def __post_init__(self):
        self.avertissements = []
        self.citations = []
        self._verifier_entrees()

    def _verifier_entrees(self):
        if not 0.0 < self.x_entree < 1.0 or not 0.0 < self.x_sortie < 1.0:
            raise ValueError(
                "les titres doivent etre dans ]0, 1[ : au-dela, la derniere "
                "goutte demande un calcul de zone distinct, que ce module ne "
                "fait pas (x_entree=%r, x_sortie=%r)"
                % (self.x_entree, self.x_sortie))
        if self.x_sortie > self.x_entree:
            raise ValueError(
                "un condenseur a un titre qui DECROIT : x_sortie (%r) doit etre "
                "inferieur a x_entree (%r)" % (self.x_sortie, self.x_entree))
        if self.debit_massique <= 0:
            raise ValueError("debit massique nul ou negatif")
        if self.correlation in CORRELATIONS_FAISCEAU:
            if self.delta_T is None or not self.delta_T > 0:
                raise ValueError(
                    "%s demande delta_T = T_sat - T_paroi > 0 (K), recu %r"
                    % (self.correlation, self.delta_T))
            if self.nb_tubes_colonne is None or not self.nb_tubes_colonne >= 1:
                raise ValueError(
                    "%s demande nb_tubes_colonne >= 1, nombre de tubes d'une "
                    "colonne verticale lu sur le plan de percage (recu %r)"
                    % (self.correlation, self.nb_tubes_colonne))
            if self.orientation != 'horizontal':
                raise ValueError(
                    "%s ne vaut que pour un faisceau horizontal (orientation = %r)"
                    % (self.correlation, self.orientation))
        elif self.correlation not in CORRELATIONS:
            raise ValueError(
                "correlation %r inconnue ; disponibles : %s"
                % (self.correlation, sorted(CORRELATIONS) + sorted(CORRELATIONS_FAISCEAU)))
        encrassement = getattr(self.geo, 'fouling_resistance', 0.0)
        if not encrassement >= 0:
            raise ValueError("resistance d'encrassement %r negative" % (encrassement,))

    def _vider(self):
        """Remet les résultats à leur état initial : rien ne survit à un refus."""
        self.h_condensation = self.h_tubes = self.U_global = self.U_propre = 0.0
        self.UA = self.puissance = self.flux_massique = self.titre_moyen = 0.0
        self.regime = ''
        self.UA_requis = self.surface_requise = self.T_eau_sortie = None
        self.avertissements = []
        self.citations = []

    def titre_moyen_pondere(self):
        """Titre moyen sur le trajet (moyenne arithmétique, cf. ``calculer``)."""
        return 0.5 * (self.x_entree + self.x_sortie)

    def calculer(self):
        """Calcule h côté calandre, la conductance globale et la puissance à évacuer."""
        self._vider()
        self._verifier_entrees()
        try:
            return self._calculer()
        except Exception:
            self._vider()
            raise

    def _condensation_faisceau(self):
        """Autour du faisceau : film de Nusselt corrigé de l'écoulement du condensat."""
        p = SaturationProperties(self.fluide, self.P_cond)
        h1 = nusselt_tube_horizontal(p.k_l, p.rho_l, p.rho_v, p.mu_l, p.h_lv,
                                     self.geo.d_ext, self.delta_T)
        return {'h': h1 * CORRELATIONS_FAISCEAU[self.correlation](self.nb_tubes_colonne),
                'regime': 'film laminaire, vapeur au repos',
                'citations': [SOURCE_FAISCEAU]}

    def _calculer(self):
        geo = self.geo
        if getattr(geo, 'S_calendre', None) is None:
            geo.geometrie()
        self.flux_massique = self.debit_massique / geo.S_calendre
        self.titre_moyen = self.titre_moyen_pondere()

        args = dict(fluid=self.fluide, P=self.P_cond, G=self.flux_massique,
                    x=self.titre_moyen, d=geo.d_eq)
        if self.correlation in CORRELATIONS_FAISCEAU:
            res = self._condensation_faisceau()
        elif self.correlation == 'cavallini_2006':
            if self.delta_T is None:
                raise ValueError(
                    "Cavallini (2006) demande l'ecart de temperature a la paroi "
                    "(delta_T, en K) : sans lui, le regime de la correlation "
                    "n'est pas determine. Fournir delta_T, ou utiliser "
                    "correlation='shah_2009'.")
            res = CORRELATIONS[self.correlation](delta_T=self.delta_T, **args)
        else:
            res = CORRELATIONS[self.correlation](
                orientation=self.orientation, **args)

        self.h_condensation = res['h']
        self.regime = res.get('regime', '')
        self.citations.extend(res.get('citations', []))
        for ligne in res.get('hors_domaine', []):
            self.avertissements.append("hors domaine : " + ligne)

        if self.correlation in CORRELATIONS:
            self.avertissements.append(
                "%s decrit une condensation A L'INTERIEUR d'un tube ; elle est "
                "appliquee ici autour d'un faisceau avec d = d_eq : ordre de "
                "grandeur seulement. Pour une calandre, employer "
                "'faisceau_kern'" % self.correlation)

        if getattr(geo, 'h_tubes_intensifie', None) is None:
            geo.coefficient_tubes()
        self.h_tubes = geo.h_tubes_intensifie

        r = (1.0 / self.h_tubes
             + geo.epaisseur_tube / _conductivite_paroi(geo.materiau)
             + 1.0 / self.h_condensation)
        self.U_propre = 1.0 / r
        self.U_global = 1.0 / (r + getattr(geo, 'fouling_resistance', 0.0))
        self.UA = self.U_global * geo.A_echange

        h_lv = (float(PropsSI('H', 'P', self.P_cond, 'Q', 1, self.fluide))
                - float(PropsSI('H', 'P', self.P_cond, 'Q', 0, self.fluide)))
        self.puissance = (self.debit_massique * h_lv
                          * (self.x_entree - self.x_sortie))
        self._surface_requise()

        if self.flux_massique > G_SIGNAL:
            self.avertissements.append(
                "G = %.0f kg/(m2 s) > %.0f : la chute de pression n'est plus "
                "negligeable, le titre varie sur le faisceau et une moyenne "
                "unique est grossiere -- decouper en zones"
                % (self.flux_massique, G_SIGNAL))
        if self.correlation in CORRELATIONS:       # le faisceau ne depend pas du titre
            self.avertissements.append(
                "titre moyen %.2f pris comme moyenne arithmetique : exact pour un "
                "condenseur contre-courant ideal, approche sinon" % self.titre_moyen)
        return self

    def _surface_requise(self):
        """UA et surface nécessaires pour évacuer ``puissance`` vers l'eau des tubes.

        T_sat est constante côté calandre : la DTLM ne dépend pas de
        l'arrangement. Sans port côté tubes complet, les résultats restent None.
        """
        eau = getattr(self.geo, 'Tube_Inlet', None)
        if eau is None or not eau.F or eau.h is None or eau.P is None:
            return
        T_sat = float(PropsSI('T', 'P', self.P_cond, 'Q', 0, self.fluide))
        T_sortie = float(ThermoPropsSI('T', 'P', eau.P, 'H', eau.h + self.puissance / eau.F,
                                       eau.fluid))
        entree, sortie = T_sat - eau.T, T_sat - T_sortie
        if entree <= 0 or sortie <= 0:
            self.avertissements.append(
                "puissance impossible a evacuer, quelle que soit la surface : l'eau "
                "entre a %.1f degC et sortirait a %.1f degC, pour une condensation a "
                "%.1f degC" % (eau.T - 273.15, T_sortie - 273.15, T_sat - 273.15))
            return
        self.T_eau_sortie = T_sortie
        dtlm = (entree if abs(entree - sortie) < 1e-9 * entree
                else (entree - sortie) / math.log(entree / sortie))
        self.UA_requis = self.puissance / dtlm
        self.surface_requise = self.UA_requis / self.U_global
        if self.UA < self.UA_requis:
            self.avertissements.append(
                "surface insuffisante : UA = %.0f W/K pour %.0f W/K necessaires "
                "(%.2f m2 au lieu de %.2f)" % (self.UA, self.UA_requis,
                                               self.surface_requise, self.geo.A_echange))


def _conductivite_paroi(materiau):
    """Conductivité de paroi, reprise de la table du modèle de Kern."""
    from ThermodynamicCycles.HEX.ShellAndTubeDesignHEX import MATERIAUX
    return MATERIAUX[materiau]


