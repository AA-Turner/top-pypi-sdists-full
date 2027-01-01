# -*- coding: utf-8 -*-
"""Compresseur a pistons semi-empirique de Winandy (debit, puissance et
temperature de refoulement a toute charge).

    Inlet (aspiration) --> |COMPRESSEUR| --> Outlet (refoulement a P_out)

SOURCE : E. Winandy, C. Saavedra O., J. Lebrun, *Simplified modelling of an
open-type reciprocating compressor*, Int. J. Therm. Sci. 41 (2002) 183-192
(`winandy_2002`), section 4 p. 188-189 :

* laminage a l'aspiration (eq. 5, 6) : M = (pi d^2/4) sqrt(2 dP rho_su),
  d = delta_su Vs^(1/3), detente isenthalpique su -> su1 ;
* rechauffement su1 -> su2 par une paroi fictive isotherme t_w (eq. 8-10) ;
* re-expansion de l'espace mort (eq. 12, 13) : M v_su2 / N = Vs - Cf Vs (v_su2/v_ex2 - 1) ;
* compression ISENTROPIQUE su2 -> ex2 jusqu'a P_out + dP_ex (eq. 14) ;
* refroidissement ex2 -> ex1 vers la paroi, puis detente isenthalpique a P_out ;
* bilan de la paroi (eq. 7, 11) : W_loss + Q_ex - Q_su - AU_amb (t_w - t_amb) = 0 ;
* puissance (eq. 15-17) : W_sh = W_in + alpha W_in + W_loss0 (N/N0)^2.

Inconnues : debit M et temperature de paroi t_w (``scipy.optimize.fsolve`` ;
statut de convergence MESURE, residus publies). Proprietes : ``ThermoPropsSI``
(CoolProp). Parametres : DONNEES du compresseur, sans defaut ; ceux identifies
par l'article (p. 189-190 : Vs 710 cm3, Cf 4 %, delta_su 0,14, dP_ex =
1 + 3 (M/0,2)^2 bar, AU_su 10, AU_ex 13, AU_amb 12 W/K, W_loss0 200 W,
alpha 0,4, N0 10 s-1, R-12) sont dans ``PARAMETRES_WINANDY_2002``.

VALIDATION (test/ThermodynamicCycles/Compressor/test_compresseur_winandy.py, 2026-12-02)
-------------------------------------------------------------------------------------
Les 25 essais de la Table 1 p. 187 avec les parametres identifies :
* debit : -13,4 a +5,3 % (article : -6 a +6 %, un point a 10 %) ;
* puissance a l'arbre : -3,3 a +13,8 % (article : -7 a +3 %, deux points a
  faible charge jusqu'a 17 %) ;
* temperature de refoulement : -3,1 a +4,7 K (article : -3 a +6 K).
ECART DOCUMENTE, NON CORRIGE : memes points faibles que l'article (C1 a fort
debit, A9-A10 a faible puissance), mais puissance decalee d'environ +5 %
en moyenne. Causes possibles : proprietes du R-12 (EES chez les auteurs,
CoolProp ici), detail d'interpretation. Aucun parametre n'a ete reajuste
apres comparaison.
"""
from __future__ import annotations

import math

from scipy.optimize import fsolve

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.References import cite

CITATION = cite('winandy_2002', page='188-190', note='eq. 5-17, parametres identifies')

#: Parametres identifies par l'article (p. 189-190), compresseur ouvert
#: 2 cylindres, R-12. dPex_a / dPex_b en Pa, M_ref en kg/s.
PARAMETRES_WINANDY_2002 = dict(Vs=710e-6, Cf=0.04, delta_su=0.14, AU_su=10.0,
                               AU_ex=13.0, AU_amb=12.0, W_loss0=200.0, alpha=0.4,
                               N0=10.0, dPex_a=1e5, dPex_b=3e5, M_ref=0.2)


class WinandyCompressorError(ValueError):
    """Specification incomplete ou calcul non converge."""


