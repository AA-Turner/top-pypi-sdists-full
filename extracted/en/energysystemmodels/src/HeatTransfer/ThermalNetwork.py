# -*- coding: utf-8 -*-
"""Port de chaleur et réseau de résistances thermiques.

Pendant thermique de ``FluidPort`` / ``Fluid_connect`` :

* ``HeatPort`` porte la température de surface ``T`` (K, comme ``FluidPort.T``) et
  le flux ``Q`` (W), **positif quand il entre dans le composant** (convention du
  port de chaleur de Modelica).
* ``Heat_connect(a, b)`` relie deux ports : ils partagent la même température et
  leurs flux s'équilibrent (somme nulle à la jonction).
* Éléments à deux ports (``port_a``, ``port_b``) : ``ConductionLayer`` (plane),
  ``CylindricalLayer``, ``Convection``, ``Resistance``, ``SurfaceResistance``,
  ``Radiation``, ``ExteriorSurfaceConvection`` (vent) ; conditions aux limites à un port : ``FixedTemperature``,
  ``FixedHeatFlow``. Un équipement peut aussi imposer la température de son
  propre port (``HeatPort.T_imposed``).

Pourquoi un RÉSEAU et pas une propagation de nœud en nœud : dans une résistance,
``Q = (T_a - T_b) / R`` dépend des deux bouts à la fois. Aucune couche ne connaît
son flux sans les autres. ``ThermalNetwork`` résout donc tout l'îlot d'un coup :
températures des jonctions inconnues, somme des flux nulle à chaque jonction
(loi des nœuds), méthode de Newton. Linéaire en conduction et convection à
coefficient donné, non linéaire en rayonnement. Le statut est **mesuré** : résidu
calculé à chaque itération, ``converged`` seulement s'il passe sous la tolérance.

Les matériaux et la lame d'air réutilisent ``HeatTransfer.CompositeWall``
(``MATERIALS``, ``resistance_lame_air``) ; la constante de Stefan-Boltzmann vient
de ``scipy.constants`` (CODATA). Rien n'est recopié.

Validation (``test/HeatTransfer/test_thermal_network.py``) : le réseau retrouve
``CompositeWall`` (flux et températures d'interface) et ``PipeInsulationAnalysis``
(film intérieur, tube et isolant cylindriques, convection et rayonnement en
parallèle) à leurs propres coefficients.
"""
from __future__ import annotations

import math
from typing import Dict, Iterable, List, Optional

import numpy as np

KELVIN = 273.15


class ThermalNetworkError(ValueError):
    """Réseau thermique mal posé (pas de température imposée, conflit, élément invalide)."""


class ThermalNetworkConvergenceError(ThermalNetworkError):
    """Newton n'a pas atteint la tolérance : le résidu mesuré est donné."""


# ---------------------------------------------------------------------------
# Port et connexion
# ---------------------------------------------------------------------------

class HeatPort:
    """Port de chaleur : ``T`` (K) et ``Q`` (W, positif entrant dans ``owner``)."""

    def __init__(self, owner=None, name="port"):
        self.owner = owner
        self.name = name
        self.T = None
        self.Q = None
        self.T_imposed = None          # K : température imposée par l'équipement propriétaire
        self.connected: List["HeatPort"] = []

    @property
    def T_degC(self):
        return None if self.T is None else self.T - KELVIN

    def __repr__(self):
        return "HeatPort(%s.%s)" % (type(self.owner).__name__ if self.owner else "-", self.name)


def Heat_connect(a: HeatPort, b: HeatPort):
    """Relie deux ports de chaleur (symétrique, comme une soudure thermique parfaite)."""
    if not isinstance(a, HeatPort) or not isinstance(b, HeatPort):
        raise ThermalNetworkError("Heat_connect relie deux HeatPort.")
    if a is b:
        return
    if b not in a.connected:
        a.connected.append(b)
    if a not in b.connected:
        b.connected.append(a)


# ---------------------------------------------------------------------------
# Éléments
# ---------------------------------------------------------------------------

