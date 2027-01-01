# -*- coding: utf-8 -*-
"""Conductance ``UA`` d'un échangeur double tube calculée depuis sa GÉOMÉTRIE.

Assemble les coefficients d'échange du VDI (``HeatTransfer.PipeFlowVDI`` :
tube G1 côté intérieur, espace annulaire G2 côté calandre) et la résistance
de la paroi cylindrique :

    1 / UA = 1 / (α_i A_i) + R_enc,i / A_i + R_paroi + R_enc,o / A_o + 1 / (α_o A_o)
    R_paroi = ln(d_o / d_i) / (2 π λ_paroi L)

SOURCE : VDI Heat Atlas 2010 (`vdi_heat_atlas_2010`), C2 « Overall Heat
Transfer » p. 89-90, éq. 4 (surface moyenne logarithmique d'un tube), 7
(paroi multicouche) et 9 (coefficient global moyen) ; encrassement : C2 § 7
(résistances SAISIES, jamais supposées : défaut 0, déclaré).

Côté annulaire, la paroi chauffée est le tube intérieur, la paroi extérieure
isolée (G2 Fig. 1, condition 1) ; d_h = D_calandre − d_o. Propriétés à la
température moyenne de chaque courant (G1 § 3.1.3, G2 § 3).

VALIDATION (test/HeatTransfer/test_double_pipe.py, 2026-12-02)
-------------------------------------------------------------
* VDI G2 § 7, Table 2 p. 706 (décane, cas a, l = 18,8 m, paroi à 100 °C) :
  α = 46,9 W/m².K et Q = α π d_i l ΔT_LM = 4 337,8 W retrouvés (côté
  intérieur idéal, paroi sans résistance -- les conditions de l'exemple) ;
* éq. 9 et 4 : composition des résistances vérifiée analytiquement.

PERTES DE CHARGE (2026-12-02) : Δp = ζ (L/d_h) ρ w²/2.
* tube : ζ de Darcy délégué à ``fluids.friction.friction_factor`` (Colebrook
  par Clamond, laminaire 64/Re), rugosité saisie (défaut 0 = lisse, déclaré) ;
* espace annulaire : VDI Heat Atlas L1.2 § 2 (p. 1063-1064) -- laminaire
  ζ = 64/Re*, turbulent ζ = (1,8 log Re* − 1,5)^-2, Re* de G2 éq. 17 ; la
  zone 2 300 < Re < 10^4 n'est couverte par aucune des deux formes : REFUSÉE.
  VALIDATION : 64/Re* est l'écoulement de Poiseuille EXACT de l'espace
  annulaire (identité algébrique vérifiée à 1e-12) ; ξ_ann de l'exemple G2
  § 7 cas b (0,02740) retrouvé.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from HeatTransfer.PipeFlowVDI import nu_annulus, nu_tube
from ThermodynamicCycles.References import cite

CITATION = cite('vdi_heat_atlas_2010', chapter='C2', page='89-90', note='eq. 4, 7, 9')


def ua_from_coefficients(alpha_i, alpha_o, d_i, d_o, L, lambda_wall=None,
                         fouling_i=0.0, fouling_o=0.0):
    """UA (W/K) par l'éq. 9 du VDI C2. ``lambda_wall`` None : paroi sans
    résistance (déclaré). ``alpha`` infini accepté (côté idéal)."""
    if not (0.0 < d_i < d_o) or L <= 0.0:
        raise ValueError("géométrie : 0 < d_i < d_o et L > 0 requis")
    A_i, A_o = math.pi * d_i * L, math.pi * d_o * L
    r = 0.0
    for alpha, A in ((alpha_i, A_i), (alpha_o, A_o)):
        if alpha <= 0.0:
            raise ValueError("coefficient d'échange <= 0")
        if not math.isinf(alpha):
            r += 1.0 / (alpha * A)
    r += fouling_i / A_i + fouling_o / A_o
    if lambda_wall is not None:
        if lambda_wall <= 0.0:
            raise ValueError("conductivité de paroi <= 0")
        r += math.log(d_o / d_i) / (2.0 * math.pi * lambda_wall * L)   # éq. 4 et 7
    return 1.0 / r if r > 0.0 else math.inf


@dataclass
class FluidProps:
    """Propriétés d'un courant à sa température moyenne (SI)."""
    m_dot: float          # kg/s
    rho: float            # kg/m3
    mu: float             # Pa.s
    k: float              # W/m.K
    cp: float             # J/kg.K
    Pr_w: float = None    # Prandtl à la paroi (liquides), optionnel

    @property
    def Pr(self):
        return self.mu * self.cp / self.k


@dataclass
class DoublePipe:
    """Double tube : tube intérieur d_i/d_o, calandre de diamètre intérieur D, longueur L."""
    d_i: float
    d_o: float
    D: float
    L: float
    lambda_wall: float = None
    fouling_i: float = 0.0
    fouling_o: float = 0.0

    def alpha_tube(self, f: FluidProps):
        Re = 4.0 * f.m_dot / (math.pi * self.d_i * f.mu)
        return nu_tube(Re, f.Pr, self.d_i / self.L, f.Pr_w) * f.k / self.d_i

    def alpha_annulus(self, f: FluidProps):
        if self.D <= self.d_o:
            raise ValueError("calandre : D > d_o requis")
        dh = self.D - self.d_o
        Re = 4.0 * f.m_dot / (math.pi * (self.D + self.d_o) * f.mu)
        return nu_annulus(Re, f.Pr, self.d_o / self.D, dh / self.L, 'interieure', f.Pr_w) * f.k / dh

    def UA(self, tube: FluidProps, annulus: FluidProps):
        return ua_from_coefficients(self.alpha_tube(tube), self.alpha_annulus(annulus),
                                    self.d_i, self.d_o, self.L, self.lambda_wall,
                                    self.fouling_i, self.fouling_o)


def _zeta_annulus(Re, a):
    """Coefficient de Darcy de l'espace annulaire, VDI L1.2 § 2 (Re* : G2 éq. 17)."""
    re_star = Re * ((1.0 + a * a) * math.log(a) + (1.0 - a * a)) / ((1.0 - a) ** 2 * math.log(a))
    if Re <= 2300.0:
        return 64.0 / re_star
    if Re >= 1.0e4:
        return (1.8 * math.log10(re_star) - 1.5) ** -2
    from HeatTransfer.PipeFlowVDI import VDIRangeError
    raise VDIRangeError("espace annulaire : Re = %.0f dans 2 300-10^4, non couvert par "
                        "le VDI L1.2 (ni laminaire ni turbulent)" % Re)


def dp_tube(geom, f: FluidProps, roughness=0.0):
    """Perte de charge du tube intérieur (Pa)."""
    from fluids.friction import friction_factor
    A = math.pi * geom.d_i ** 2 / 4.0
    w = f.m_dot / (f.rho * A)
    Re = f.rho * w * geom.d_i / f.mu
    zeta = friction_factor(Re, eD=roughness / geom.d_i)
    return zeta * geom.L / geom.d_i * f.rho * w * w / 2.0


def dp_annulus(geom, f: FluidProps):
    """Perte de charge de l'espace annulaire (Pa), VDI L1.2 § 2."""
    dh = geom.D - geom.d_o
    A = math.pi * (geom.D ** 2 - geom.d_o ** 2) / 4.0
    w = f.m_dot / (f.rho * A)
    Re = f.rho * w * dh / f.mu
    return _zeta_annulus(Re, geom.d_o / geom.D) * geom.L / dh * f.rho * w * w / 2.0
