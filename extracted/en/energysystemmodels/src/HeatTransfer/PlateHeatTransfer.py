# -*- coding: utf-8 -*-
"""Convection naturelle sur une plaque plane, verticale ou horizontale.

SOURCE
------
Cengel & Ghajar, *Heat and Mass Transfer: Fundamentals and Applications*,
5e ed. SI (2015), **ch. 9 -- Natural Convection** :

* **Table 9-1, p. 542** -- correlations du Nusselt moyen ;
* **eq. 9-17** -- Ra = g.beta.(Ts - Tinf).Lc^3 / nu^2 . Pr ;
* **eq. 9-21** -- plaque verticale, Churchill & Chu (1975), valable sur
  **tout** le domaine de Ra ;
* **eq. 9-22** -- plaque horizontale, face chaude vers le **haut**,
  10^4 <= Ra <= 10^7 ;
* **eq. 9-24** -- plaque horizontale, face chaude vers le **bas**,
  10^5 <= Ra <= 10^11 ;
* **eq. 9-29** -- longueur caracteristique horizontale Lc = As/p ;
* **exemple 9-2, p. 546-547** -- cas resolu de reference (plaque 0,6 x 0,6 m
  a 90 degC dans une piece a 30 degC, les trois orientations), reproduit par
  `test/HeatTransfer/test_convection_naturelle_cengel.py`.

DEUX CORRELATIONS COEXISTENT -- ET C'EST VOULU
-----------------------------------------------
`correlation='legacy'` (**defaut**) conserve exactement le comportement
historique du module. `correlation='cengel'` applique la source ci-dessus.

L'ecart n'est pas cosmetique : il est mesure, chiffre et verrouille par des
tests. La regle du depot est d'ecrire l'ecart connu plutot que de le masquer,
et de ne pas changer un defaut sous les pieds de l'appelant.

CE QUE `legacy` FAIT ET QUE LA SOURCE NE DIT PAS
-------------------------------------------------
1. **Plaque verticale, Ra < 1e9** : `legacy` eleve au **carre** la forme
   laminaire en `0,68 + 0,67 Ra^(1/4)/[...]^(4/9)`. Aucune correlation de la
   Table 9-1 n'a cette forme : l'elevation au carre appartient a l'eq. 9-21
   (0,825 + 0,387 Ra^(1/6)/[...]^(8/27)), pas a la forme laminaire.
2. **Plaque horizontale face vers le bas, Ra >= 1e7** : `legacy` bascule sur
   le coefficient **0,54**, qui est celui de la face vers le **haut**
   (eq. 9-22). L'eq. 9-24 couvre 10^5 a 10^11 avec 0,27 : il n'y a pas de
   bascule a operer.
3. **Plaque horizontale face vers le haut** : `legacy` divise le Grashof par
   `mu**2` au lieu de `nu**2`, et calcule `Pr = mu.Cp.rho/k` au lieu de
   `mu.Cp/k`.
4. **Ra <= 1e4 (face vers le bas)** : `legacy` retombe silencieusement sur
   `Nu = 1`. L'invariant n. 2 du depot interdit ce type de repli ;
   `correlation='cengel'` leve `OutOfRangeError`.

UN ERRATUM DE L'EXEMPLAIRE DETENU
----------------------------------
La Table 9-1 imprime, pour la plaque **horizontale**, << Nu = 0,59 Ra^(1/4) >>
(eq. 9-22) et << Nu = 0,1 Ra^(1/3) >> (eq. 9-23) -- soit une recopie de la
ligne *plaque verticale* (eq. 9-19/9-20). L'ouvrage se dement lui-meme :
l'exemple 9-2(b) p.547 resout cette configuration avec **0,54**. C'est la
table qui est fautive.

Consequence directe : l'eq. **9-23** (Ra >= 1e7, face vers le haut) n'est
**confirmee par rien** dans l'exemplaire detenu -- ni par la table, suspecte,
ni par un exemple resolu. `correlation='cengel'` **leve** plutot que de citer
un coefficient qu'aucune source detenue ne porte.
"""
import pandas as pd

from ThermodynamicCycles.References import cite

#: Citation de la table des correlations.
CITATION_TABLE = cite('cengel_2015', chapter=9, table='9-1', page=542)
#: Citation du cas resolu servant de reference aux tests.
CITATION_EXEMPLE = cite('cengel_2015', chapter=9, section='Exemple 9-2',
                        page='546-547')

