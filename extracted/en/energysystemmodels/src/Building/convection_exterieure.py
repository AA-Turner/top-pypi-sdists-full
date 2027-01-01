# -*- coding: utf-8 -*-
"""Convection extérieure d'un bâtiment sur une année horaire : météo, pluie et
température de surface.

Option de ``BuildingRC.convection_exterieure`` ; sans elle, l'échange extérieur
reste le coefficient constant ``mur.he``. Les corrélations et leurs sources
sont dans :mod:`HeatTransfer.ExteriorConvection`. Surfaces mouillées :
Engineering Reference EnergyPlus 26.2, § 3.5.5 (p. 98).

NON REPRIS : l'étalement par EnergyPlus de chaque heure de pluie sur ses pas de
temps (ici l'heure du fichier météo, telle quelle).
"""
from dataclasses import dataclass

import numpy as np

from HeatTransfer.ExteriorConvection import (
    H_PLUIE_W_M2K, TERRAINS, h_doe2, h_naturelle, sous_le_vent,
    vitesse_locale)
from HeatTransfer.ThermalNetwork import ExteriorSurfaceConvection


def pluie_epw(donnees):
    """Heures de pluie d'un fichier EPW lu par ``pvlib`` : observation du
    temps présent valide (0) et pluie signalée par l'un des trois premiers
    chiffres du code (9 = rien). Règle constatée sur EnergyPlus 26.2 (Vienne :
    les 307 heures ainsi repérées sont toutes pluvieuses pour lui)."""
    observation = np.asarray(donnees['present_weather_observation'],
                             dtype=float)
    codes = [str(c).strip().strip("'\"").split('.')[0].rjust(9, '0')
             for c in donnees['present_weather_codes']]
    return np.array([float(o == 0 and any(x != '9' for x in c[:3]))
                     for o, c in zip(observation, codes)])


