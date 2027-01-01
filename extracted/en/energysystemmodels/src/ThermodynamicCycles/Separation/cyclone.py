# -*- coding: utf-8 -*-
"""Cyclone gaz-solide, méthode de Stairmand (VB112, 22/12/2026).

Deux géométries normalisées (Fig. 18.32) : ``'high_efficiency'`` et
``'high_throughput'``. Trois usages séparés :

* ``design_diameter`` -- DESIGN : diamètre pour une vitesse d'entrée visée ;
* ``collection_efficiency`` -- COMPORTEMENT : rendement par tranche et global
  d'un cyclone donné sur une granulométrie donnée ;
* ``pressure_drop`` -- COMPORTEMENT : perte de charge du gaz seul.

SOURCE : Towler & Sinnott, *Chemical Engineering Design*, 3e éd. 2022, § 18.5.3
p. 767-773 (PDF 762-768) : éq. (18.23) mise à l'échelle, éq. (18.24) perte de
charge (Stairmand 1949), Fig. 18.33 courbes de rendement, Fig. 18.35 facteur phi.

Les courbes de la Fig. 18.33 sont relevées sur le tracé VECTORIEL du PDF
(courbes de Bézier), pas à l'oeil.

Facteur phi : racine positive de ``psi*phi² + sqrt(re/(2 rt))*phi - 1 = 0``.
Le livre ne donne que l'abaque ; cette forme n'y est PAS écrite. Elle est
retenue parce qu'elle redonne les courbes tracées de la Fig. 18.35 à 4 % près
(vérifié par le test), et n'est acceptée que dans le domaine de l'abaque
(1 <= rt/re <= 10, 0 <= psi <= 5).

VALIDATION : test/Reference/test_towler_2022_cyclone.py
* Example 18.2 p. 771-773 (4 000 m³/h d'azote à 150 °C, quatre cyclones de
  0,42 m) : facteur d'échelle 1,42 et phi 0,9 retrouvés.
* Rendement global 90,2 % pour 88,7 % publié (+1,5 point). ÉCART DOCUMENTÉ,
  NON CORRIGÉ : l'exemple lit 10 % à 1 µm, la courbe tracée passe à 41 %, et il
  lit 72 % à 3 µm pour 78 % tracés. Avec les lectures du livre, on retrouve 88,7 %.
* Perte de charge : l'éq. (18.24) avec les nombres imprimés dans l'exemple donne
  6,21 mbar pour 6,4 publiés (-3 %). ÉCART DOCUMENTÉ, NON CORRIGÉ : l'exemple
  prend rt = (Dc - largeur/2)/2 = 190 mm (rt/re 1,81) alors que la définition de
  la p. 770 donne (Dc - largeur)/2 = 168 mm (rt/re 1,60). Le défaut suit la
  définition : 4,97 mbar, soit -22 % sur l'exemple. ``tangent_radius_m=0.19``
  reprend le choix de l'exemple (5,80 mbar, largeur d'entrée 84 mm pour 80 imprimés).
* Fig. 18.35 : la courbe étiquetée « psi = 1,8 » correspond à psi = 1,5
  (étiquette tenue pour erronée ; elle n'est pas utilisée).

LIMITES DÉCLARÉES : la perte de charge vaut pour le gaz SANS solides, dont la
présence l'augmente en général (p. 770) ; sans réentraînement ni effet de la
charge en solides sur le rendement.
"""
import math

from ThermodynamicCycles.References import cite

CITATION_CYCLONE = cite(
    'towler_sinnott_2022', chapter=18, section='18.5.3 Centrifugal separators (cyclones)',
    page='767-773', note='eq. (18.23), (18.24) ; Fig. 18.32, 18.33, 18.35 ; Example 18.2')


class CycloneRangeError(ValueError):
    """Donnée hors du domaine des abaques de la source."""


# Fig. 18.32 p. 768, rapportées au diamètre Dc. ``rt`` : l'axe de l'entrée de la
# version à haut rendement est tangent au cercle de rayon (Dc - largeur)/2
# (définition p. 770 ; l'Example 18.2 prend 0,45 Dc, voir VALIDATION) ; pour l'entrée enroulée à 360°, la source ne donne pas rt.
GEOMETRY = {
    'high_efficiency': {'inlet_height': 0.5, 'inlet_width': 0.2, 'exit_diameter': 0.5,
                        'total_height': 4.0, 'tangent_radius': 0.4,
                        'Q_standard_m3_h': 223.0},
    'high_throughput': {'inlet_height': 0.75, 'inlet_width': 0.375, 'exit_diameter': 0.75,
                        'total_height': 4.0, 'tangent_radius': None,
                        'Q_standard_m3_h': 669.0},
}

