# -*- coding: utf-8 -*-
"""Réservoir (ballon tampon) d'air comprimé -- modèle de DESIGN : besoin ->
volume. Séparé du modèle de comportement physique (``FlashTankDynamique``)
et du modèle de consigne (``FlashTank``), règle de Zoheir du 2026-12-02.

SOURCE : Atlas Copco, *Compressed Air Manual* 8e éd. (2015), registre
``atlas_copco_2015`` (formules lues sur l'image des pages) :

* § 5.3.3 p. 116, compresseur à régulation CHARGE/DÉCHARGE :
  V = 0,25 q_C p₁ T₀ / (f_max (p_U − p_L) T₁)
  (q_C débit du compresseur en air libre, p₁/T₁ conditions d'aspiration,
  T₀ température de l'air dans le réservoir, f_max fréquence maximale de
  cycle, p_U − p_L écart entre pressions de décharge et de charge) ;
* § 5.6 p. 120, APPEL INTERMITTENT :
  V = q t / (p₁ − p₂), q en air libre à la pression d'aspiration (1 bar(a)
  dans l'exemple) -- écrit ici V = q t p_libre / (p₁ − p₂), qui le
  redonne pour p_libre = 1 bar et vaut pour une autre pression de référence.

VALIDATION (test/ThermodynamicCycles/FlashTank/test_dimensionnement_reservoir_air.py, 2026-12-02)
--------------------------------------------------------------------------------------------------
* § 5.6 : 200 l/s pendant 40 s, 6,42 -> 5,5 bar : 8 696 l, « ≈ 8 700 l »
  publiés (exact à l'arrondi).
* § 5.3.3 : 450 l/s, 1 bar(a), 303 K, 313 K, 1/30 s⁻¹, 0,5 bar : la formule
  donne 6 973 l. ÉCART DE LA SOURCE, DOCUMENTÉ : le manuel imprime
  « 6.895 liter » -- unité fautive (litres, pas 6,9 l) et valeur inférieure
  de 1,1 % à sa propre application numérique (0,25 × 450 × 313 /
  (1/30 × 0,5 × 303) = 6 972,8).
"""
from __future__ import annotations


def receiver_volume_load_unload(q_c, p1, T1, T0, f_max, dp_band):
    """Volume minimal (m³) pour un compresseur charge/décharge (§ 5.3.3).

    q_c : débit en air libre (m³/s) ; p1, dp_band : Pa (même unité entre
    eux) ; T1, T0 : K ; f_max : cycles/s."""
    for nom, v in (('q_c', q_c), ('p1', p1), ('T1', T1), ('T0', T0),
                   ('f_max', f_max), ('dp_band', dp_band)):
        if v is None or not v > 0:
            raise ValueError("receiver_volume_load_unload : %s > 0 attendu" % nom)
    return 0.25 * q_c * p1 * T0 / (f_max * dp_band * T1)


def receiver_volume_intermittent(q, t, p_high, p_low, p_free_air):
    """Volume (m³) couvrant un appel q (m³/s d'air libre à p_free_air)
    pendant t (s) avec une chute de p_high à p_low (§ 5.6, isotherme)."""
    if not p_high > p_low:
        raise ValueError("receiver_volume_intermittent : p_high > p_low attendu")
    if not (q > 0 and t > 0 and p_free_air > 0):
        raise ValueError("receiver_volume_intermittent : q, t, p_free_air > 0 attendus")
    return q * t * p_free_air / (p_high - p_low)