class ThermalElement:
    """Élément à deux ports. ``heat_flow(Ta, Tb)`` rend (Q_ab, dQ/dTa, dQ/dTb), Q_ab
    étant le flux de ``port_a`` vers ``port_b`` (W), T en kelvins."""

    def __init__(self):
        self.port_a = HeatPort(self, "port_a")
        self.port_b = HeatPort(self, "port_b")
        self.Q_W = None            # flux de a vers b après résolution
        self.Ta_degC = None
        self.Tb_degC = None

    @property
    def ports(self):
        return (self.port_a, self.port_b)

    def heat_flow(self, Ta, Tb):            # pragma: no cover - abstraite
        raise NotImplementedError

    @property
    def R_K_W(self):
        """Résistance (K/W) ; pour un élément non linéaire, valeur sécante au point résolu."""
        g = getattr(self, "conductance_W_K", None)
        if g:
            return 1.0 / g
        if self.Q_W and self.Ta_degC is not None and self.Tb_degC is not None:
            return (self.Ta_degC - self.Tb_degC) / self.Q_W
        return None

    def _post(self, Ta, Tb):
        self.Q_W = self.heat_flow(Ta, Tb)[0]
        self.Ta_degC, self.Tb_degC = Ta - KELVIN, Tb - KELVIN


class _Linear(ThermalElement):
    conductance_W_K = None

    def check(self):
        g = self.conductance_W_K
        if g is None or not math.isfinite(g) or g <= 0:
            raise ThermalNetworkError("%s : conductance non positive (%r W/K)." % (type(self).__name__, g))

    def heat_flow(self, Ta, Tb):
        g = self.conductance_W_K
        return g * (Ta - Tb), g, -g


class Resistance(_Linear):
    """Résistance donnée (K/W)."""

    def __init__(self, R_K_W):
        super().__init__()
        self.R = float(R_K_W)

    @property
    def conductance_W_K(self):
        return 1.0 / self.R if self.R > 0 else None


class SurfaceResistance(_Linear):
    """Résistance surfacique (m².K/W) sur une aire (m²) : contact, enduit, R donné par m².

    VALIDATION
    ----------
    Çengel & Ghajar 2015, ch. 3 (``cengel_2015``),
    test/Reference/test_vb179_resistances_surfaciques_cengel.py (25/12/2026, VB179), calculé / publié :
    * Example 3-4 p. 155 (contact de 11 000 W/m2.K entre plaques d'aluminium) : 0,909e-4 m2.K/W,
      épaisseur équivalente 2,155 / 2,15 cm ;
    * Example 3-5 p. 156-157 (transistor sur plaque de cuivre, interface de 8 cm2 à 42 000 W/m2.K en
      série avec ``ConductionLayer`` et ``Convection``) : 12,40 / 12,4 W, saut à l'interface 0,369 / 0,37 °C ;
    * Examples 3-18 et 3-20 p. 203-206 (valeurs R de la Table 3-8, deux chaînes parallèles d'aires 0,75 et
      0,25 puis 0,80 et 0,20) : U 0,4494 / 0,449 W/m2.K, R 2,225 / 2,23 m2.°C/W, 1 078,6 / 1 078 W ;
      U 0,1182 / 0,118, R 8,462 / 8,46 (h.ft2.°F/Btu).
    ERREURS DE L'OUVRAGE montrées par le même test : Example 3-21 p. 207, U entre chevrons imprimé 0,292
    pour 1/3,39 = 0,295, d'où R = 3,85 imprimé pour 3,81 ; Example 3-19 p. 205, les couches sont ajoutées
    à la valeur R globale (2,98, + 34 %) alors que la méthode des chemins parallèles de l'Example 3-18
    donne 3,09 (+ 38,8 %)."""

    def __init__(self, R_m2K_W, area):
        super().__init__()
        self.R_m2K_W, self.area = float(R_m2K_W), float(area)

    @property
    def conductance_W_K(self):
        return self.area / self.R_m2K_W if self.R_m2K_W > 0 else None