# Conditions d'essai normalisées (p. 769).
D_STANDARD_M = 0.203
DELTA_RHO_STANDARD = 2000.0
MU_STANDARD_PA_S = 0.018e-3

# Vitesse d'entrée : optimum 15 m/s, plage 9 à 27 m/s (p. 770).
INLET_VELOCITY_OPTIMUM = 15.0
INLET_VELOCITY_RANGE = (9.0, 27.0)

FRICTION_FACTOR_GAS = 0.005  # p. 770

# Fig. 18.33 p. 769 : (taille µm, rendement %), relevé vectoriel.
GRADE_CURVES = {
    'high_efficiency': (
        (0, 1.9), (0.25, 13.9), (0.5, 24.3), (0.75, 33.4), (1, 41.5), (1.5, 54.9),
        (2, 64.8), (2.5, 71.6), (3, 78.0), (3.5, 81.7), (4, 84.2), (5, 87.5), (6, 89.5),
        (7, 90.8), (8, 91.6), (10, 92.8), (12.5, 94.0), (15, 94.9), (17.5, 95.7),
        (20, 96.3), (25, 97.3), (30, 98.0), (35, 98.5), (40, 99.1), (45, 99.6), (50, 99.9)),
    'high_throughput': (
        (0, 0.0), (0.25, 4.3), (0.5, 7.9), (0.75, 11.2), (1, 14.3), (1.5, 19.9),
        (2, 25.0), (2.5, 29.5), (3, 33.7), (3.5, 37.6), (4, 41.2), (5, 47.7), (6, 53.4),
        (7, 58.4), (8, 62.9), (10, 70.3), (12.5, 77.5), (15, 83.2), (17.5, 87.8),
        (20, 91.5), (25, 96.2), (30, 98.4), (35, 99.5), (40, 99.9), (45, 100.0)),
}


def _geometry(design):
    try:
        return GEOMETRY[design]
    except KeyError:
        raise ValueError("cyclone : design %r inconnu, attendu %s"
                         % (design, ' ou '.join(sorted(GEOMETRY)))) from None


def _positive(**valeurs):
    for nom, v in valeurs.items():
        if v is None or not (v > 0 and math.isfinite(v)):
            raise ValueError("cyclone : %s > 0 attendu (reçu %r)" % (nom, v))


def design_diameter(Q_m3_s, design='high_efficiency', inlet_velocity=INLET_VELOCITY_OPTIMUM,
                    n_parallel=1):
    """Diamètre Dc (m) de chacun des ``n_parallel`` cyclones pour la vitesse
    d'entrée visée ; refus hors de 9-27 m/s."""
    g = _geometry(design)
    _positive(Q_m3_s=Q_m3_s, inlet_velocity=inlet_velocity, n_parallel=n_parallel)
    lo, hi = INLET_VELOCITY_RANGE
    if not lo <= inlet_velocity <= hi:
        raise CycloneRangeError("design_diameter : vitesse d'entrée de %g à %g m/s attendue "
                                "(reçu %g)" % (lo, hi, inlet_velocity))
    aire = Q_m3_s / n_parallel / inlet_velocity
    return math.sqrt(aire / (g['inlet_height'] * g['inlet_width']))


def scaling_factor(D_m, Q_m3_s, delta_rho, mu, design='high_efficiency'):
    """Rapport d2/d1 de l'éq. (18.23) entre le cyclone et l'essai normalisé.
    ``Q_m3_s`` : débit d'UN cyclone ; ``delta_rho`` : solide - gaz (kg/m³) ;
    ``mu`` : viscosité du gaz (Pa.s)."""
    g = _geometry(design)
    _positive(D_m=D_m, Q_m3_s=Q_m3_s, delta_rho=delta_rho, mu=mu)
    return math.sqrt((D_m / D_STANDARD_M) ** 3
                     * g['Q_standard_m3_h'] / (Q_m3_s * 3600.0)
                     * DELTA_RHO_STANDARD / delta_rho * mu / MU_STANDARD_PA_S)


