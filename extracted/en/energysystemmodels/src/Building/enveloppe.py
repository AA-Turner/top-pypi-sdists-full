# -*- coding: utf-8 -*-
r"""Enveloppe orientée de :class:`Building.BuildingRC.BuildingRC`.

Ce module ne contient **pas** un second modèle de bâtiment : il décrit les
éléments d'enveloppe de ``BuildingRC`` et assemble son réseau RC quand des
parois, des masses internes ou des fenêtres orientées sont déclarées.

Les couches d'une paroi sont celles de
:class:`HeatTransfer.CompositeWall.Object` (ordre : de l'extérieur vers
l'intérieur) ; l'ensoleillement vient de
:meth:`PV.ProductionElectriquePV.SolarSystem.calculer_irradiance`.

Réseau d'une zone ::

    T_eq,i -- he.A -- (face ext.) -- couches RC -- (face int. s) -- hc.A -- air
                                                        |
                                                      hr.A -- (nœud radiant)

* les nœuds entre parenthèses n'ont **pas de capacité** : ils sont éliminés
  algébriquement, sans état supplémentaire ;
* le nœud radiant représente l'échange entre surfaces : le flux net entre deux
  faces est proportionnel à :math:`h_r A_i A_j / \sum A` ;
* ``T_eq`` (température extérieure équivalente) d'une face exposée :

  .. math::

     T_{eq} = T_{ext} + \frac{\alpha I + \varepsilon F_{ciel}\,
     \sigma (T_{ciel}^4 - T_{ext}^4)}{h_e}, \quad
     F_{ciel} = \frac{1 + \cos\beta}{2}

  :math:`T_{ciel} = (L/\sigma)^{1/4}`, ``L`` étant le rayonnement infrarouge
  horizontal du fichier météo. Le sol vu par la face est pris à ``T_ext``.

RÉSERVES : un seul nœud d'air ; coefficients d'échange constants ; échanges
radiatifs linéarisés ; le rayonnement transmis par les vitrages et la part
radiative des apports sont répartis sur les faces opaques au prorata des
surfaces.
"""
import math
from dataclasses import dataclass

import numpy as np
from scipy.constants import Stefan_Boltzmann as SIGMA

from HeatTransfer.ExteriorTemperature import (
    temperature_ciel_C as _temperature_ciel_C,
    temperature_equivalente as _temperature_equivalente)
from HeatTransfer.TransientNetwork import ReseauTransitoire

#: Constante de temps visée pour une tranche de couche, en secondes : une
#: couche de résistance R et de capacité C est découpée en
#: ``ceil(sqrt(R C / TAU))`` tranches. Choix de DISCRÉTISATION (convergence
#: vérifiée par les tests), pas une donnée physique.
TAU_TRANCHE_S = 1800.0

DISCRETISATIONS = ('couches', '3r2c')


