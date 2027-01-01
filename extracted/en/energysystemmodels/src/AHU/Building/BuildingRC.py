# -*- coding: utf-8 -*-
"""Ancien chemin, conservé : le module vit désormais dans ``Building.BuildingRC``.

La thermique du bâtiment a été regroupée dans le paquet ``Building`` le
2026-11-29 (modèle unique ``Building.BuildingRC.BuildingRC``). Ce fichier fait
de l'ancien nom un **alias** du nouveau module — même objet, pas une copie :
une classe importée par l'un ou l'autre chemin est la même.
"""
import importlib as _importlib
import sys as _sys

_sys.modules[__name__] = _importlib.import_module("Building.BuildingRC")
