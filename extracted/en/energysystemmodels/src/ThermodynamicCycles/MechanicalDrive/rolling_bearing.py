# -*- coding: utf-8 -*-
"""Roulements : moment de frottement et puissance perdue (forme SKF 1999 citée par Khonsari et Booser 2008, § 15.2).

    M = MP + ML + MS ;  MP = 0,5 mu P d                                                         éq. 15.1 et 15.2
    ML = 1e-7 fL (nu n)^(2/3) dm^3  si nu n > 2000 ; 160e-7 fL dm^3 sinon                       éq. 15.3 et 15.4
    MS = ((d + D)/f1)^2 + f2  (deux joints frottants)                                           éq. 15.5
    puissance = 2 pi n/60 M

VALIDATION (test/Reference/test_vb127_mechanical_drive.py) : exemple 15.1 p. 463, roulement 306 à 3 600 tr/min sous 712 N,
16,0 / 16 N mm et 6,04 / 6,03 W (la source mesure 5 à 10 W) ; exemple 15.2 p. 464, roulement 7220 à 10 000 tr/min sous
26 700 N, 2 670 + 2 777 = 5 447 N mm, exact.

LIMITES : régime établi (au démarrage, coefficient environ 60 % plus haut) ; barbotage excessif et graisse neuve exclus.
"""
import math

#: Table 15.1 p. 462
FRICTION_COEFFICIENT = {
    'rigide à billes': 0.0015, 'à rotule sur billes': 0.0010, 'à contact oblique, une rangée': 0.0020,
    'à contact oblique, deux rangées': 0.0024, 'à quatre points de contact': 0.0024, 'à rouleaux cylindriques': 0.0011,
    'à rouleaux cylindriques jointifs': 0.0020, 'à aiguilles': 0.0025, 'à rotule sur rouleaux': 0.0018,
    'à rouleaux coniques': 0.0018, 'butée à billes': 0.0013, 'butée à rouleaux cylindriques': 0.0050,
    'butée à aiguilles': 0.0050, 'butée à rotule sur rouleaux': 0.0018}


def friction_moment(kind, load_N, bore_mm, outer_mm=None, speed_rpm=None, nu_cSt=None, f_L=None, seal=None):
    """Moment de frottement (N mm) : (total, charge, lubrifiant, joints).

    ``f_L`` (table 15.2 p. 464) ajoute le terme de lubrifiant ; ``seal=(f1, f2)`` (table 15.3 p. 465) celui des joints.
    """
    if kind not in FRICTION_COEFFICIENT:
        raise ValueError("roulement %r inconnu : %s" % (kind, ', '.join(FRICTION_COEFFICIENT)))
    if load_N < 0 or not bore_mm > 0:
        raise ValueError("charge >= 0 et alésage > 0 exigés (reçu %r N, %r mm)" % (load_N, bore_mm))
    if (f_L is not None or seal is not None) and not (outer_mm and outer_mm > bore_mm):
        raise ValueError("diamètre extérieur supérieur à l'alésage exigé (reçu %r mm)" % (outer_mm,))
    M_P, M_L, M_S = 0.5 * FRICTION_COEFFICIENT[kind] * load_N * bore_mm, 0.0, 0.0
    if f_L is not None:
        if not (speed_rpm and speed_rpm > 0 and nu_cSt and nu_cSt > 0):
            raise ValueError("vitesse et viscosité cinématique > 0 exigées pour le terme de lubrifiant")
        product = nu_cSt * speed_rpm
        M_L = 1e-7 * f_L * (product ** (2.0 / 3.0) if product > 2000 else 160.0) * (0.5 * (bore_mm + outer_mm)) ** 3
    if seal is not None:
        M_S = ((bore_mm + outer_mm) / seal[0]) ** 2 + seal[1]
    return M_P + M_L + M_S, M_P, M_L, M_S


def power_loss(moment_N_mm, speed_rpm):
    """Puissance perdue (W)."""
    return 2 * math.pi * speed_rpm / 60.0 * moment_N_mm / 1000.0


def references():
    from ThermodynamicCycles.References import cite
    return [cite('khonsari_booser_2008', section='15.2', page='461 à 465', note='éq. 15.1 à 15.5, exemples 15.1 et 15.2')]