@dataclass
class ParoiOrientee:
    """Paroi extérieure (mur, toiture) exposée à une orientation.

    * ``mur`` : :class:`HeatTransfer.CompositeWall.Object`. ``A`` est la
      surface opaque, ``he`` l'échange extérieur (convection + rayonnement vers
      l'environnement à la température de l'air), ``hi`` l'échange intérieur
      **convectif** (le rayonnement entre faces est porté par la zone,
      ``h_rad_int_W_m2K``). Chaque couche massive porte sa
      ``capacite_volumique`` ;
    * ``azimut_deg`` (nord 0, est 90, sud 180, ouest 270),
      ``inclinaison_deg`` (0 toiture plate, 90 mur) ;
    * ``absorptance`` solaire et ``emissivite`` infrarouge de la face
      extérieure (0 : pas de rayonnement vers le ciel) ;
    * ``discretisation`` : ``'couches'`` (tranches de chaque couche) ou
      ``'3r2c'`` (:meth:`CompositeWall.Object.reduire_3r2c`) ;
    * ``temperature_imposee_C`` : la face exterieure voit cette temperature
      fixe au lieu de l'exterieur (plancher sur terre-plein, local voisin) ;
    * ``part_solaire`` : part du rayonnement TRANSMIS par les vitrages que
      recoit la face interieure (voir ``MasseInterne.part_solaire``).

    VALIDATION
    ----------
    Face extérieure (absorptance, ``he``, inclinaison) assemblée comme dans
    ``BuildingRC`` (température équivalente) contre ASHRAE Handbook
    Fundamentals (SI) 2021, ch. 18 (``ashrae_fundamentals_2021``), exemple de
    charge de refroidissement partie 2 p. 18.48-18.49 : mur vertical foncé,
    α/ho = 0,053, 33,3 °C et 617 W/m² -> 66,0 °C retrouvé ; 16 heures de la
    Table 29B p. 18.50 à 0,1 °C. Le flux solaire sur la face (pvlib) et le
    terme de ciel ne sont pas couverts par cet exemple. Test :
    test/Building/test_paroi_orientee_ashrae_2021_ch18_solair.py ; la paroi
    sert aussi aux cas BESTEST de ``BuildingRC``. Pas de scène dédiée.
    """

    mur: object
    azimut_deg: float
    inclinaison_deg: float
    absorptance: float
    emissivite: float = 0.0
    discretisation: str = 'couches'
    temperature_imposee_C: float = None
    part_solaire: float = None
    #: La face interieure est le plancher : elle recoit le faisceau direct
    #: quand la zone declare ``absorptance_solaire_interieure``.
    plancher: bool = False
    #: Rugosite et hauteur du centre de la face exterieure : requises par
    #: ``BuildingRC.convection_exterieure`` (``Building.convection_exterieure``).
    rugosite: str = None
    hauteur_centre_m: float = None

    def __post_init__(self):
        if self.temperature_imposee_C is not None and (self.absorptance
                                                       or self.emissivite):
            raise ValueError("temperature imposee : ni soleil ni ciel sur "
                             "cette face (absorptance et emissivite a 0)")
        if not 0 <= self.azimut_deg < 360:
            raise ValueError("azimut hors de [0 ; 360[ : %r" % self.azimut_deg)
        if not 0 <= self.inclinaison_deg <= 180:
            raise ValueError("inclinaison hors de [0 ; 180] : %r"
                             % self.inclinaison_deg)
        if not (0 <= self.absorptance <= 1 and 0 <= self.emissivite <= 1):
            raise ValueError("absorptance et emissivite dans [0 ; 1]")
        _verifier_mur(self.mur, self.discretisation)


@dataclass
class MasseInterne:
    """Paroi intérieure : cloison, plancher ou plafond intermédiaire.

    ``mur`` est un :class:`HeatTransfer.CompositeWall.Object` dont ``A`` est la
    surface exposée.

    * ``deux_faces=True`` : les DEUX faces donnent dans la zone (``hi`` côté
      intérieur des couches, ``he`` côté extérieur des couches) ;
    * ``deux_faces=False`` : seule la face intérieure donne dans la zone,
      l'arrière est **adiabatique** (paroi mitoyenne avec un local à la même
      température et de composition symétrique : en donner la moitié).

    VALIDATION
    ----------
    Çengel & Ghajar, *Heat and Mass Transfer* 5e éd. (2015), Example 4-4
    p. 257-258 (``cengel_2015``) : plaque de laiton de 4 cm chauffée sur ses
    deux faces (h = 120 W/m²·K, 20 -> 500 °C, 7 min), surface 282 °C (abaques
    de Heisler) ; solution à un terme recalculée 279,6 °C. ``deux_faces`` +
    ``chaine_rc`` + ``ReseauRC`` : 279,78 °C en 7 tranches (tau_s = 1 s) ;
    280,6 °C avec la tranche par défaut (une capacité) intégrée finement.
    Avec ``avancer(fraction_tau=0.1)``, le pas d'Euler explicite ajoute
    +8 K sur la seule capacité (288,8 °C) : écart d'intégration, déclaré.
    Test : test/Building/test_masse_interne_cengel_4_4.py ; pas de scène.
    """

    mur: object
    deux_faces: bool = True
    discretisation: str = 'couches'
    #: Part du rayonnement transmis recue par cet element (ses faces se la
    #: partagent). Si UN element en donne une, la repartition au prorata des
    #: surfaces est remplacee par ces parts ; leur somme ne depasse pas 1 et
    #: le complement RESSORT par les vitrages.
    part_solaire: float = None
    #: La face du cote interieur des couches (``mur.hi``) est le plancher ;
    #: avec ``deux_faces``, l'autre face est un plafond ordinaire.
    plancher: bool = False

    def __post_init__(self):
        _verifier_mur(self.mur, self.discretisation)
        if not self.deux_faces and self.discretisation == '3r2c':
            raise ValueError("3r2c : ajuste entre deux faces ; face unique "
                             "adiabatique, utiliser 'couches'")