class ConductionLayer(_Linear):
    """Couche plane : R = e / (λ A). ``material`` reprend ``CompositeWall.MATERIALS`` ;
    ``material='Air'`` = lame d'air non ventilée (``resistance_lame_air``)."""

    def __init__(self, thickness, area, conductivity=None, material=None):
        super().__init__()
        from HeatTransfer.CompositeWall import Object as _Wall, resistance_lame_air
        self.thickness, self.area, self.material = float(thickness), float(area), material
        if material == 'Air':
            self.R_m2K_W = resistance_lame_air(self.thickness)
            self.conductivity = None
        else:
            if material:
                conductivity = _Wall.MATERIALS.get(material)
                if conductivity is None:
                    raise ThermalNetworkError("Matériau '%s' absent de CompositeWall.MATERIALS." % material)
            if conductivity is None:
                raise ThermalNetworkError("Couche plane : conductivité ou matériau requis.")
            self.conductivity = float(conductivity)
            self.R_m2K_W = self.thickness / self.conductivity

    @property
    def conductance_W_K(self):
        return self.area / self.R_m2K_W if self.R_m2K_W > 0 else None


class CylindricalLayer(_Linear):
    """Couche cylindrique (tube, isolant) : R = ln(d_out / d_in) / (2 π λ L)."""

    def __init__(self, d_in, d_out, conductivity, length):
        super().__init__()
        self.d_in, self.d_out = float(d_in), float(d_out)
        self.conductivity, self.length = float(conductivity), float(length)
        if not 0 < self.d_in < self.d_out:
            raise ThermalNetworkError("Couche cylindrique : 0 < d_in < d_out attendu.")

    @property
    def conductance_W_K(self):
        return 2 * math.pi * self.conductivity * self.length / math.log(self.d_out / self.d_in)


class Convection(_Linear):
    """Échange convectif à coefficient donné : Q = h A (Ta - Tb)."""

    def __init__(self, h, area):
        super().__init__()
        self.h, self.area = float(h), float(area)

    @property
    def conductance_W_K(self):
        return self.h * self.area


#: Petit objet dans une grande enceinte (Cengel & Ghajar 2015, Table 13-3, éq. 13-37).
CITATION_RAYONNEMENT_ENCEINTE = None
#: Enceinte à deux surfaces grises, diffuses, opaques (éq. 13-36, p. 788 ;
#: contrôle : Exemple 13-7, plaques 800 K / 500 K, ε 0,2 / 0,7 -> 3 625 W/m²).
CITATION_RAYONNEMENT_DEUX_SURFACES = None


def _citations():
    global CITATION_RAYONNEMENT_ENCEINTE, CITATION_RAYONNEMENT_DEUX_SURFACES
    if CITATION_RAYONNEMENT_DEUX_SURFACES is None:
        from ThermodynamicCycles.References import cite
        CITATION_RAYONNEMENT_ENCEINTE = cite(
            'cengel_2015', chapter=13, table='13-3', page=789,
            note="petit objet dans une grande cavité : Q = A1 eps1 sigma (T1^4 - T2^4), éq. 13-37")
        CITATION_RAYONNEMENT_DEUX_SURFACES = cite(
            'cengel_2015', chapter=13, section='éq. 13-36', page=788,
            note="Q12 = sigma (T1^4 - T2^4) / [(1-e1)/(A1 e1) + 1/(A1 F12) + (1-e2)/(A2 e2)]")
    return CITATION_RAYONNEMENT_ENCEINTE, CITATION_RAYONNEMENT_DEUX_SURFACES


class Radiation(ThermalElement):
    """Rayonnement d'une surface grise (``port_a``) vers une grande enceinte (``port_b``) :
    Q = ε σ A (Ta⁴ - Tb⁴) -- Cengel & Ghajar 2015, éq. 13-37 (petit objet dans une
    grande cavité). σ : ``scipy.constants.Stefan_Boltzmann`` (CODATA)."""

    def __init__(self, emissivity, area, sigma=None):
        super().__init__()
        from scipy.constants import Stefan_Boltzmann
        self.emissivity, self.area = float(emissivity), float(area)
        self.sigma = float(sigma) if sigma is not None else Stefan_Boltzmann
        if not 0 <= self.emissivity <= 1:
            raise ThermalNetworkError("Rayonnement : émissivité entre 0 et 1.")

    def check(self):
        if self.area <= 0:
            raise ThermalNetworkError("Rayonnement : aire > 0 attendue.")

    def heat_flow(self, Ta, Tb):
        k = self.emissivity * self.sigma * self.area
        return k * (Ta ** 4 - Tb ** 4), 4 * k * Ta ** 3, -4 * k * Tb ** 3


