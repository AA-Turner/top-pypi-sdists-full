# -*- coding: utf-8 -*-
"""Température extérieure équivalente d'une face : rayonnement et ciel.

Une face extérieure n'échange pas qu'avec l'air : elle reçoit le soleil et
échange de l'infrarouge avec la voûte céleste. Réduire ces deux termes à une
**température d'air équivalente** permet de les traiter comme une convection,
ce que fait ``Building.enveloppe`` pour son réseau.

**Origine** : ces deux fonctions vivaient dans ``Building.enveloppe``. Rien
n'y est propre au bâtiment — c'est du rayonnement — et le terme de ciel est
l'équation même de :class:`HeatTransfer.ThermalNetwork.Radiation`
(Cengel & Ghajar 2015, éq. 13-37), réutilisée ici plutôt que réécrite.
"""
import math

import numpy as np
from scipy.constants import Stefan_Boltzmann as SIGMA

__all__ = ["temperature_ciel_C", "temperature_equivalente"]


def temperature_ciel_C(infrarouge_W_m2):
    """Température radiative du ciel, en °C : ``(L / sigma)^(1/4)``.

    ``infrarouge_W_m2`` est le rayonnement descendant mesuré (colonne
    ``ghi_infrared`` d'un fichier EPW).
    """
    L = np.asarray(infrarouge_W_m2, dtype=float)
    return (L / SIGMA) ** 0.25 - 273.15


def temperature_equivalente(t_ext_C, he_W_m2K, absorptance=0.0,
                            irradiance_W_m2=0.0, emissivite=0.0,
                            inclinaison_deg=90.0, t_ciel_C=None):
    """Température extérieure équivalente d'une face, en °C.

    ``T_eq = T_ext + (alpha I + eps*vue*sigma*(T_ciel^4 - T_ext^4)) / he``

    * ``absorptance`` : coefficient d'absorption solaire (0 = pas de solaire) ;
    * ``emissivite`` : émissivité infrarouge (0 = pas de ciel) ;
    * ``vue`` : facteur de forme vers le ciel, ``(1 + cos(inclinaison)) / 2``.

    Le terme de ciel est celui de ``Radiation`` (Cengel éq. 13-37) : même
    expression, donc mêmes valeurs, mais ramené à une température.
    """
    from HeatTransfer.ThermalNetwork import Radiation

    t_ext = np.asarray(t_ext_C, dtype=float)
    flux = absorptance * np.asarray(irradiance_W_m2, dtype=float)
    if emissivite:
        if t_ciel_C is None:
            raise ValueError(
                "emissivite non nulle : le rayonnement infrarouge du ciel est "
                "requis (colonne 'ghi_infrared' de la meteo)")
        # facteur de forme vers la voûte ; Radiation donne eps*sigma*A*(Ta^4-Tb^4)
        vue = (1 + math.cos(math.radians(inclinaison_deg))) / 2
        radiation = Radiation(emissivite, vue).heat_flow(
            np.asarray(t_ciel_C, dtype=float) + 273.15, t_ext + 273.15)[0]
        flux = flux + radiation
    return t_ext + flux / he_W_m2K
