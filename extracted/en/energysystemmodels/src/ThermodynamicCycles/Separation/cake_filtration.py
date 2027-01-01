# -*- coding: utf-8 -*-
"""Filtration sur support : perte de charge selon le colmatage (VB112, 22/12/2026).

Le gâteau déposé ajoute sa résistance à celle du support :

    dP = eta*alpha*W*q*V/A² + eta*Rs*q/A          (éq. 27)

V : volume de filtrat déjà passé (le colmatage), q : débit, A : surface,
W : masse de gâteau sec par m³ de filtrat, alpha : résistance spécifique (m/kg),
Rs : résistance du support (1/m). Unités SI.

SOURCE : D. Leclerc, *Filtration sur support. Aspects théoriques*, Techniques de
l'Ingénieur J 3 501 (1999), p. 3-6, 11 et 13-14 ; clé ``leclerc_1999_filtration``.

VALIDATION : test/Reference/test_leclerc_1999_filtration_gateau.py
* § 4.1 p. 13 : porosité 0,38, alpha 1,07e8 m/kg, humidité 1,24, W 15,3 kg/m³
  retrouvés ; V 2,47 m³ pour 2,4 publié (+3 %, la source arrondit 0,1431 à 0,14)
  et épaisseur 4,6 cm pour 4,5.
* § 4.2 p. 13-14 : alpha.W 7,6e10 1/m², Rs 4,8e9 1/m, six volumes de la Fig. 12
  (5,2 à 27,4 m³) à 1,5 % près, 33,7 m³ en 3 h.
* Droite t/V ajustée sur les points du pilote après stabilisation : pente et
  ordonnée à l'origine à 3 % et 6 % de la lecture graphique publiée.

LIMITES DÉCLARÉES : gâteau incompressible, sauf ``compressible_resistance``
(éq. 46, deux coefficients à fournir) ; filtrat newtonien en régime laminaire ;
ne s'applique pas à la filtration en profondeur ni aux filtres à air
(``Aeraulic.Filter``, courbe de colmatage mesurée).
"""
import math


def citation():
    """Citation de la source (registre des sources)."""
    from ThermodynamicCycles.References import cite
    return cite('leclerc_1999_filtration', section='2.1 et 4', page='3-6, 11, 13-14')


def _positive(fonction, **valeurs):
    for nom, v in valeurs.items():
        if v is None or not (v > 0 and math.isfinite(v)):
            raise ValueError("%s : %s > 0 attendu (reçu %r)" % (fonction, nom, v))


def _non_negative(fonction, **valeurs):
    for nom, v in valeurs.items():
        if v is None or not (v >= 0 and math.isfinite(v)):
            raise ValueError("%s : %s >= 0 attendu (reçu %r)" % (fonction, nom, v))


def _porosity(fonction, eps):
    if not 0 < eps < 1:
        raise ValueError("%s : porosité entre 0 et 1 attendue (reçu %r)" % (fonction, eps))


# --------------------------------------------------------------- gâteau
def cake_porosity(dry_mass, cake_volume, rho_solid):
    """Porosité d'un gâteau pesé après séchage (éq. 12)."""
    _positive('cake_porosity', dry_mass=dry_mass, cake_volume=cake_volume, rho_solid=rho_solid)
    eps = 1.0 - dry_mass / (cake_volume * rho_solid)
    _porosity('cake_porosity', eps)
    return eps


def specific_resistance(d_particle, porosity, rho_solid, kozeny=5.0):
    """Résistance spécifique alpha (m/kg) par Kozeny-Carman (éq. 20).

    ``kozeny`` : 5 dans l'exemple § 4.1, constante (4 à 5) pour des particules
    isométriques et une porosité de 0,3 à 0,6 (p. 4) ; hors de cette plage, refus."""
    _positive('specific_resistance', d_particle=d_particle, rho_solid=rho_solid, kozeny=kozeny)
    if not 0.3 <= porosity <= 0.6:
        raise ValueError("specific_resistance : porosité de 0,3 à 0,6 attendue (p. 4), reçu %r ; "
                         "mesurer alpha par un essai (fit_pilot_test)" % (porosity,))
    return 36.0 * kozeny * (1 - porosity) / (d_particle ** 2 * porosity ** 3 * rho_solid)


def compressible_resistance(delta_P, alpha_0, n):
    """alpha = alpha_0 * dP^n (éq. 46), coefficients issus d'essais."""
    _positive('compressible_resistance', delta_P=delta_P, alpha_0=alpha_0)
    _non_negative('compressible_resistance', n=n)
    return alpha_0 * delta_P ** n


def moisture_ratio(porosity, rho_filtrate, rho_solid):
    """Masse de gâteau humide / masse de gâteau sec (éq. 13)."""
    _porosity('moisture_ratio', porosity)
    _positive('moisture_ratio', rho_filtrate=rho_filtrate, rho_solid=rho_solid)
    return 1.0 + porosity * rho_filtrate / ((1 - porosity) * rho_solid)