class RadiationExchange(ThermalElement):
    """Rayonnement entre DEUX surfaces finies grises, diffuses et opaques formant une
    enceinte (``port_a`` = surface 1, ``port_b`` = surface 2) :

        Q12 = σ (T1⁴ - T2⁴) / [(1-ε1)/(A1 ε1) + 1/(A1 F12) + (1-ε2)/(A2 ε2)]

    Cengel & Ghajar 2015, éq. 13-36 p. 788 (résistances de surface et d'espace en
    série). ``view_factor`` = F12, facteur de forme de 1 vers 2 (1 pour des
    plaques parallèles infinies, des cylindres ou sphères concentriques).

    VALIDATION
    ----------
    Çengel & Ghajar 2015 (``cengel_2015``) : Example 13-7 p. 789, plaques à 800 et 500 K, ε = 0,2 et
    0,7 : 3 625 W/m2 retrouvés (test/HeatTransfer/test_thermal_network.py) ; Example 13-11 p. 799, les
    mêmes plaques séparées par un écran d'émissivité 0,1 (deux éléments en série) : 805,6 W/m2 pour 806
    (test/Reference/test_vb178_reseau_thermique_cengel.py, 25/12/2026, VB178)."""

    def __init__(self, emissivity_a, area_a, emissivity_b, area_b, view_factor=1.0, sigma=None):
        super().__init__()
        from scipy.constants import Stefan_Boltzmann
        self.emissivity_a, self.area_a = float(emissivity_a), float(area_a)
        self.emissivity_b, self.area_b = float(emissivity_b), float(area_b)
        self.view_factor = float(view_factor)
        self.sigma = float(sigma) if sigma is not None else Stefan_Boltzmann
        for e in (self.emissivity_a, self.emissivity_b):
            if not 0 < e <= 1:
                raise ThermalNetworkError("Rayonnement entre surfaces : émissivités dans ]0, 1].")
        self.citation = _citations()[1]

    def check(self):
        if self.area_a <= 0 or self.area_b <= 0 or not 0 < self.view_factor <= 1:
            raise ThermalNetworkError("Rayonnement entre surfaces : aires > 0 et 0 < F12 <= 1.")

    @property
    def total_resistance_m2(self):
        """Somme des résistances de surface et d'espace (1/m²)."""
        return ((1 - self.emissivity_a) / (self.area_a * self.emissivity_a)
                + 1.0 / (self.area_a * self.view_factor)
                + (1 - self.emissivity_b) / (self.area_b * self.emissivity_b))

    def heat_flow(self, Ta, Tb):
        k = self.sigma / self.total_resistance_m2
        return k * (Ta ** 4 - Tb ** 4), 4 * k * Ta ** 3, -4 * k * Tb ** 3


