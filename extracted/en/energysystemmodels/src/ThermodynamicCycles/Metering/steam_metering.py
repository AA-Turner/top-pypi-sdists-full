# -*- coding: utf-8 -*-
"""Erreurs de comptage de la vapeur : masse volumique non compensée, titre, surchauffe, cellule de DP.

    compteur de vitesse (vortex, turbine) : indiqué / vrai = rho_spec / rho
    organe déprimogène                    : indiqué / vrai = sqrt(rho_spec / rho)

SOURCE (``references()``) : Spirax Sarco, The Steam and Condensate Loop, blocs 4.2 et 4.4,
éq. 4.2.12, 4.4.1 à 4.4.5.

VALIDATION (test/Reference/test_vb104_metering.py)
    Ex. 4.4.1 à 4.4.3, p. 4.4.6 et 4.4.8 : rho 2,7752 et 3,1754 / 2,7748 et 3,1749 publiés ;
        vortex +14,42 % / +14,42 % ; déprimogène +6,97 % / +6,96 %.
    Ex. 4.4.4 et 4.4.5, p. 4.4.11 et 4.4.12, x = 0,95 : rho 5,937 / 5,937 ; erreur -2,53 % / -2,46 % ;
        débit vrai 1,0260 / 1,0252 kg/s (le livre reprend 5,9294 au lieu de 5,937 dans l'ex. 4.4.5).
    Fig. 4.4.9, p. 4.4.13 (68 valeurs, 1 à 17 bar g, surchauffe 1 à 50 K) : écart maximal
        0,13 / 0,18 / 0,22 / 1,02 point pour 1 / 5 / 10 / 50 K.
    Ex. 4.4.6, p. 4.4.14 : 218,2 / 218 kg/h.
    ÉCART DÉCLARÉ : la fig. 4.4.9 n'est retrouvée que si le compteur lit la TEMPÉRATURE et suppose
        la saturation. L'ex. 4.4.6 dit l'inverse (pression lue, température non lue) ; ce cas donne
        +1,4 % à 4 bar g et 10 K, pas +14,5 %. Les deux cas sont offerts (``sensed``).
    Ex. 4.2.3, fig. 4.2.11, p. 4.2.13 et 4.2.14 (20 valeurs) : écart maximal 0,7 kg/h
        (« 302 » imprimé à 800 kg/h : coquille pour 802).

LIMITES : titre par l'éq. 4.4.3 (volume de l'eau négligé) ; aucune erreur chiffrée d'un compteur
vortex en vapeur humide (la source la dit non quantifiable, p. 4.4.12).
"""
import math

from CoolProp.CoolProp import PropsSI

_EXPONENT = {'vitesse': 1.0, 'deprimogene': 0.5}


class SteamMeteringError(ValueError):
    """Cas de comptage vapeur non traité ou donnée impossible."""


def exponent(principle):
    """Exposant de rho dans le débit-masse déduit du signal."""
    try:
        return _EXPONENT[principle]
    except KeyError:
        raise SteamMeteringError("principe %r inconnu : 'vitesse' ou 'deprimogene'" % (principle,)) from None


def density_error(rho_spec, rho, principle):
    """Erreur relative (fraction du vrai) d'un compteur réglé pour ``rho_spec`` (éq. 4.4.1 et 4.4.2)."""
    if not (rho_spec > 0 and rho > 0):
        raise SteamMeteringError('masses volumiques > 0 exigées')
    return (rho_spec / rho) ** exponent(principle) - 1.0


def actual_flow(indicated, error):
    """Débit vrai déduit du débit affiché et de l'erreur relative (éq. 4.4.5)."""
    if not error > -1:
        raise SteamMeteringError('erreur <= -100 %')
    return indicated / (1.0 + error)


def wet_steam_density(v_g, x):
    """Masse volumique de vapeur humide, volume de l'eau négligé (éq. 4.4.3)."""
    if not (v_g > 0 and 0 < x <= 1):
        raise SteamMeteringError('v_g > 0 et 0 < x <= 1 exigés')
    return 1.0 / (v_g * x)


def superheat_error(P, superheat_K, principle='deprimogene', sensed='temperature'):
    """Erreur d'un compteur qui croit saturée une vapeur surchauffée.

    P [Pa abs]. sensed : grandeur lue dont il tire rho de saturation, 'temperature' ou 'pression'."""
    if not superheat_K >= 0:
        raise SteamMeteringError('surchauffe négative')
    if sensed not in ('temperature', 'pression'):
        raise SteamMeteringError("sensed : 'temperature' ou 'pression'")
    T_sat = PropsSI('T', 'P', P, 'Q', 1, 'Water')
    if superheat_K == 0:
        return 0.0
    T = T_sat + superheat_K
    if sensed == 'temperature':
        if T >= PropsSI('Tcrit', 'Water'):
            raise SteamMeteringError('T au-dessus du point critique : pas de saturation à cette température')
        rho_read = PropsSI('D', 'T', T, 'Q', 1, 'Water')
    else:
        rho_read = PropsSI('D', 'P', P, 'Q', 1, 'Water')
    return density_error(rho_read, PropsSI('D', 'P', P, 'T', T, 'Water'), principle)


def dp_cell_indicated_flow(flow, flow_max, dp_max, dp_error):
    """Débit affiché quand la cellule lit ``dp + dp_error`` (loi en racine, éq. 4.2.12, exemple 4.2.3)."""
    if not (flow > 0 and flow_max > 0 and dp_max > 0):
        raise SteamMeteringError('débits et DP maximale > 0 exigés')
    dp = dp_max * (flow / flow_max) ** 2 + dp_error
    if dp < 0:
        raise SteamMeteringError("l'erreur de la cellule dépasse la DP produite : débit illisible")
    return flow_max * math.sqrt(dp / dp_max)


def references():
    from ThermodynamicCycles.References import cite
    return [cite('spirax_sarco_2005', chapter='4.2', table='Fig. 4.2.11', page='4.2.13 et 4.2.14'),
            cite('spirax_sarco_2005', chapter='4.4', table='Fig. 4.4.9', page='4.4.6 à 4.4.14')]