class Object:
    INTERFACE = {'exemple_entrees': [{'fluide': 'R134a', 'debit_kg_s': 0.05, 't_c': 5, 'p_bar': 2}], 'titre': 'Compresseur à pistons (Winandy)', 'entrees': ['Inlet'], 'sorties': ['Outlet'], 'parametres': [{'k': 'P_out', 'l': 'Pression de refoulement', 'u': 'Pa', 'defaut': 960000.0}, {'k': 'N', 'l': 'Vitesse de rotation', 'u': 'tr/s', 'defaut': 6.1}, {'k': 'T_amb', 'l': 'Température ambiante', 'u': 'K', 'defaut': 296.75}, {'k': 'Vs', 'l': 'Cylindrée', 'u': 'm³', 'defaut': 0.00071}, {'k': 'Cf', 'l': 'Fraction d’espace mort', 'u': '', 'defaut': 0.04}, {'k': 'delta_su', 'l': 'Coefficient de diamètre d’aspiration', 'u': '', 'defaut': 0.14}, {'k': 'AU_su', 'l': 'Conductance à l’aspiration', 'u': 'W/K', 'defaut': 10.0}, {'k': 'AU_ex', 'l': 'Conductance au refoulement', 'u': 'W/K', 'defaut': 13.0}, {'k': 'AU_amb', 'l': 'Conductance vers l’ambiance', 'u': 'W/K', 'defaut': 12.0}, {'k': 'W_loss0', 'l': 'Pertes mécaniques à N0', 'u': 'W', 'defaut': 200.0}, {'k': 'alpha', 'l': 'Coefficient de pertes électromécaniques', 'u': '', 'defaut': 0.4}, {'k': 'N0', 'l': 'Vitesse de référence', 'u': 'tr/s', 'defaut': 10.0}, {'k': 'dPex_a', 'l': 'Perte de charge refoulement (terme constant)', 'u': 'Pa', 'defaut': 100000.0}, {'k': 'dPex_b', 'l': 'Perte de charge refoulement (terme en débit²)', 'u': 'Pa', 'defaut': 300000.0}, {'k': 'M_ref', 'l': 'Débit de référence', 'u': 'kg/s', 'defaut': 0.2}], 'choix': [], 'resultats': [{'k': 'M', 'l': 'Débit massique', 'u': 'kg/s'}, {'k': 'W_sh', 'l': 'Puissance à l’arbre', 'u': 'W'}, {'k': 'W_in', 'l': 'Puissance interne de compression', 'u': 'W'}, {'k': 'W_loss', 'l': 'Pertes mécaniques', 'u': 'W'}, {'k': 'T_out', 'l': 'Température de refoulement', 'u': 'K'}, {'k': 'T_wall', 'l': 'Température de paroi fictive', 'u': 'K'}, {'k': 'Q_amb', 'l': 'Chaleur cédée à l’ambiance', 'u': 'W'}]}

    def __init__(self):
        self.Timestamp = None
        self.Inlet = FluidPort()
        self.Outlet = FluidPort()
        # donnees (sans defaut)
        self.P_out = None              # Pa
        self.N = None                  # tr/s
        self.T_amb = None              # K
        self.Vs = self.Cf = self.delta_su = None
        self.AU_su = self.AU_ex = self.AU_amb = None
        self.W_loss0 = self.alpha = self.N0 = None
        self.dPex_a = self.dPex_b = self.M_ref = None
        # resultats
        self.M = self.W_sh = self.W_in = self.W_loss = None
        self.T_wall = self.Q_amb = None
        self.dP_su = self.dP_ex = None
        self.T_out = None
        self.status = 'unknown'
        self.residual = None

    def set_parameters(self, **params):
        for k, v in params.items():
            if not hasattr(self, k):
                raise WinandyCompressorError("parametre inconnu %r" % k)
            setattr(self, k, v)
        return self

    def _etats(self, M, Tw):
        f, Psu, hsu = self.Inlet.fluid, self.Inlet.P, self.Inlet.h
        rho = ThermoPropsSI('D', 'P', Psu, 'H', hsu, f)
        d = self.delta_su * self.Vs ** (1.0 / 3.0)
        A = math.pi * d * d / 4.0
        dPsu = (M / A) ** 2 / (2.0 * rho)
        Psu1 = Psu - dPsu
        Tsu1 = ThermoPropsSI('T', 'P', Psu1, 'H', hsu, f)
        cp = ThermoPropsSI('C', 'P', Psu1, 'H', hsu, f)
        Tsu2 = Tsu1 + (1.0 - math.exp(-self.AU_su / (M * cp))) * (Tw - Tsu1)
        hsu2 = ThermoPropsSI('H', 'P', Psu1, 'T', Tsu2, f)
        ssu2 = ThermoPropsSI('S', 'P', Psu1, 'T', Tsu2, f)
        vsu2 = 1.0 / ThermoPropsSI('D', 'P', Psu1, 'T', Tsu2, f)
        dPex = self.dPex_a + self.dPex_b * (M / self.M_ref) ** 2
        Pex2 = self.P_out + dPex
        hex2 = ThermoPropsSI('H', 'P', Pex2, 'S', ssu2, f)
        vex2 = 1.0 / ThermoPropsSI('D', 'P', Pex2, 'S', ssu2, f)
        Tex2 = ThermoPropsSI('T', 'P', Pex2, 'S', ssu2, f)
        cpe = ThermoPropsSI('C', 'P', Pex2, 'H', hex2, f)
        Tex1 = Tex2 - (1.0 - math.exp(-self.AU_ex / (M * cpe))) * (Tex2 - Tw)
        hex1 = ThermoPropsSI('H', 'P', Pex2, 'T', Tex1, f)
        M_vol = self.N * (self.Vs - self.Cf * self.Vs * (vsu2 / vex2 - 1.0)) / vsu2
        W_in = M * (hex2 - hsu2)
        W_loss = self.alpha * W_in + self.W_loss0 * (self.N / self.N0) ** 2
        Q_ex, Q_su = M * (hex2 - hex1), M * (hsu2 - hsu)
        Q_amb = self.AU_amb * (Tw - self.T_amb)
        return dict(res=[(M_vol - M) / M, (W_loss + Q_ex - Q_su - Q_amb) / max(W_in, 1.0)],
                    W_in=W_in, W_loss=W_loss, Q_amb=Q_amb, dPsu=dPsu, dPex=dPex, hex1=hex1)

    def calculate(self, tol=1e-9):
        manquants = [k for k in ('P_out', 'N', 'T_amb', 'Vs', 'Cf', 'delta_su', 'AU_su',
                                 'AU_ex', 'AU_amb', 'W_loss0', 'alpha', 'N0', 'dPex_a',
                                 'dPex_b', 'M_ref') if getattr(self, k) is None]
        if manquants:
            raise WinandyCompressorError("Winandy : a specifier : %s" % ", ".join(manquants))
        if None in (self.Inlet.P, self.Inlet.h, self.Inlet.fluid):
            raise WinandyCompressorError("Winandy : etat d'aspiration requis")
        if self.P_out <= self.Inlet.P:
            raise WinandyCompressorError("P_out doit depasser la pression d'aspiration")
        f, Psu, hsu = self.Inlet.fluid, self.Inlet.P, self.Inlet.h
        T_su = ThermoPropsSI('T', 'P', Psu, 'H', hsu, f)
        rho = ThermoPropsSI('D', 'P', Psu, 'H', hsu, f)
        M0 = 0.8 * self.N * self.Vs * rho
        x, info, ier, msg = fsolve(lambda v: self._etats(v[0], v[1])['res'],
                                   [M0, T_su + 20.0], full_output=True, xtol=tol)
        e = self._etats(x[0], x[1])
        self.residual = max(abs(r) for r in e['res'])
        self.status = 'converged' if (ier == 1 and self.residual < 1e-6) else 'not_converged'
        if self.status != 'converged':
            raise WinandyCompressorError("Winandy : pas de convergence (%s ; residu %.2e)"
                                         % (msg, self.residual))
        self.M, self.T_wall = float(x[0]), float(x[1])
        self.W_in, self.W_loss, self.Q_amb = e['W_in'], e['W_loss'], e['Q_amb']
        self.W_sh = self.W_in + self.W_loss
        self.dP_su, self.dP_ex = e['dPsu'], e['dPex']
        self.Outlet.fluid, self.Outlet.F = f, self.M
        self.Outlet.P, self.Outlet.h = self.P_out, e['hex1']
        self.T_out = ThermoPropsSI('T', 'P', self.P_out, 'H', e['hex1'], f)
        self.Inlet.F = self.M
        return self