def _verifier_mur(mur, discretisation):
    if discretisation not in DISCRETISATIONS:
        raise ValueError("discretisation %r inconnue (%s)"
                         % (discretisation, ", ".join(DISCRETISATIONS)))
    if not (mur.A > 0 and mur.he > 0 and mur.hi > 0):
        raise ValueError("paroi : A, he et hi strictement positifs")
    if not mur.layers:
        raise ValueError("paroi sans couche")


def chaine_rc(element, tau_s=TAU_TRANCHE_S):
    """``(resistances, capacites)`` par m², de la face extérieure à la face
    intérieure des couches, films exclus : ``len(resistances) ==
    len(capacites) + 1``, la capacité ``i`` étant entre les résistances
    ``i`` et ``i + 1``."""
    mur = element.mur
    if element.discretisation == '3r2c':
        p = mur.reduire_3r2c()
        r1 = p['R1_m2K_W'] - 1.0 / mur.he
        r5 = p['R5_m2K_W'] - 1.0 / mur.hi
        if r1 < 0 or r5 < 0:
            raise ValueError(
                "3r2c : une resistance de bord ajustee est inferieure au film "
                "(R1 - 1/he = %.4g, R5 - 1/hi = %.4g m2.K/W) : utiliser "
                "discretisation='couches'" % (r1, r5))
        return [r1, p['R3_m2K_W'], r5], [p['C2_J_m2K'], p['C4_J_m2K']]
    resistances, capacites = [0.0], []
    for r, c in mur._couches_dynamiques():
        if c == 0:
            resistances[-1] += r
            continue
        n = max(1, int(math.ceil(math.sqrt(r * c / tau_s))))
        for _ in range(n):
            resistances[-1] += r / (2 * n)
            capacites.append(c / n)
            resistances.append(r / (2 * n))
    return resistances, capacites


def temperature_ciel_C(infrarouge_W_m2):
    """Température radiative du ciel — voir
    :func:`HeatTransfer.ExteriorTemperature.temperature_ciel_C`."""
    return _temperature_ciel_C(infrarouge_W_m2)


def temperature_equivalente(*args, **kwargs):
    """Température extérieure équivalente — voir
    :func:`HeatTransfer.ExteriorTemperature.temperature_equivalente`.

    Conservée ici pour les appelants existants : le calcul est dans
    ``HeatTransfer``, ce n'est plus qu'un renvoi.
    """
    return _temperature_equivalente(*args, **kwargs)


class ReseauRC(ReseauTransitoire):
    """Ancien nom du réseau transitoire, désormais dans ``HeatTransfer``.

    Le calcul a été déplacé dans :class:`HeatTransfer.TransientNetwork.ReseauTransitoire`
    (même algèbre, mêmes méthodes) : un réseau de conductances à capacités n'a
    rien de spécifique au bâtiment. Cette classe n'ajoute rien — elle conserve
    le nom et le chemin d'import utilisés par ``enveloppe`` et ses appelants.
    """

