# -*- coding: utf-8 -*-
"""Parc de purgeurs de vapeur : fuites dans le temps et maintenance
(modèle de PLANIFICATION, distinct du modèle de comportement ``SteamTrap``).

Hypothèse DÉCLARÉE : défaillances à taux CONSTANT λ = 1 / durée de vie
moyenne (loi exponentielle) -- la source ne donne que la durée moyenne,
aucune loi de vieillissement. Un purgeur défaillant fuit jusqu'à
l'inspection suivante, où il est réparé (intervalle T) :

* fraction défaillante à l'instant t après une inspection : 1 − e^(−λt) ;
* fraction défaillante MOYENNE sur un cycle d'inspection :
  f̄ = 1 − (1 − e^(−λT)) / (λT) ;
* remplacements annuels du parc : λ N ;
* coût annuel des fuites : N f̄ × coût annuel d'un purgeur défaillant (le
  débit de fuite vient de ``SteamTrap``, validé sur Taplin 2014 Tableau 14.1).

VALIDATION (test/Hydraulic/test_parc_purgeurs.py, 2026-12-03) -- Taplin,
*Boiler Plant and Distribution System Optimization Manual* (2014), p. 265
(citations de Power Magazine 1980 et Plant Engineering 1981) :
* « Trap life should be 4-5 years average. For a plant with 2000 traps
  this means 400-500 replacements every year » : λN retrouvé exactement ;
* « The failed trap percentage at any given time should be in the 5% to
  10% range » (programme suivi) : inspection ANNUELLE, vie 4-5 ans ->
  f̄ = 9,4 à 11,5 % (borne haute dépassée de 1,5 point pour 4 ans) ;
* « in plants without planned steam trap maintenance, between 10% and 50%
  of the traps are malfunctioning » : inspection tous les 2 à 7 ans ->
  f̄ dans [10 ; 50] %.
"""
from __future__ import annotations

import math


def failure_rate(mean_life_years):
    if not mean_life_years > 0:
        raise ValueError("durée de vie moyenne > 0 attendue")
    return 1.0 / mean_life_years


def failed_fraction_at(t_years, mean_life_years):
    """Fraction défaillante t années après une inspection (réparation)."""
    return 1.0 - math.exp(-failure_rate(mean_life_years) * t_years)


def failed_fraction_average(mean_life_years, inspection_interval_years):
    """Fraction défaillante moyenne sur un cycle d'inspection."""
    x = failure_rate(mean_life_years) * inspection_interval_years
    if not x > 0:
        raise ValueError("intervalle d'inspection > 0 attendu")
    return 1.0 - (1.0 - math.exp(-x)) / x


def annual_replacements(n_traps, mean_life_years):
    return n_traps * failure_rate(mean_life_years)


def annual_leak_cost(n_traps, mean_life_years, inspection_interval_years,
                     cost_per_failed_trap_per_year):
    """Coût annuel des fuites du parc (même devise que le coût unitaire)."""
    return (n_traps * failed_fraction_average(mean_life_years, inspection_interval_years)
            * cost_per_failed_trap_per_year)
