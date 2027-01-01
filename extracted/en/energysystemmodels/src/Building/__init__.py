# -*- coding: utf-8 -*-
"""Thermique du bâtiment : UN modèle de simulation thermique dynamique.

* ``Building.BuildingRC.BuildingRC`` : LE modèle. RC à deux capacités (air +
  mur massif), sol, enveloppe légère sur le réseau ``HeatTransfer.ThermalNetwork``
  (``UA`` ou chaîne de parois), renouvellement d'air, apports internes,
  soufflage de CTA avec thermostat ; besoin en régime établi et simulation
  dynamique à sous-pas automatiques. ``Building.BuildingRC.Object`` en est
  l'ancienne API à attributs, conservée au bit près ;
* :class:`ResistanceElectrique`, :class:`RadiateurEauChaude`
  (:mod:`Building.emetteur`) : terminaux de chauffage, dont la puissance est
  transmise au modèle par ``puissance_chauffage_W`` (nœud 997 → nœud 995) ;
* :class:`TemperatureExterieure` (:mod:`Building.meteo`) : année horaire
  synthétique calée sur Tmin/Tmax et DJU — une entrée du modèle, pas un
  modèle.

Ancien chemin conservé : ``AHU.Building.BuildingRC`` (alias). Supprimés le
2026-11-29 : ``ThermodynamicCycles.Building.volume`` (``VolumeBatiment``) et
``ThermodynamicCycles.Building.meteo`` (devenu ``Building.meteo``).
"""

# La classe ``BuildingRC`` n'est PAS exportee ici : ``Building.BuildingRC``
# doit rester le sous-module (sinon ``import Building.BuildingRC as m`` et
# ``mock.patch("Building.BuildingRC.x")`` tomberaient sur la classe).
# Import : ``from Building.BuildingRC import BuildingRC``.
from Building.BuildingRC import (  # noqa: F401
    CP_AIR, RHO_AIR, THERMOSTAT, ParoiMassive, Sol, masse_volumique_air)
from Building.meteo import TemperatureExterieure  # noqa: F401
from Building.emetteur import RadiateurEauChaude, ResistanceElectrique  # noqa: F401