class NaturalConvectionHorizontalCylinder(ThermalElement):
    """Convection naturelle autour d'un cylindre horizontal isotherme (tuyau) :
    ``port_a`` = surface, ``port_b`` = air ambiant ; h dépend de la température de
    surface. Corrélations de ``HeatTransfer.PipeInsulationAnalysis`` (Churchill &
    Chu, Cengel éq. 9-25 ; Rayleigh éq. 9-17), propriétés de l'air comme ce
    module : air sec CoolProp à la température de film (``air_properties='film'``,
    défaut depuis le 23/12/2026, VB10) ; ``'ambiante'`` rend l'ancien choix (μ, k,
    cp à l'ambiance, masse volumique de l'air humide à la température de film).

    ``beta`` (1/K) : par défaut 1 / T_film (gaz parfait) ; ``g`` : par défaut
    ``scipy.constants.g``. ``PipeInsulationAnalysis`` prend g = 9,81 m/s² (et
    β = 0,0034 1/K en ``'ambiante'``) : les passer pour retrouver ses valeurs.

    VALIDATION (partielle)
    ----------------------
    Çengel & Ghajar 2015, Example 9-1 p. 545-546 (``cengel_2015``) : tube de
    8 cm, 6 m, 70 / 20 °C. Rayleigh et Nusselt (éq. 9-25) avec les propriétés
    de l'ouvrage : Ra 1,867e6, Nu 17,39, 442 W retrouvés. Classe complète :
    449,5 W (+1,7 %, k de CoolProp
    0,02772 pour 0,02699 en Table A-15) ; ancien choix ``'ambiante'`` : 431,7 W (-2,3 %). Test : test/HeatTransfer/test_convection_naturelle_cylindre_cengel_9_1.py."""

    def __init__(self, diameter, length, RH=40.0, beta=None, g=None, P=101325.0,
                 air_properties="film"):
        super().__init__()
        if air_properties not in ("film", "ambiante"):
            raise ValueError("air_properties %r inconnu ; attendu 'film' ou 'ambiante'"
                             % (air_properties,))
        self.air_properties = air_properties
        from scipy.constants import g as _g
        self.diameter, self.length, self.RH = float(diameter), float(length), float(RH)
        self.beta, self.g, self.P = beta, float(g) if g is not None else _g, float(P)
        self.area = math.pi * self.diameter * self.length
        self.h = None

    def check(self):
        if self.diameter <= 0 or self.length <= 0:
            raise ThermalNetworkError("Convection naturelle : diamètre et longueur > 0.")

    def h_W_m2K(self, Ts, Tamb):
        import CoolProp.CoolProp as CP
        from AHU.air_humide import air_humide
        from HeatTransfer.PipeInsulationAnalysis import (nusselt_cylindre_horizontal,
                                                         rayleigh_cylindre)
        t_film = 0.5 * (Ts + Tamb)
        film = self.air_properties == "film"
        t_air = t_film if film else Tamb
        mu = CP.PropsSI('V', 'T', t_air, 'P', self.P, 'Air')
        k = CP.PropsSI('L', 'T', t_air, 'P', self.P, 'Air')
        cp = CP.PropsSI('C', 'T', t_air, 'P', self.P, 'Air')
        rho = (CP.PropsSI('D', 'T', t_film, 'P', self.P, 'Air') if film else
               air_humide.Air_rho_hum(T_db=t_film - KELVIN, RH=self.RH, P=self.P))
        beta = self.beta if self.beta is not None else 1.0 / t_film
        ra = rayleigh_cylindre(self.g, beta, abs(Ts - Tamb), self.diameter, rho, cp, mu, k)
        return nusselt_cylindre_horizontal(ra, cp * mu / k) * k / self.diameter

    def heat_flow(self, Ta, Tb):
        def q(ta):
            return self.h_W_m2K(ta, Tb) * self.area * (ta - Tb)
        d = 1e-3
        qa = q(Ta)
        dqa = (q(Ta + d) - q(Ta - d)) / (2 * d)
        # dérivée en Tb : par symétrie du terme (Ta - Tb), approchée numériquement
        dqb = (self.h_W_m2K(Ta, Tb + d) * self.area * (Ta - Tb - d)
               - self.h_W_m2K(Ta, Tb - d) * self.area * (Ta - Tb + d)) / (2 * d)
        return qa, dqa, dqb

    def _post(self, Ta, Tb):
        super()._post(Ta, Tb)
        self.h = self.h_W_m2K(Ta, Tb)


