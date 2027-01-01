# -*- coding: utf-8 -*-
"""Conduite gaz-liquide SANS changement de phase : air et eau, gaz et huile (COMPORTEMENT).

    dP = frottement (corrélation de ``fluids.two_phase``) + [eps rho_G + (1 - eps) rho_L] g L sin(angle)

eps : taux de vide de ``fluids.two_phase_voidage``, calculé à toute pente, horizontale comprise : aucune des quatre
corrélations proposées ne dépend de la pente. « Rouhani 2 » (défaut) est la forme de VDI L2.1, Table 1, p. 1121
(C0 = 1 + 0,2 (1 - x) (g d)^0,25 rho_L^0,5 / G^0,5 ; u_gj = 1,18 [g sigma (rho_L - rho_G)]^0,25 (1 - x)/rho_L^0,5),
donnée pour « tubes and ducts », G > 250 kg/m2/s, sans condition d'orientation ; ``fluids`` la reprend de Woldesemayat et
Ghajar 2007, « Comparison of void fraction correlations for different flow patterns in horizontal and upward inclined
pipes » (article cité par VDI p. 1120, non relu ici). À l'horizontale eps n'entre pas dans dP.
Les deux Rouhani demandent ``sigma`` : port de liquide raccordé, elle est calculée ; sans raccord et sans ``sigma``, une
conduite horizontale est calculée quand même, ``voidage`` reste vide et ``warning`` le dit (une conduite inclinée est
refusée, comme avant). Avec ``C_chisholm`` donné, le frottement vient de
Chisholm 1967, éq. 55 :

    phi_L² = 1 + C/X + 1/X²      dP = phi_L² dP_L      X² = dP_L/dP_G      (chaque phase seule dans le tube)
    C = 20 turbulent-turbulent, 12 liquide laminaire, 10 gaz laminaire, 5 laminaire-laminaire

Un fluide pur en équilibre (vapeur humide, frigorigène) se vaporise en route : prendre ``StraightPipe``.

SOURCES (``references()``) : Chisholm 1967 ; VDI Heat Atlas 2010, L2.1 et L2.2.

VALIDATION (test/Reference/test_vb144_two_phase_and_refrigerant.py), calculé / publié
    Chisholm 1967, Table 5, p. 1776, phi_L à X = 0,1 / 1 / 10 / 100 :
        C = 20 : 17,35 4,69 1,74 1,10 / 17,3 4,7 1,73 1,10 ;    C = 12 : 14,87 3,74 1,49 1,06 / 14,9 3,75 1,49 1,06
        C = 10 : 14,18 3,46 1,42 1,05 / 14,1 3,47 1,42 1,05 ;   C = 5 : 12,29 2,65 (1,23) 1,03 / 12,3 2,65 (*) 1,03
        (*) la table imprime 12,3 pour X = 10 : erreur d'impression.
    VDI L2.1, Example 1, p. 1121 (air-eau, d 20 mm, 0,001 + 0,1 kg/s) : taux de vide (Rouhani 2) 0,703 / 0,70 ;
        statique sur 0,5 m 1 457 / 1 473 Pa (la source arrondit eps à 0,7).
    VDI L2.2, Example 1, p. 1128 (R-12, DN 150 vertical, 10 m, 13 kg/s, x 0,02), ÉCART DÉCLARÉ :
        perte totale 60 800 Pa publiée ; calculé 58 950 (Chisholm + Smith, -3,1 %) ; frottement 1 281 / 1 550 Pa
        (-17 %), Friedel 1 085 Pa ; taux de vide 0,601 / 0,59 (la source suit Ahmad, absent de ``fluids``).

LIMITES
    * Propriétés constantes sur la longueur, phases à la même pression ; sans terme d'accélération.
    * « Rouhani 2 » hors de G > 250 kg/m2/s (VDI L2.1, Table 1) : calculé, signalé dans ``warning``. VDI, p. 1120 :
      aux faibles débits surfaciques, en écoulement descendant, à contre-courant ou en grande section, préférer
      Chexal-Lellouche (absent de ``fluids``).
    * Dispersion usuelle de ces corrélations : plusieurs dizaines de pour cent ; comparer plusieurs méthodes.
"""
import math

import fluids
from fluids.two_phase import two_phase_dP
from fluids.two_phase_voidage import liquid_gas_voidage

from ThermodynamicCycles._interface_model import InterfaceModel, prop
from ThermodynamicCycles.results_frame import vider_si_refus