def grade_efficiency(d_standard_um, design='high_efficiency'):
    """Rendement (0-1) lu sur la Fig. 18.33 pour une taille ramenée à l'essai
    normalisé. Au-delà du dernier point tracé, le rendement de ce point."""
    _geometry(design)
    if not d_standard_um >= 0:
        raise ValueError("grade_efficiency : taille >= 0 attendue (reçu %r)" % (d_standard_um,))
    courbe = GRADE_CURVES[design]
    for (x0, y0), (x1, y1) in zip(courbe, courbe[1:]):
        if d_standard_um <= x1:
            return (y0 + (y1 - y0) * (d_standard_um - x0) / (x1 - x0)) / 100.0
    return courbe[-1][1] / 100.0


def collection_efficiency(sizes_um, mass_fractions, D_m, Q_m3_s, delta_rho, mu,
                          design='high_efficiency'):
    """Rendement par tranche et global d'un cyclone.

    ``sizes_um`` : taille représentative de chaque tranche ; ``mass_fractions`` :
    fraction massique de chaque tranche à l'entrée (somme 1)."""
    sizes, frac = list(sizes_um), list(mass_fractions)
    if not sizes or len(sizes) != len(frac):
        raise ValueError("collection_efficiency : autant de tailles que de fractions attendu")
    if any(f < 0 for f in frac) or abs(sum(frac) - 1.0) > 1e-6:
        raise ValueError("collection_efficiency : fractions >= 0 de somme 1 attendues "
                         "(somme %g)" % sum(frac))
    k = scaling_factor(D_m, Q_m3_s, delta_rho, mu, design)
    eta = [grade_efficiency(d / k, design) for d in sizes]
    total = sum(f * e for f, e in zip(frac, eta))
    perdu = 1.0 - total
    return {
        'scaling_factor': k,
        'grade_efficiencies': eta,
        'overall_efficiency': total,
        'exit_fractions': ([f * (1 - e) / perdu for f, e in zip(frac, eta)]
                           if perdu > 0 else None),
    }


def pressure_drop_factor(psi, radius_ratio):
    """Facteur phi de la Fig. 18.35 ; ``radius_ratio`` = rt/re."""
    if not 0 <= psi <= 5 or not 1 <= radius_ratio <= 10:
        raise CycloneRangeError("pressure_drop_factor : hors de la Fig. 18.35 "
                                "(psi 0-5, rt/re 1-10 ; reçu %g et %g)" % (psi, radius_ratio))
    b = math.sqrt(1.0 / (2.0 * radius_ratio))
    return 2.0 / (b + math.sqrt(b * b + 4.0 * psi))


def stairmand_pressure_drop(rho_gas, u_inlet, u_exit, phi, radius_ratio):
    """Éq. (18.24), en Pa (la source l'écrit en mbar)."""
    return 100.0 * rho_gas / 203.0 * (
        u_inlet ** 2 * (1 + 2 * phi ** 2 * (2 * radius_ratio - 1)) + 2 * u_exit ** 2)


def pressure_drop(D_m, Q_m3_s, rho_gas, design='high_efficiency', tangent_radius_m=None,
                  friction_factor=FRICTION_FACTOR_GAS):
    """Perte de charge du gaz seul, éq. (18.24). ``Q_m3_s`` : débit d'un cyclone.

    ``tangent_radius_m`` : rayon du cercle tangent à l'axe de l'entrée ;
    obligatoire en ``'high_throughput'``, où la source ne le donne pas."""
    g = _geometry(design)
    _positive(D_m=D_m, Q_m3_s=Q_m3_s, rho_gas=rho_gas, friction_factor=friction_factor)
    if tangent_radius_m is None:
        if g['tangent_radius'] is None:
            raise ValueError("pressure_drop : tangent_radius_m à fournir en %r "
                             "(entrée enroulée, rayon absent de la source)" % design)
        tangent_radius_m = g['tangent_radius'] * D_m
    _positive(tangent_radius_m=tangent_radius_m)
    a1 = g['inlet_height'] * g['inlet_width'] * D_m ** 2
    r_e = 0.5 * g['exit_diameter'] * D_m
    a_s = math.pi * D_m * g['total_height'] * D_m
    psi = friction_factor * a_s / a1
    ratio = tangent_radius_m / r_e
    phi = pressure_drop_factor(psi, ratio)
    u1 = Q_m3_s / a1
    u2 = Q_m3_s / (math.pi * r_e ** 2)
    return {'delta_P_Pa': stairmand_pressure_drop(rho_gas, u1, u2, phi, ratio), 'psi': psi, 'radius_ratio': ratio, 'phi': phi,
            'u_inlet_m_s': u1, 'u_exit_m_s': u2,
            'inlet_velocity_in_range':
                INLET_VELOCITY_RANGE[0] <= u1 <= INLET_VELOCITY_RANGE[1]}
