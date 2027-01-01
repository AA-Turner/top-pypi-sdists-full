# -*- coding: utf-8 -*-
"""Échangeur à plaques à chevrons -- frottement et Nusselt, VDI Heat Atlas N6.

SOURCE : H. Martin, « Pressure Drop and Heat Transfer in Plate Heat
Exchangers », VDI Heat Atlas, 2e éd., Springer 2010, ch. N6 p. 1515-1520
(`vdi_heat_atlas_2010`) :
* géométrie : d_h = 4 â / Φ (éq. 4), X = 2 π â / Λ (éq. 5), Φ(X) (éq. 6) ;
* frottement (éq. 11-18) : ξ0 = 64/Re (Re < 2 000) ou (1,8 lg Re − 1,5)^-2,
  ξ1,0 = 597/Re + 3,85 (Re < 2 000) ou 39/Re^0,289, ξ1 = a ξ1,0, et
  1/√ξ = cos φ / √(b tan φ + c sin φ + ξ0/cos φ) + (1 − cos φ)/√ξ1,
  (a, b, c) = (3,8 ; 0,18 ; 0,36) ;
* Nusselt (éq. 25) : Nu = c_q Pr^(1/3) (η/η_w)^(1/6) [ξ Re² sin(2φ)]^q,
  c_q = 0,122, q = 0,374 ; ξ Re² = 2 Hg (éq. 23) ;
* angles mélangés : φ = (φ1 + φ2)/2 (éq. 26).

``ThermodynamicCycles.HEX.PlateHeatExchanger`` appelle ``friction_terms`` : les
équations 11-18 sont celles de Martin 1996 (éq. 6-10 et 18, p. 303-304). Ici
s'ajoute le Nusselt, qui permet de calculer UA depuis la géométrie.

VALIDATION (test/HeatTransfer/test_plate_vdi.py, 2026-12-02)
-----------------------------------------------------------
Exemple numérique de N6 § 5 p. 1520 (eau à 40 °C, acier inox, â = 2 mm,
Λ = 12,6 mm, Δp/L = 0,1 bar/m) : X 0,9973, Φ 1,218, d_h 6,568 mm, Hg
6,592·10⁶ ; Re(60°) 2 610, Re(45°) 3 951, Re(30°) 5 649 ; Nu 86,76,
α 8 309 W/m².K, k 3 440 W/m².K ; k(45°) 3 596 W/m².K.
"""
from __future__ import annotations

import math
import warnings

from scipy.optimize import brentq

from ThermodynamicCycles.References import cite

CITATION = cite('vdi_heat_atlas_2010', chapter='N6', page='1515-1520',
                note='eq. 4-6, 11-18, 23, 25, 26 ; exemple § 5')

ABC_STANDARD = (3.8, 0.18, 0.36)
CQ, Q_EXP = 0.122, 0.374


def surface_factor(X):
    """Φ(X), éq. 6 (intégration à trois points d'une sinusoïde, erreur < 2 %)."""
    return (1.0 + math.sqrt(1.0 + X * X) + 4.0 * math.sqrt(1.0 + X * X / 2.0)) / 6.0


def geometry(amplitude, wavelength):
    """(X, Φ, d_h) depuis l'amplitude â et la longueur d'onde Λ (m), éq. 4-6."""
    X = 2.0 * math.pi * amplitude / wavelength
    phi = surface_factor(X)
    return X, phi, 4.0 * amplitude / phi


def friction_terms(Re, phi_deg, abc=ABC_STANDARD):
    """Termes des éq. 11-18 : dict ``xi``, ``xi0``, ``xi10``, ``xi1``, ``xi_crossing``.

    φ = 0 admis : il reste ξ = ξ0, l'écoulement droit."""
    if Re <= 0:
        raise ValueError("Re > 0 requis")
    if not 0.0 <= phi_deg < 90.0:
        raise ValueError("φ hors de [0 ; 90[ degrés")
    a, b, c = abc
    if Re < 2000.0:
        xi0, xi10 = 64.0 / Re, 597.0 / Re + 3.85
    else:
        xi0, xi10 = (1.8 * math.log10(Re) - 1.5) ** -2, 39.0 / Re ** 0.289
    xi1 = a * xi10
    p = math.radians(phi_deg)
    cp = math.cos(p)
    crossing = b * math.tan(p) + c * math.sin(p) + xi0 / cp
    inv = cp / math.sqrt(crossing) + (1.0 - cp) / math.sqrt(xi1)
    return {'xi': inv ** -2, 'xi0': xi0, 'xi10': xi10, 'xi1': xi1,
            'xi_crossing': crossing}


def friction_factor(Re, phi_deg, abc=ABC_STANDARD):
    """ξ(Re, φ), éq. 11-18."""
    if Re <= 0:
        raise ValueError("Re > 0 requis")
    if not 0.0 < phi_deg < 90.0:
        raise ValueError("φ hors de ]0 ; 90[ degrés")
    return friction_terms(Re, phi_deg, abc)['xi']


def reynolds_from_hagen(Hg, phi_deg, abc=ABC_STANDARD):
    """Re tel que ξ Re² = 2 Hg (éq. 23), résolu numériquement."""
    return brentq(lambda Re: friction_factor(Re, phi_deg, abc) * Re * Re - 2.0 * Hg,
                  1.0, 1.0e7, xtol=1e-10)


def nusselt(Re, Pr, phi_deg, visc_ratio=1.0, abc=ABC_STANDARD, cq=CQ, q=Q_EXP):
    """Nu, éq. 25 ; ``visc_ratio`` = η/η_w."""
    xi = friction_factor(Re, phi_deg, abc)
    return cq * Pr ** (1.0 / 3.0) * visc_ratio ** (1.0 / 6.0) * (xi * Re * Re * math.sin(2.0 * math.radians(phi_deg))) ** q