class ExteriorSurfaceConvection(ThermalElement):
    """Convection sur une face extérieure exposée au vent : ``port_a`` = surface,
    ``port_b`` = air extérieur. h = DOE-2, naturelle et forcée
    (:mod:`HeatTransfer.ExteriorConvection`, Engineering Reference EnergyPlus
    26.2, éq. 3.89-3.94) ; il dépend de la température de surface.

    * ``wind_speed`` : vent A LA HAUTEUR de la surface (m/s) -- voir
      ``ExteriorConvection.vitesse_locale`` pour partir d'une station météo ;
    * ``roughness`` : clé de ``ExteriorConvection.RUGOSITES`` ;
    * ``tilt_deg`` : 0 face vers le haut, 90 verticale, 180 vers le bas ;
    * ``leeward`` : face sous le vent.

    VALIDATION (partielle)
    ----------------------
    Équations 3.84 et 3.89-3.94 de l'Engineering Reference EnergyPlus 26.2
    (``energyplus_26_2_eng_ref``, § 3.5 p. 97-103) recalculées
    (test/HeatTransfer/test_convection_exterieure_vent.py) ; reprises à 1e-12
    par ``Building.convection_exterieure.ConvectionDOE2``. Aucun exemple
    chiffré publié détenu."""

    def __init__(self, area, wind_speed, roughness, tilt_deg, leeward=False):
        super().__init__()
        self.area, self.wind_speed = float(area), float(wind_speed)
        self.roughness, self.tilt_deg = roughness, float(tilt_deg)
        self.leeward = bool(leeward)
        self.h = None

    def check(self):
        from HeatTransfer.ExteriorConvection import RUGOSITES
        if self.area <= 0 or self.wind_speed < 0 or not 0 <= self.tilt_deg <= 180:
            raise ThermalNetworkError(
                "Convection extérieure : aire > 0, vent >= 0, inclinaison dans [0 ; 180].")
        if self.roughness not in RUGOSITES:
            raise ThermalNetworkError("Convection extérieure : rugosité %r inconnue (%s)."
                                      % (self.roughness, ", ".join(RUGOSITES)))

    def h_W_m2K(self, Ts, Tair):
        from HeatTransfer.ExteriorConvection import h_doe2, h_naturelle
        return h_doe2(h_naturelle(Ts, Tair, self.tilt_deg), self.wind_speed,
                      self.roughness, self.leeward)

    def heat_flow(self, Ta, Tb):
        def q(ta, tb):
            return self.h_W_m2K(ta, tb) * self.area * (ta - tb)
        d = 1e-3
        return (q(Ta, Tb), (q(Ta + d, Tb) - q(Ta - d, Tb)) / (2 * d),
                (q(Ta, Tb + d) - q(Ta, Tb - d)) / (2 * d))

    def _post(self, Ta, Tb):
        super()._post(Ta, Tb)
        self.h = self.h_W_m2K(Ta, Tb)


class FixedTemperature:
    """Température imposée (°C) : ambiance, sol, fluide d'un équipement."""

    def __init__(self, T_degC):
        self.port = HeatPort(self, "port")
        self.T_degC = float(T_degC)
        self.Q_W = None            # flux fourni AU réseau (W)

    @property
    def ports(self):
        return (self.port,)


class FixedHeatFlow:
    """Flux imposé (W), positif quand il entre dans le réseau (source de chaleur)."""

    def __init__(self, Q_W):
        self.port = HeatPort(self, "port")
        self.Q_W = float(Q_W)
        self.T_degC = None

    @property
    def ports(self):
        return (self.port,)


# ---------------------------------------------------------------------------
# Réseau
# ---------------------------------------------------------------------------