#: Domaines de validite, Table 9-1 p.542. L'eq. 9-21 (verticale) n'en a pas :
#: la table la donne pour << entire range >>.
RA_MIN_HORIZ_HAUT = 1.0e4       # eq. 9-22
#: Borne haute de l'eq. 9-22. La Table 9-1 annonce 1e7 -- mais l'exemple 9-2(b)
#: p.547 de la MEME source applique l'eq. 9-22 a Ra = 1,195e7. Le module retient
#: donc le plus grand Ra auquel la source est OBSERVEE l'appliquer, arrondi a
#: 1,2e7 : ni moins (cela rejetterait le cas resolu de l'ouvrage), ni une borne
#: inventee. Au-dela, plus rien n'est citable (cf. l'erratum, eq. 9-23).
RA_MAX_HORIZ_HAUT = 1.2e7
RA_MIN_HORIZ_BAS = 1.0e5        # eq. 9-24
RA_MAX_HORIZ_BAS = 1.0e11       # eq. 9-24

#: Coefficients CITES. 0,54 vient de l'exemple 9-2(b) p.547, pas de la table.
C_HORIZ_HAUT = 0.54             # eq. 9-22
C_HORIZ_BAS = 0.27              # eq. 9-24

CORRELATIONS = ('legacy', 'cengel')


class OutOfRangeError(ValueError):
    """Le Rayleigh sort du domaine de validite de la correlation citee.

    Invariant n. 2 du depot : un cas non couvert leve, il ne retombe pas
    silencieusement sur une approximation.
    """


def nu_plaque_verticale(Ra, Pr):
    """Nusselt moyen, plaque verticale isotherme -- Cengel eq. 9-21 p.542.

    Churchill & Chu (1975), valable sur **tout** le domaine de Rayleigh.
    """
    return (0.825 + (0.387 * Ra ** (1.0 / 6.0))
            / (1.0 + (0.492 / Pr) ** (9.0 / 16.0)) ** (8.0 / 27.0)) ** 2


def nu_plaque_horizontale_haut(Ra):
    """Nusselt moyen, face chaude vers le haut -- Cengel eq. 9-22.

    Coefficient 0,54 pris a l'**exemple 9-2(b) p.547**, et non a la Table 9-1
    qui imprime 0,59 pour cette ligne (voir l'erratum en tete de module).

    Leve au-dela de Ra = 1,2e7 (cf. `RA_MAX_HORIZ_HAUT`) : l'eq. 9-23 qui
    couvrirait ce domaine est imprimee << 0,1 Ra^(1/3) >>, valeur identique a
    celle de la plaque verticale (eq. 9-20) et qu'aucun exemple resolu ne
    confirme.
    """
    if not (RA_MIN_HORIZ_HAUT <= Ra <= RA_MAX_HORIZ_HAUT):
        raise OutOfRangeError(
            "Ra = %.3e hors du domaine de l'eq. 9-22 (%.3g a %.3g). "
            "Au-dela, l'eq. 9-23 de la Table 9-1 est suspectee fautive dans "
            "l'exemplaire detenu (elle recopie l'eq. 9-20 de la plaque "
            "verticale) et aucun exemple resolu ne la confirme : aucune "
            "valeur ne peut en etre citee. Utiliser correlation='legacy' en "
            "connaissance de cause, ou acquerir une autre source."
            % (Ra, RA_MIN_HORIZ_HAUT, RA_MAX_HORIZ_HAUT))
    return C_HORIZ_HAUT * Ra ** 0.25


def nu_plaque_horizontale_bas(Ra):
    """Nusselt moyen, face chaude vers le bas -- Cengel eq. 9-24, 1e5 a 1e11."""
    if not (RA_MIN_HORIZ_BAS <= Ra <= RA_MAX_HORIZ_BAS):
        raise OutOfRangeError(
            "Ra = %.3e hors du domaine de l'eq. 9-24 (%.3g a %.3g)."
            % (Ra, RA_MIN_HORIZ_BAS, RA_MAX_HORIZ_BAS))
    return C_HORIZ_BAS * Ra ** 0.25