G = 9.80665
NEED_SIGMA = {'Friedel', 'Kim_Mudawar'}
VOIDAGE_NEED_SIGMA = {'Rouhani 1', 'Rouhani 2'}
#: VDI Heat Atlas 2010, L2.1, Table 1, p. 1121 : domaine de la corrélation de Rouhani, débit surfacique en kg/m2/s
ROUHANI_G_MIN = 250.0


class Object(InterfaceModel):
    INTERFACE = {
        'titre': 'Conduite gaz-liquide',
        'entrees': ['Gas_Inlet', 'Liquid_Inlet'], 'sorties': ['Gas_Outlet', 'Liquid_Outlet'],
        'parametres': [
            {'k': 'D', 'l': 'Diamètre intérieur', 'u': 'm', 'defaut': None},
            {'k': 'L', 'l': 'Longueur', 'u': 'm', 'defaut': None},
            {'k': 'angle', 'l': 'Pente (90 : vertical montant)', 'u': '°', 'defaut': 0.0},
            {'k': 'roughness', 'l': 'Rugosité', 'u': 'm', 'defaut': 0.0},
            {'k': 'C_chisholm', 'l': 'Constante C de Chisholm donnée', 'u': '', 'defaut': None},
            {'k': 'm_gas', 'l': 'Débit de gaz (sans raccord)', 'u': 'kg/s', 'defaut': None},
            {'k': 'rho_gas', 'l': 'Masse volumique du gaz (sans raccord)', 'u': 'kg/m3', 'defaut': None},
            {'k': 'mu_gas', 'l': 'Viscosité du gaz (sans raccord)', 'u': 'Pa.s', 'defaut': None},
            {'k': 'm_liquid', 'l': 'Débit de liquide (sans raccord)', 'u': 'kg/s', 'defaut': None},
            {'k': 'rho_liquid', 'l': 'Masse volumique du liquide (sans raccord)', 'u': 'kg/m3', 'defaut': None},
            {'k': 'mu_liquid', 'l': 'Viscosité du liquide (sans raccord)', 'u': 'Pa.s', 'defaut': None},
            {'k': 'sigma', 'l': 'Tension superficielle', 'u': 'N/m', 'defaut': None},
        ],
        'choix': [
            {'k': 'method', 'l': 'Frottement',
             'options': ['Lockhart_Martinelli', 'Friedel', 'Chisholm', 'Baroczy_Chisholm', 'Muller_Steinhagen_Heck',
                         'Gronnerud', 'Theissing', 'Kim_Mudawar'], 'defaut': 'Lockhart_Martinelli'},
            {'k': 'voidage_method', 'l': 'Taux de vide', 'options': ['Smith', 'Rouhani 1', 'Rouhani 2', 'homogeneous'],
             'defaut': 'Rouhani 2'},
        ],
        'resultats': [
            {'k': 'dP', 'l': 'Perte de charge totale', 'u': 'Pa'},
            {'k': 'dP_friction', 'l': 'Perte par frottement', 'u': 'Pa'},
            {'k': 'dP_static', 'l': 'Hauteur statique', 'u': 'Pa'},
            {'k': 'dP_liquid', 'l': 'Frottement du liquide seul', 'u': 'Pa'},
            {'k': 'X', 'l': 'Paramètre de Lockhart-Martinelli X', 'u': ''},
            {'k': 'phi_L', 'l': 'Multiplicateur phi_L', 'u': ''},
            {'k': 'quality', 'l': 'Titre massique en gaz', 'u': ''},
            {'k': 'voidage', 'l': 'Taux de vide', 'u': ''},
            {'k': 'v_gas', 'l': 'Vitesse superficielle du gaz', 'u': 'm/s'},
            {'k': 'v_liquid', 'l': 'Vitesse superficielle du liquide', 'u': 'm/s'},
            {'k': 'warning', 'l': 'Avertissement', 'u': ''},
        ],
        'exemple_entrees': [{'fluide': 'Air', 'debit_kg_s': 0.05, 't_c': 20.0, 'p_bar': 3.0},
                            {'fluide': 'Water', 'debit_kg_s': 1.0, 't_c': 20.0, 'p_bar': 3.0}],
    }

    def _phase(self, port, suffix):
        """(débit, masse volumique, viscosité) : port raccordé, sinon champs."""
        if port.F is None:
            self._positive('m_' + suffix, 'rho_' + suffix, 'mu_' + suffix)
            return getattr(self, 'm_' + suffix), getattr(self, 'rho_' + suffix), getattr(self, 'mu_' + suffix)
        if not port.F > 0:
            raise ValueError("débit de %s nul : conduite monophasique, prendre StraightPipe" % suffix)
        return (port.F,) + tuple(prop(k, 'P', port.P, 'H', port.h, port.fluid) for k in 'DV')

    def _sigma(self):
        a = self.Liquid_Inlet
        if self.sigma is not None or a.F is None:
            self._positive('sigma')
            return self.sigma
        return prop('I', 'T', prop('T', 'P', a.P, 'H', a.h, a.fluid), 'Q', 0, a.fluid)

    @vider_si_refus
    def calculate(self):
        self._start()
        self._positive('D', 'L')
        self._not_negative('roughness')
        if not -90 <= self.angle <= 90:
            raise ValueError("pente entre -90 et 90° attendue")
        g, liq = self.Gas_Inlet, self.Liquid_Inlet
        if g.F is not None and liq.F is not None and abs(g.P - liq.P) > 0.01 * max(g.P, liq.P):
            raise ValueError("pressions du gaz (%.4g Pa) et du liquide (%.4g Pa) différentes de plus de 1 %%"
                             % (g.P, liq.P))
        mg, rho_g, mu_g = self._phase(g, 'gas')
        ml, rho_l, mu_l = self._phase(liq, 'liquid')
        if rho_l <= rho_g:
            raise ValueError("liquide plus léger que le gaz : débits ou masses volumiques inversés")
        D, L, m, x = self.D, self.L, mg + ml, mg / (mg + ml)
        area = math.pi * D * D / 4
        self.quality, self.v_gas, self.v_liquid = x, mg / (rho_g * area), ml / (rho_l * area)

        def alone(v, rho, mu):
            f = fluids.friction_factor(Re=rho * v * D / mu, eD=self.roughness / D)
            return f * L / D * rho * v * v / 2

        self.dP_liquid = alone(self.v_liquid, rho_l, mu_l)
        self.X = math.sqrt(self.dP_liquid / alone(self.v_gas, rho_g, mu_g))
        if self.C_chisholm is not None:
            self._positive('C_chisholm')
            self.dP_friction = self.dP_liquid * (1 + self.C_chisholm / self.X + 1 / self.X ** 2)
        else:
            sigma = self._sigma() if self.method in NEED_SIGMA else None
            self.dP_friction = two_phase_dP(m=m, x=x, rhol=rho_l, D=D, L=L, rhog=rho_g, mul=mu_l, mug=mu_g,
                                            sigma=sigma, roughness=self.roughness, Method=self.method)
        self.phi_L = math.sqrt(self.dP_friction / self.dP_liquid)
        notes = []
        need_sigma = self.voidage_method in VOIDAGE_NEED_SIGMA
        if need_sigma and not self.angle and self.sigma is None and liq.F is None:
            # horizontale : le taux de vide n'entre pas dans dP ; on ne refuse pas la conduite faute de sigma
            notes.append("taux de vide non calculé : « %s » demande la tension superficielle (sigma) ; sans effet sur la "
                         "perte de charge d'une conduite horizontale" % self.voidage_method)
        else:
            self.voidage = liquid_gas_voidage(x, rho_l, rho_g, D=D, m=m, mul=mu_l, mug=mu_g,
                                              sigma=self._sigma() if need_sigma else None, Method=self.voidage_method)
            if self.voidage_method == 'Rouhani 2' and not m / area > ROUHANI_G_MIN:
                notes.append("taux de vide « Rouhani 2 » hors domaine : débit surfacique %.4g kg/m2/s, donné pour plus "
                             "de %g (VDI L2.1, Table 1)" % (m / area, ROUHANI_G_MIN))
        if self.angle:
            eps = self.voidage
            self.dP_static = (eps * rho_g + (1 - eps) * rho_l) * G * L * math.sin(math.radians(self.angle))
        else:
            self.dP_static = 0.0
        self.warning = ' ; '.join(notes)
        self.dP = self.dP_friction + self.dP_static
        for a, b in ((g, self.Gas_Outlet), (liq, self.Liquid_Outlet)):
            if a.F is None:
                continue
            if a.P - self.dP <= 0:
                raise ValueError("perte de charge %.4g Pa supérieure à la pression d'entrée" % self.dP)
            b.fluid, b.F, b.P, b.h = a.fluid, a.F, a.P - self.dP, a.h
        self._publish()


def references():
    from ThermodynamicCycles.References import cite
    return [cite('chisholm_1967', page='1776', note='éq. 55, Tables 4 et 5'),
            cite('vdi_heat_atlas_2010', section='L2.1 et L2.2', page='1121 et 1128', note='Examples 1'),
            cite('vdi_heat_atlas_2010', section='L2.1', table='1', page='1120 et 1121',
                 note='taux de vide de Rouhani : tubes et conduites, G > 250 kg/m2/s, sans condition de pente')]