#: Domaines du VDI Heat Atlas 2010, N6 : Λ/â (§ 3.4 p. 1519) et Re (§ 3.2 p. 1518).
RAPPORT_ONDE_VDI = (4.0, 8.0)
RE_VDI = (60.0, 30000.0)
#: Plus grand écartement de plaques (2 â) des échangeurs à plaques et joints, en m :
#: 1,5 à 7 mm, Shah & Sekulic 2003, Table 1.2 p. 27.
ECARTEMENT_MAX_SHAH = 7.0e-3
CITATION_ECARTEMENT = cite('shah_sekulic_2003', chapter=1, table='1.2', page='27',
                           note='plate spacing 1.5 to 7 mm')


class PlateGeometry:
    """Paquet de plaques à chevrons pour ``TwoStreamSteadyHEX.geometry``.

    ``n_plates`` plaques THERMIQUES (surface d'échange A = n_plates Φ B_p L_p,
    éq. 8), ``n_plates + 1`` canaux répartis entre les deux fluides (côté 1 :
    le canal supplémentaire si le nombre est impair, déclaré). Vitesse dans un
    canal : w = V̇ / (2 â B_p) (éq. 7). Paroi plane : 1/k = 1/α1 + s/λ + 1/α2
    (VDI C2 éq. 9 rapportée à la surface, comme l'exemple N6 § 5).
    Pertes de charge : Δp = ξ (L_p/d_h) ρ w²/2 (éq. 1), distributeurs et
    collecteurs NON inclus (N6 § 3.1 : à compter à part, déclaré).
    """

    kind = "plates"

    def __init__(self, amplitude, wavelength, phi_deg, width, length, n_plates,
                 wall_thickness=0.0, lambda_wall=None, abc=ABC_STANDARD):
        if n_plates < 1 or width <= 0 or length <= 0:
            raise ValueError("plaques : n_plates >= 1, largeur et longueur > 0")
        # VB35 (23/12/2026) : une amplitude negative donnait un UA negatif
        if amplitude <= 0 or wavelength <= 0:
            raise ValueError("plaques : amplitude et longueur d'onde > 0 (en m), recu "
                             "%r et %r" % (amplitude, wavelength))
        # VB131 : cotes saisies en mm. Dix fois le plus grand écartement publié, et la
        # longueur d'onde qui lui correspond au plus (Λ = 8 â)
        a_max = 10.0 * ECARTEMENT_MAX_SHAH / 2.0
        if amplitude > a_max or wavelength > RAPPORT_ONDE_VDI[1] * a_max:
            warnings.warn("plaques : amplitude %g m, longueur d'onde %g m : cotes saisies en mm ? "
                          "L'écartement 2 â des plaques va de 1,5 à 7 mm (Shah & Sekulic 2003, "
                          "Table 1.2 p. 27)" % (amplitude, wavelength), stacklevel=2)
        if wall_thickness < 0:
            raise ValueError("plaques : epaisseur de paroi >= 0, recu %r" % (wall_thickness,))
        if not RAPPORT_ONDE_VDI[0] <= wavelength / amplitude <= RAPPORT_ONDE_VDI[1]:
            warnings.warn("plaques : longueur d'onde / amplitude = %.3g, hors de 4 a 8 "
                          "(VDI Heat Atlas 2010, N6 § 3.4 p. 1519)"
                          % (wavelength / amplitude), stacklevel=2)
        self.amplitude, self.wavelength, self.phi_deg = amplitude, wavelength, phi_deg
        self.width, self.length, self.n_plates = width, length, int(n_plates)
        self.wall_thickness, self.lambda_wall, self.abc = wall_thickness, lambda_wall, abc
        self.X, self.Phi, self.d_h = geometry(amplitude, wavelength)

    @property
    def area(self):
        return self.n_plates * self.Phi * self.width * self.length

    def channels(self, side):
        n = self.n_plates + 1
        return (n + 1) // 2 if side == 1 else n // 2

    def _velocity_re(self, f, side):
        w = f.m_dot / (f.rho * self.channels(side) * 2.0 * self.amplitude * self.width)
        Re = f.rho * w * self.d_h / f.mu
        if Re > 0 and not RE_VDI[0] <= Re <= RE_VDI[1]:
            warnings.warn("plaques : Re = %.3g hors des mesures du VDI (60 a 30 000, N6 § 3.2 "
                          "p. 1518) ; verifier que les cotes sont en metres" % Re,
                          stacklevel=3)
        return w, Re

    def alpha(self, f, side):
        _, Re = self._velocity_re(f, side)
        # (η/η_w)^(1/6) de l'éq. 25 pris égal à 1 : la température de paroi
        # n'est pas calculée (même hypothèse que l'exemple N6 § 5), déclaré
        return nusselt(Re, f.Pr, self.phi_deg, 1.0, self.abc) * f.k / self.d_h

    def k(self, f1, f2):
        r = 1.0 / self.alpha(f1, 1) + 1.0 / self.alpha(f2, 2)
        if self.lambda_wall:
            r += self.wall_thickness / self.lambda_wall
        return 1.0 / r

    def UA_streams(self, f1, f2):
        return self.k(f1, f2) * self.area

    def pressure_drop(self, f, side):
        w, Re = self._velocity_re(f, side)
        return friction_factor(Re, self.phi_deg, self.abc) * self.length / self.d_h * f.rho * w * w / 2.0