class Object:
    """Déperdition d'une plaque plane isotherme, verticale ou horizontale : convection naturelle et
    rayonnement vers l'ambiance. ``correlation='legacy'`` (défaut) garde le calcul historique ;
    ``correlation='cengel'`` applique la Table 9-1 de la source (en-tête du module).

    VALIDATION de ``correlation='cengel'`` (test/HeatTransfer/test_convection_naturelle_cengel.py)
    Y. A. Çengel et A. J. Ghajar, Heat and Mass Transfer, 5e éd. SI, McGraw-Hill, 2015, Example 9-2
    p. 546-547 (``cengel_2015``) : plaque de 0,6 m × 0,6 m à 90 °C dans de l'air à 30 °C, propriétés de
    l'air du livre à 60 °C. Valeurs publiées retrouvées par la classe :
    * verticale : Ra 7,649e8, Nu 113,3, h 5,302 W/m2.K, 115 W ;
    * horizontale, face chaude vers le haut : Ra 1,195e7, Nu 31,75, h 5,944 W/m2.K, 128 W ;
    * horizontale, face chaude vers le bas : Nu 15,87, h 2,971 W/m2.K, 64,2 W ;
    * rayonnement d'une plaque noire (discussion p. 547) : 182 W.
    Tolérances du test : 1e-3 sur Ra, 2e-3 sur Nu et h, 5e-3 sur les puissances.
    ÉCART CONNU DU DÉFAUT ``'legacy'``, chiffré et verrouillé par le même test sur ce cas : 65,8 fois la
    source pour la plaque verticale (Ra < 1e9), 1,94 fois pour la face vers le bas, 1,004 fois pour la
    face vers le haut (coïncidence). Le défaut n'est pas modifié (décision d'API).
    """
    INTERFACE = {'titre': 'Déperdition d’une plaque (convection naturelle et rayonnement)', 'entrees': [], 'sorties': [], 'constructeur': {'orientation': 'vertical', 'Tp': 60.0, 'Ta': 20.0, 'W': 1.0, 'H': 1.0}, 'parametres': [{'k': 'Tp', 'l': 'Température de la plaque', 'u': '°C', 'defaut': None}, {'k': 'Ta', 'l': 'Température ambiante', 'u': '°C', 'defaut': None}, {'k': 'W', 'l': 'Largeur', 'u': 'm', 'defaut': None}, {'k': 'L', 'l': 'Longueur (plaque horizontale)', 'u': 'm', 'defaut': None}, {'k': 'H', 'l': 'Hauteur (plaque verticale)', 'u': 'm', 'defaut': None}, {'k': 'e', 'l': 'Émissivité', 'u': '', 'defaut': 0.85}], 'choix': [{'k': 'orientation', 'l': 'Orientation', 'options': ['vertical', 'horizontal_up', 'horizontal_down'], 'defaut': None}, {'k': 'correlation', 'l': 'Corrélation', 'options': ['legacy', 'cengel'], 'defaut': 'legacy'}], 'resultats': [{'k': 'q_total', 'l': 'Flux perdu (convection + rayonnement)', 'u': 'W'}, {'k': 'h', 'l': 'Coefficient de convection (Cengel)', 'u': 'W/(m²·K)'}, {'k': 'Nu', 'l': 'Nombre de Nusselt (Cengel)', 'u': ''}, {'k': 'Ra', 'l': 'Nombre de Rayleigh (Cengel)', 'u': ''}, {'k': 'Lc', 'l': 'Longueur caractéristique (Cengel)', 'u': 'm'}]}

    def __init__(self, orientation, Tp, Ta, W=None, L=None, H=None, Cp=1007, beta=0.0034, k=0.0261, mu=0.0000185, rhoref=1.201, e=0.85,
                 correlation='legacy'):
        self.orientation = orientation
        self.Tp = Tp
        self.Ta = Ta
        self.W = W
        self.L = L
        self.H = H
        self.Cp = Cp
        self.beta = beta
        self.k = k
        self.mu = mu
        self.rhoref = rhoref
        self.e = e
        if correlation not in CORRELATIONS:
            raise ValueError(
                "correlation=%r inconnue ; attendu l'un de %s"
                % (correlation, CORRELATIONS))
        self.correlation = correlation
        self.g = 9.81  # Acceleration due to gravity (m/s^2)
        self.sigma = 5.67e-8  # Stefan-Boltzmann constant (W/m^2-K^4)
        self.df = None
        #: Renseignes par `calculate()` : ce que la correlation a reellement vu.
        self.Ra = None
        self.Nu = None
        self.h = None
        self.Lc = None
        self.citation = CITATION_TABLE

    # -- utilitaires communs -------------------------------------------------

    def _longueur_caracteristique(self):
        """Lc : la hauteur pour une plaque verticale, As/p a l'horizontale.

        Cengel eq. 9-29 p.544 pour le cas horizontal.
        """
        if self.orientation == 'vertical':
            if self.H is None:
                raise ValueError(
                    "Height (H) must be provided for vertical plate heat "
                    "transfer calculation.")
            return self.H
        return (self.W * self.L) / (2 * self.W + 2 * self.L)

    def _surface(self):
        return self.W * self.H if self.orientation == 'vertical' \
            else self.W * self.L

    def _rayonnement(self, surface):
        return (self.sigma * surface * self.e
                * ((self.Tp + 273.15) ** 4 - (self.Ta + 273.15) ** 4))

    # -- voie citee ----------------------------------------------------------

    def _calcul_cengel(self):
        """Cengel ch.9 : Ra par l'eq. 9-17, Nu par la Table 9-1."""
        nu = self.mu / self.rhoref                 # viscosite cinematique
        alpha = self.k / (self.rhoref * self.Cp)   # diffusivite thermique
        Pr = nu / alpha                            # = mu.Cp/k
        Lc = self._longueur_caracteristique()
        Ra = (self.g * self.beta * (self.Tp - self.Ta) * Lc ** 3
              / nu ** 2) * Pr                      # eq. 9-17

        if self.orientation == 'vertical':
            Nu = nu_plaque_verticale(Ra, Pr)
        elif self.orientation == 'horizontal_up':
            Nu = nu_plaque_horizontale_haut(Ra)
        else:
            Nu = nu_plaque_horizontale_bas(Ra)

        h = Nu * self.k / Lc
        surface = self._surface()
        self.Lc, self.Ra, self.Nu, self.h = Lc, Ra, Nu, h
        return h * surface * (self.Tp - self.Ta) + self._rayonnement(surface)

    # -- API -----------------------------------------------------------------

    def calculate(self):
        if self.orientation not in ('horizontal_down', 'horizontal_up',
                                    'vertical'):
            raise ValueError("Invalid orientation. Choose from 'horizontal_down', 'horizontal_up', or 'vertical'.")

        if self.correlation == 'cengel':
            q_total = self._calcul_cengel()
        elif self.orientation == 'horizontal_down':
            q_total = self._horizontal_plate_facing_down_heat_transfer()
        elif self.orientation == 'horizontal_up':
            q_total = self._horizontal_plate_facing_up_heat_transfer()
        else:
            q_total = self._vertical_plate_heat_transfer()

        self.q_total = q_total
        self.df = pd.DataFrame({'PlateHeatTransfer': [
                self.orientation, round(self.Tp, 1), round(self.Ta, 1),
                round(self.Tp - self.Ta, 1), round(q_total, 2),
                self.correlation]},
                index=['Orientation', 'Tp (C)', 'Ta (C)', 'dT (C)',
                'q_total (W)', 'Correlation'])
        return q_total

    # -- voie historique, inchangee -----------------------------------------

    def _horizontal_plate_facing_down_heat_transfer(self):
        # Calculated Parameters
        Tf = (self.Tp + self.Ta) / 2  # Film temperature (°C)
        v = self.mu / self.rhoref  # Kinematic viscosity (m^2/s) at reference density
        rho = self.rhoref * (1 - self.beta * (Tf - 20))  # Density at film temperature (kg/m^3)
        a = self.k / (rho * self.Cp)  # Thermal diffusivity (m^2/s)

        # Dimensionless Numbers
        Pr = v / a  # Prandtl number
        Gr = self.g * self.beta * (self.Tp - self.Ta) * ((self.W * self.L) / (2 * self.W + 2 * self.L))**3 / v**2  # Grashof number
        Ra = Gr * Pr  # Rayleigh number

        # Nusselt Number for horizontal plate facing down
        # ECART DOCUMENTE (it. 56) : 0,54 est le coefficient de la face vers le
        # HAUT (Cengel eq. 9-22) ; l'eq. 9-24 couvre 1e5-1e11 avec 0,27, sans
        # bascule. Et `else 1` est un repli silencieux. Conserve tel quel :
        # voir correlation='cengel'.
        Nu = 0.27 * Ra**0.25 if Ra > 1e4 and Ra < 1e7 else (0.54 * Ra**0.25 if Ra >= 1e7 else 1)

        # Heat Transfer Coefficient
        h = Nu * self.k / ((self.W * self.L) / (2 * self.W + 2 * self.L))

        # Convective Heat Transfer
        q_conv = h * self.W * self.L * (self.Tp - self.Ta)

        # Radiative Heat Transfer
        q_rad = self.sigma * self.W * self.L * self.e * ((self.Tp + 273.15)**4 - (self.Ta + 273.15)**4)

        # Total Heat Transfer
        q_total = q_conv + q_rad

        return q_total

    def _horizontal_plate_facing_up_heat_transfer(self):
        # Film temperature
        Tf = (self.Tp + self.Ta) / 2.0

        # Fluid properties at film temperature
        # ECART DOCUMENTE (it. 56) : Pr = mu.Cp.rho/k au lieu de mu.Cp/k.
        Pr = self.mu / (self.k / (self.Cp * self.rhoref))  # Prandtl number
        rho = self.rhoref * (1 - self.beta * (Tf - 20))  # Density at Tf

        # Grashof number calculation
        # ECART DOCUMENTE (it. 56) : division par mu**2 et non nu**2.
        Gr = self.g * self.beta * (self.Tp - self.Ta) * ((self.W * self.L) / (2 * self.W + 2 * self.L))**3 / self.mu**2

        # Rayleigh number
        Ra = Gr * Pr

        # Nusselt number calculation based on Ra
        Nu = 0.15 * (Ra**0.33)

        # Average heat transfer coefficient
        h = Nu * self.k / ((self.W * self.L) / (2 * self.W + 2 * self.L))

        # Convective heat transfer
        q_conv = h * self.W * self.L * (self.Tp - self.Ta)

        # Radiative heat transfer
        q_rad = self.sigma * self.W * self.L * self.e * ((self.Tp + 273.15)**4 - (self.Ta + 273.15)**4)

        # Total heat transfer
        q_total = q_conv + q_rad

        return q_total

    def _vertical_plate_heat_transfer(self):
        if self.H is None:
            raise ValueError("Height (H) must be provided for vertical plate heat transfer calculation.")

        # Film temperature
        Tf = (self.Tp + self.Ta) / 2
        # Fluid properties at film temperature
        v = self.mu / self.rhoref  # Kinematic viscosity
        alpha = self.k / (self.rhoref * self.Cp)  # Thermal diffusivity
        Pr = v / alpha  # Prandtl number

        # Density at film temperature
        rho = self.rhoref * (1 - self.beta * (Tf - 20))

        # Grashof number calculation
        Gr = self.g * self.beta * (self.Tp - self.Ta) * self.H**3 / v**2

        # Rayleigh number
        Ra = Gr * Pr

        # Nusselt number calculation
        # ECART DOCUMENTE (it. 56) : la branche Ra < 1e9 eleve au CARRE une
        # forme laminaire qui ne l'est pas dans la litterature ; l'elevation au
        # carre appartient a l'eq. 9-21, l'autre forme. Conserve tel quel.
        if Ra < 1e9:
            Nu = (0.68 + (0.67 * Ra ** (1 / 4)) / (1 + (0.492 / Pr) ** (9 / 16)) ** (4 / 9)) ** 2
        else:
            Nu = (0.825 + (0.387 * Ra ** (1 / 6)) / ((1 + (0.492 / Pr) ** (9 / 16)) ** (8 / 27))) ** 2

        # Average heat transfer coefficient
        h = Nu * self.k / self.H

        # Convective heat transfer
        q_conv = h * self.W * self.H * (self.Tp - self.Ta)

        # Radiative heat transfer
        q_rad = self.sigma * self.W * self.H * self.e * ((self.Tp + 273.15)**4 - (self.Ta + 273.15)**4)

        # Total heat transfer
        q_total = q_conv + q_rad

        return q_total