def dry_cake_per_filtrate(solid_fraction, rho_filtrate, moisture=None):
    """W (kg de gâteau sec par m³ de filtrat) : éq. 10, ou sa forme simplifiée
    W = rho*s (éq. 14, suspension diluée) si ``moisture`` n'est pas donné."""
    _positive('dry_cake_per_filtrate', solid_fraction=solid_fraction, rho_filtrate=rho_filtrate)
    d = 1.0 if moisture is None else 1.0 - moisture * solid_fraction
    if not d > 0 or solid_fraction >= 1:
        raise ValueError("dry_cake_per_filtrate : suspension trop chargée "
                         "(aucun filtrat libre, éq. 10)")
    return rho_filtrate * solid_fraction / d


def cake_thickness(V, W, area, porosity, rho_solid):
    """Épaisseur du gâteau (m), éq. 29."""
    _non_negative('cake_thickness', V=V)
    _positive('cake_thickness', W=W, area=area, rho_solid=rho_solid)
    _porosity('cake_thickness', porosity)
    return W * V / (area * (1 - porosity) * rho_solid)


def filtrate_volume_for_thickness(thickness, W, area, porosity, rho_solid):
    """Volume de filtrat (m³) qui donne cette épaisseur de gâteau (éq. 29)."""
    _positive('filtrate_volume_for_thickness', thickness=thickness, W=W, area=area,
              rho_solid=rho_solid)
    _porosity('filtrate_volume_for_thickness', porosity)
    return area * (1 - porosity) * rho_solid * thickness / W


# --------------------------------------------------------------- filtration
def pressure_drop(V, flow, area, viscosity, alpha_W, R_medium=0.0):
    """Perte de charge (Pa) après passage de ``V`` m³ de filtrat au débit
    ``flow`` (m³/s), éq. 27. ``alpha_W`` : produit alpha*W (1/m²)."""
    _non_negative('pressure_drop', V=V, flow=flow, R_medium=R_medium)
    _positive('pressure_drop', area=area, viscosity=viscosity, alpha_W=alpha_W)
    cake = viscosity * alpha_W * flow * V / area ** 2
    medium = viscosity * R_medium * flow / area
    return {'delta_P_Pa': cake + medium, 'delta_P_cake_Pa': cake, 'delta_P_medium_Pa': medium}


def filtrate_volume(t, delta_P, area, viscosity, alpha_W, R_medium=0.0):
    """Volume de filtrat (m³) au temps ``t`` (s) à pression constante, éq. 34."""
    _non_negative('filtrate_volume', t=t, R_medium=R_medium)
    _positive('filtrate_volume', delta_P=delta_P, area=area, viscosity=viscosity, alpha_W=alpha_W)
    r = R_medium / alpha_W
    return area * (math.sqrt(r * r + 2 * delta_P * t / (viscosity * alpha_W)) - r)


def filtration_time(V, delta_P, area, viscosity, alpha_W, R_medium=0.0):
    """Durée (s) pour recueillir ``V`` à pression constante, éq. 32."""
    _non_negative('filtration_time', V=V, R_medium=R_medium)
    _positive('filtration_time', delta_P=delta_P, area=area, viscosity=viscosity, alpha_W=alpha_W)
    return (viscosity * alpha_W * V ** 2 / (2 * delta_P * area ** 2)
            + viscosity * R_medium * V / (delta_P * area))


def resistances_from_line(slope, intercept, delta_P, area, viscosity):
    """alpha*W (1/m²) et Rs (1/m) tirés de la droite t/V = f(V), éq. 33."""
    _positive('resistances_from_line', slope=slope, delta_P=delta_P, area=area,
              viscosity=viscosity)
    _non_negative('resistances_from_line', intercept=intercept)
    return {'alpha_W': 2 * slope * delta_P * area ** 2 / viscosity,
            'R_medium': intercept * delta_P * area / viscosity}


def fit_pilot_test(times, volumes, delta_P, area, viscosity, t_stable=0.0):
    """Essai pilote à pression constante : droite t/V = f(V) par moindres carrés
    sur les points ``t > t_stable`` (pression stabilisée), puis éq. 33."""
    times, volumes = list(times), list(volumes)
    if len(times) != len(volumes):
        raise ValueError("fit_pilot_test : autant de temps que de volumes attendu")
    pts = [(v, t / v) for t, v in zip(times, volumes) if t > t_stable and v > 0]
    if len(pts) < 3:
        raise ValueError("fit_pilot_test : au moins 3 points après t_stable attendus "
                         "(reçu %d)" % len(pts))
    xm = sum(x for x, _ in pts) / len(pts)
    ym = sum(y for _, y in pts) / len(pts)
    sxx = sum((x - xm) ** 2 for x, _ in pts)
    if not sxx > 0:
        raise ValueError("fit_pilot_test : volumes tous égaux")
    slope = sum((x - xm) * (y - ym) for x, y in pts) / sxx
    intercept = ym - slope * xm
    r = resistances_from_line(slope, intercept, delta_P, area, viscosity)
    r.update(slope=slope, intercept=intercept, n_points=len(pts))
    return r


def optimal_cycle_volume(t_dead, delta_P, area, viscosity, alpha_W):
    """Volume par cycle qui rend maximal le débit moyen V/(t_mort + t) :
    V = sqrt(a*t_mort), a = 2 dP A²/(eta alpha W) (p. 6)."""
    _positive('optimal_cycle_volume', t_dead=t_dead, delta_P=delta_P, area=area,
              viscosity=viscosity, alpha_W=alpha_W)
    return area * math.sqrt(2 * delta_P * t_dead / (viscosity * alpha_W))