@dataclass
class ConvectionDOE2:
    """Météo et site de la convection extérieure, séries horaires.

    * ``vitesse_vent_m_s``, ``direction_vent_deg`` : à la station ;
    * ``pluie`` : fraction de l'heure où les surfaces sont mouillées [0 ; 1] ;
    * ``t_humide_C`` : température de bulbe humide (surfaces mouillées) ;
    * ``terrain`` : clé de :data:`TERRAINS` ;
    * ``h_rad_ext_W_m2K`` : échange infrarouge linéarisé avec l'air, ajouté
      au coefficient convectif (le ciel reste traité à part) ;
    * ``ponderation_pluie`` : traitement d'une heure PARTIELLEMENT pluvieuse
      (0 < ``pluie`` < 1), sans effet sur une fraction 0 ou 1 :

      - ``'duree'`` (défaut) : l'heure est coupée en deux, sèche puis mouillée,
        chaque partie avec son propre échange et sa durée (:meth:`regimes`) ;
      - ``'film'`` : calcul d'avant le 23/12/2026, un seul film moyen sur
        l'heure. Une face extérieure n'a pas de masse : 1 000 W/m²·K pondérés
        à 10 % font encore plus de 100 W/m²·K, et la face prend presque la
        température humide pendant TOUTE l'heure.

    VALIDATION (partielle)
    ----------------------
    Engineering Reference EnergyPlus 26.2 (``energyplus_26_2_eng_ref``),
    § 3.5.5 p. 98 : surface mouillée -> h = 1000 W/m²·K et température de
    bulbe humide, retrouvés exactement ; surface sèche -> DOE-2 (éq. 3.93-3.94,
    recalculées dans test/HeatTransfer/test_convection_exterieure_vent.py),
    identique à 1e-12. La pondération d'une heure partiellement pluvieuse
    est propre à ce module (EnergyPlus étale la pluie sur ses pas de temps,
    non repris). Aucun exemple chiffré publié de la combinaison n'est détenu.
    Tests : test/Building/test_convection_doe2_energyplus_3_5_5.py ;
    test/Reference/test_vb15_18_28_38_corrections.py (à durée de pluie égale,
    supplément annuel voisin, que la pluie soit groupée ou étalée).
    """

    vitesse_vent_m_s: object
    direction_vent_deg: object
    pluie: object
    t_humide_C: object
    terrain: str
    h_rad_ext_W_m2K: float
    ponderation_pluie: str = 'duree'

    def __post_init__(self):
        if self.ponderation_pluie not in ('duree', 'film'):
            raise ValueError("ponderation_pluie %r inconnue : 'duree' ou "
                             "'film'" % (self.ponderation_pluie,))
        if self.terrain not in TERRAINS:
            raise ValueError("terrain %r inconnu (%s)"
                             % (self.terrain, ", ".join(TERRAINS)))
        if not self.h_rad_ext_W_m2K >= 0:
            raise ValueError("h_rad_ext_W_m2K >= 0 attendu")
        for nom in ('vitesse_vent_m_s', 'direction_vent_deg', 'pluie',
                    't_humide_C'):
            serie = np.asarray(getattr(self, nom), dtype=float)
            if not np.isfinite(serie).all():
                raise ValueError("%s : valeur manquante" % nom)
            setattr(self, nom, serie)
        if len({len(self.vitesse_vent_m_s), len(self.direction_vent_deg),
                len(self.pluie), len(self.t_humide_C)}) != 1:
            raise ValueError("series de convection de longueurs differentes")
        if self.vitesse_vent_m_s.min() < 0 or self.vitesse_vent_m_s.max() > 99:
            raise ValueError("vitesse du vent hors de [0 ; 99] m/s "
                             "(999 = donnee manquante en EPW)")
        if self.pluie.min() < 0 or self.pluie.max() > 1:
            raise ValueError("pluie : fraction dans [0 ; 1]")

    @classmethod
    def depuis_epw(cls, donnees, terrain, h_rad_ext_W_m2K):
        """Séries tirées d'un fichier EPW lu par ``pvlib``."""
        from AHU.air_humide.air_humide import Air_T_wb

        humide = [Air_T_wb(T_db=float(t), RH=float(hr), P=float(p))
                  for t, hr, p in zip(donnees['temp_air'],
                                      donnees['relative_humidity'],
                                      donnees['atmospheric_pressure'])]
        return cls(donnees['wind_speed'], donnees['wind_direction'],
                   pluie_epw(donnees), humide, terrain, h_rad_ext_W_m2K)

    def echange(self, h, t_air_C, t_surface_C, vitesse_m_s, rugosite,
                azimut_deg, inclinaison_deg, pluie=None):
        """``(h_conv, t_air_equivalente)`` à l'heure ``h`` : la part sèche
        échange avec l'air, la part mouillée avec la température humide.

        La part sèche passe par
        :class:`HeatTransfer.ThermalNetwork.ExteriorSurfaceConvection`, seul
        endroit où la corrélation DOE-2 est écrite. La pluie, propre à ce
        module, reste ici.

        ``pluie`` : fraction mouillée ; par défaut celle de l'heure. Avec une
        fraction intermédiaire, le couple donne le flux moyen à ``t_surface_C``
        IMPOSÉE, pas celui d'une face dont la température suit l'échange :
        découper alors l'heure (:meth:`regimes`).
        """
        element = ExteriorSurfaceConvection(
            area=1.0, wind_speed=vitesse_m_s, roughness=rugosite,
            tilt_deg=inclinaison_deg,
            leeward=sous_le_vent(self.direction_vent_deg[h], azimut_deg,
                                 inclinaison_deg))
        sec = element.h_W_m2K(t_surface_C, t_air_C)
        mouille = self.pluie[h] if pluie is None else pluie
        g_sec = (1.0 - mouille) * sec
        g_mouille = mouille * H_PLUIE_W_M2K
        total = g_sec + g_mouille
        if total <= 0:
            return 0.0, t_air_C
        return total, (g_sec * t_air_C
                       + g_mouille * self.t_humide_C[h]) / total

    def regimes(self, h):
        """Découpage de l'heure ``h`` : liste de ``(part de l'heure, fraction
        mouillée)``, à passer à :meth:`echange` (``pluie=``).

        Heure toute sèche, toute mouillée ou ``ponderation_pluie='film'`` : une
        seule partie. Sinon, la partie sèche puis la partie mouillée.
        """
        mouille = float(self.pluie[h])
        if self.ponderation_pluie == 'film' or mouille in (0.0, 1.0):
            return [(1.0, mouille)]
        return [(1.0 - mouille, 0.0), (mouille, 1.0)]