class ThermalNetwork:
    """Résout l'îlot thermique joint aux composants donnés (ports reliés par ``Heat_connect``).

    Après ``solve()`` : ``T`` et ``Q`` de chaque port, ``Q_W`` / ``Ta_degC`` /
    ``Tb_degC`` des éléments, ``Q_W`` fourni par chaque température imposée,
    ``T_degC`` de chaque flux imposé ; ``status`` ('converged'), ``residual_W``,
    ``iterations``, ``junctions`` (liste de listes de ports).

    VALIDATION
    ----------
    Çengel & Ghajar, *Heat and Mass Transfer* 5e éd. (2015), ch. 3
    (``cengel_2015``), avec ``ConductionLayer``, ``CylindricalLayer``,
    ``Convection``, ``FixedTemperature``, ``FixedHeatFlow`` et ``HeatPort`` :
    Example 3-3 p. 151-152 (double vitrage) 69,25 W pour 69,2 et face
    intérieure 14,23 °C pour 14,2 ; Example 3-8 p. 166-167 (tube de vapeur
    isolé) 120,79 W/m pour 121, ΔT tube 0,023 °C pour 0,02, ΔT isolant
    283,6 °C pour 284 ; Example 3-9 p. 169-170 (fil électrique gainé, flux
    imposé 80 W) interface 105,01 °C pour 105. Test :
    test/HeatTransfer/test_thermal_network_cengel_ch3.py.

    VALIDATION des branches parallèles et d'un nœud flottant en rayonnement
    (test/Reference/test_vb178_reseau_thermique_cengel.py, 25/12/2026, VB178), même ouvrage :
    * Example 3-6 p. 159-160 (mur de briques et de joints de plâtre, mousse et enduits ; motif de
      0,25 m2) : trois ``ConductionLayer`` entre les deux mêmes nœuds, Rmid 0,970 °C/W pour 0,97, Rtotal
      6,872 pour 6,87, 4,365 W par motif pour 4,37, 261,9 W pour 263 sur 15 m2 (−0,4 % : le livre arrondit
      à 17,5 W/m2 avant de multiplier) ; réseau à lignes adiabatiques de la Fig. 3-22 (trois chaînes
      complètes en parallèle) : 6,984 °C/W pour 6,97. La discussion du livre cite « 6.85 » pour le 6,87
      obtenu plus haut ;
    * Example 13-11 p. 799 (écran d'émissivité 0,1 entre deux plaques à 800 et 500 K, ε = 0,2 et 0,7) :
      deux ``RadiationExchange`` en série, 805,6 W/m2 pour 806 (σ = 5,67e-8 du livre), écran à 677,5 K
      (non imprimé), statut ``converged`` mesuré.
    Tolérances : 0,005 °C/W sur les résistances, 2e-3 et 5e-3 sur les flux de 3-6, 1 W/m2 sur 13-11.
    """

    def __init__(self, *components, tol_W=1e-9, max_iter=60):
        # tol_W : tolérance RELATIVE (fraction du plus grand flux d'élément, >= 1 W)
        self.seed = list(components)
        self.tol_W, self.max_iter = float(tol_W), int(max_iter)
        self.status, self.residual_W, self.iterations = "unknown", None, 0

    # -- topologie ------------------------------------------------------------
    @staticmethod
    def _ports_of(c):
        if isinstance(c, HeatPort):
            return (c,)
        ports = getattr(c, "ports", None)
        if ports is None:
            raise ThermalNetworkError("%r n'a pas de port de chaleur." % (c,))
        return tuple(ports)

    def _discover(self):
        seen, stack = [], []
        for c in self.seed:
            stack.extend(self._ports_of(c))
        ids = set()
        while stack:
            p = stack.pop()
            if id(p) in ids:
                continue
            ids.add(id(p))
            seen.append(p)
            stack.extend(p.connected)
            owner = p.owner
            if owner is not None and hasattr(owner, "ports"):
                stack.extend(owner.ports)
        # jonctions = composantes connexes des liaisons Heat_connect
        junction_of, junctions = {}, []
        for p in seen:
            if id(p) in junction_of:
                continue
            group, todo = [], [p]
            while todo:
                q = todo.pop()
                if id(q) in junction_of:
                    continue
                junction_of[id(q)] = len(junctions)
                group.append(q)
                todo.extend(q.connected)
            junctions.append(group)
        owners, oid = [], set()
        for p in seen:
            o = p.owner
            if o is not None and id(o) not in oid:
                oid.add(id(o))
                owners.append(o)
        return junctions, junction_of, owners

    # -- résolution -------------------------------------------------------------
    def solve(self):
        junctions, jof, owners = self._discover()
        elements = [o for o in owners if isinstance(o, ThermalElement)]
        fixed_T: Dict[int, float] = {}
        source = np.zeros(len(junctions))
        for o in owners:
            if isinstance(o, FixedTemperature):
                self._fix(fixed_T, jof[id(o.port)], o.T_degC + KELVIN, o)
            elif isinstance(o, FixedHeatFlow):
                source[jof[id(o.port)]] += o.Q_W
        for j, group in enumerate(junctions):
            for p in group:
                if p.T_imposed is not None:
                    self._fix(fixed_T, j, float(p.T_imposed), p)
        for e in elements:
            if hasattr(e, "check"):
                e.check()
            if jof[id(e.port_a)] == jof[id(e.port_b)]:
                raise ThermalNetworkError("%s court-circuité : ses deux ports sont reliés." % type(e).__name__)
        self._check_islands(junctions, jof, elements, fixed_T)

        unknown = [j for j in range(len(junctions)) if j not in fixed_T]
        col = {j: k for k, j in enumerate(unknown)}
        T = np.empty(len(junctions))
        t0 = np.mean(list(fixed_T.values()))
        for j in range(len(junctions)):
            T[j] = fixed_T.get(j, t0)

        flows = [0.0]

        def residual():
            r = source.copy()
            J = np.zeros((len(unknown), len(unknown)))
            flows[0] = 0.0
            for e in elements:
                a, b = jof[id(e.port_a)], jof[id(e.port_b)]
                q, dqa, dqb = e.heat_flow(T[a], T[b])
                flows[0] = max(flows[0], abs(q))
                r[a] -= q
                r[b] += q
                for j, sign in ((a, -1.0), (b, 1.0)):
                    if j in col:
                        if a in col:
                            J[col[j], col[a]] += sign * dqa
                        if b in col:
                            J[col[j], col[b]] += sign * dqb
            return r, J

        def scale():
            # tolérance RELATIVE au flux qui circule (au moins 1 W de référence)
            return max(1.0, float(np.abs(source).sum()), flows[0])
        it = 0
        r, J = residual()
        res = float(np.abs(r[unknown]).max()) if unknown else 0.0
        while unknown and res > self.tol_W * scale() and it < self.max_iter:
            dx = np.linalg.solve(J, -r[unknown])
            # recherche linéaire : pas de température négative en kelvins et
            # résidu décroissant (convection naturelle en |dT|^(1/3) près de dT = 0)
            T0, step = T[unknown].copy(), 1.0
            while True:
                T[unknown] = T0 + step * dx
                if np.all(T[unknown] > 0):
                    r_try, J_try = residual()
                    res_try = float(np.abs(r_try[unknown]).max())
                    if res_try < res or step < 1e-8:
                        break
                step *= 0.5
            r, J, res = r_try, J_try, res_try
            it += 1
        self.iterations, self.residual_W = it, res
        if res > self.tol_W * scale():
            self.status = "not_converged"
            raise ThermalNetworkConvergenceError(
                "Réseau thermique : résidu %.3g W après %d itérations (tolérance %.3g W)."
                % (res, it, self.tol_W * scale()))
        self.status = "converged"
        self._publish(junctions, jof, owners, elements, T, r)
        self.junctions = junctions
        return self

    @staticmethod
    def _fix(fixed_T, j, T_K, who):
        if j in fixed_T and abs(fixed_T[j] - T_K) > 1e-12:
            raise ThermalNetworkError(
                "Deux températures imposées différentes sur la même jonction (%.6g et %.6g °C, %r)."
                % (fixed_T[j] - KELVIN, T_K - KELVIN, who))
        fixed_T[j] = T_K

    @staticmethod
    def _check_islands(junctions, jof, elements, fixed_T):
        """Chaque îlot (jonctions reliées par des éléments) doit avoir une température imposée."""
        parent = list(range(len(junctions)))

        def root(i):
            while parent[i] != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i
        for e in elements:
            parent[root(jof[id(e.port_a)])] = root(jof[id(e.port_b)])
        anchored = {root(j) for j in fixed_T}
        free = {root(j) for j in range(len(junctions))} - anchored
        if free:
            raise ThermalNetworkError(
                "Réseau thermique sans température imposée (%d îlot(s)) : ajouter une "
                "ambiance, un sol ou une température d'équipement." % len(free))

    @staticmethod
    def _publish(junctions, jof, owners, elements, T, r):
        for j, group in enumerate(junctions):
            for p in group:
                p.T = float(T[j])
                p.Q = 0.0
        for e in elements:
            ta, tb = T[jof[id(e.port_a)]], T[jof[id(e.port_b)]]
            e._post(ta, tb)
            # Q positif ENTRANT dans le composant : le flux a -> b entre par a, sort par b
            e.port_a.Q, e.port_b.Q = e.Q_W, -e.Q_W
        for o in owners:
            if isinstance(o, FixedTemperature):
                j = jof[id(o.port)]
                # r[j] = chaleur arrivant à la jonction ; la température imposée l'absorbe
                o.Q_W = float(-r[j])                # flux FOURNI au réseau pour tenir T
                o.port.Q = float(r[j])
            elif isinstance(o, FixedHeatFlow):
                o.T_degC = float(T[jof[id(o.port)]] - KELVIN)
                o.port.Q = -o.Q_W
        # port d'équipement à température imposée : flux qu'il reçoit du réseau
        for j, group in enumerate(junctions):
            for p in group:
                if p.T_imposed is not None and not isinstance(p.owner, (ThermalElement,
                                                                         FixedTemperature,
                                                                         FixedHeatFlow)):
                    p.Q = float(r[j])                # >0 : le réseau rend de la chaleur à l'équipement


def solve(*components, **kw):
    """Raccourci : ``ThermalNetwork(*components).solve()``."""
    return ThermalNetwork(*components, **kw).solve()
