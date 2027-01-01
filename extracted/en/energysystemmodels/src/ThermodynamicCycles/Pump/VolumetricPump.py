# -*- coding: utf-8 -*-
"""Pompe volumétrique (engrenages, palettes, lobes, piston ou plongeur) -- VB103, 22/12/2026.

Modèle de COMPORTEMENT au point de fonctionnement : la cylindrée et la vitesse fixent
le débit théorique, le glissement en retire une part, la pression de refoulement est
imposée par le réseau. Liquide incompressible, comme dans la source.

    Qd    = q0 x N                         débit théorique             (éq. 7)
    Qnet  = Qd - S                         débit net                   (éq. 2 et 6)
    Evol  = Qnet / Qd                      rendement volumétrique      (éq. 6)
    Pout  = Qnet x dp                      puissance hydraulique utile (éq. 9)
    Ptf   = Qd x dp                        puissance fluide totale     (éq. 10)
    Ps    = Ptf + Pvisc                    puissance à l'arbre         (éq. 11 à 13)
    Etot  = Pout / Ps                      rendement global            (éq. 8)

SOURCE : Karassik et al., *Pump Handbook*, 4e éd. 2008, § 3.8 « Vane, gear, and lobe
pumps », p. 3.139-3.150 ; § 3.1 « Power pump theory », p. 3.4-3.5, pour la cylindrée d'une
pompe à piston, le glissement en % et le rendement mécanique ME = Qd x dp / Ps.

DONNÉES SANS DÉFAUT : le glissement et la puissance visqueuse sont des mesures du
constructeur (p. 3.144) ; la classe refuse de calculer sans eux. Deux écritures chacun :
  * glissement : ``slip_m3h``, ou ``slip_fraction`` (part de Qd, p. 3.5) ;
  * pertes : ``P_visc`` (W, frottement interne et mécanique), ou ``eta_mech`` (p. 3.5).
``dp_ref_bar`` (facultatif) : ``slip_m3h`` est alors la valeur lue à cet écart de
pression et varie en proportion de dp (p. 3.140, écoulement laminaire dans les jeux).

LIMITES
-------
* Effet de la viscosité et des jeux NON calculé : fournir le glissement à la viscosité
  du service. La proportionnalité à dp ne vaut pas toujours : dans l'exemple de la
  source elle est exacte à 30 SSU (4,2 / 8,4 / 16,8 gpm), pas à 4 000 SSU
  (0,1 / 0,4 / 0,75 gpm) ; la source le signale elle-même (p. 3.147).
* Pompe supposée adiabatique : toute la puissance à l'arbre passe dans le fluide.
* NPSH, pulsations de débit, pompes à vide et à anneau liquide : hors du modèle.

VALIDATION
----------
test/Reference/test_karassik_2008_pompe_volumetrique.py
* Karassik 2008, « Numerical example » p. 3.144-3.150 : 12 points (30 et 4 000 SSU,
  100 et 550 tr/min, 25 / 50 / 100 psi). Écarts au plus : débit net 0,06 gpm, puissances
  0,004 hp, rendement volumétrique 0,15 point, rendement global 0,35 point (la source
  divise des puissances déjà arrondies). Le résumé p. 3.150 imprime 55,9 % là où le
  calcul détaillé p. 3.149 donne 57,9 % : coquille, le test suit le calcul détaillé.
* Karassik 2008, p. 3.141 : cylindrée d'une pompe à engrenages 15,71 in3/tr, 257,4 cm3/tr.
* Badr & Ahmed 2015, Example 7.1 p. 235-237 et 7.2 p. 237-239 : débits de deux pompes à
  piston, 1,66e-3 et 8,57e-4 m3/s (écart 0,2 % au plus).
"""
import math

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.References import cite
from ThermodynamicCycles.results_frame import build_df, vider_si_refus


def gear_displacement(d_outer, d_root, width):
    """Cylindrée approchée (m3/tr) d'une pompe à deux engrenages extérieurs égaux :
    la moitié du volume entre cylindres de tête et de pied, pour les deux roues
    (Karassik 2008, p. 3.141). Longueurs en m."""
    if not (d_outer > d_root > 0 and width > 0):
        raise ValueError("gear_displacement : d_outer > d_root > 0 et width > 0 attendus")
    return 2 * 0.5 * math.pi / 4 * (d_outer ** 2 - d_root ** 2) * width


def piston_displacement(bore, stroke, n_cylinders=1, rod_diameter=None):
    """Cylindrée (m3/tr) d'une pompe à piston ou plongeur (Karassik 2008, p. 3.4) :
    A.m.s en simple effet ; (2A - a).m.s en double effet, choisi en donnant
    ``rod_diameter`` (diamètre de la tige). Longueurs en m."""
    if not (bore > 0 and stroke > 0 and n_cylinders >= 1):
        raise ValueError("piston_displacement : bore > 0, stroke > 0 et n_cylinders >= 1 attendus")
    aire = math.pi / 4 * bore ** 2
    if rod_diameter is not None:
        if not 0 <= rod_diameter < bore:
            raise ValueError("piston_displacement : 0 <= rod_diameter < bore attendu")
        aire = 2 * aire - math.pi / 4 * rod_diameter ** 2
    return aire * n_cylinders * stroke


class Object:
    """Pompe volumétrique au point de fonctionnement (voir la docstring du module)."""

    INTERFACE = {
        'titre': 'Pompe volumétrique',
        'entrees': ['Inlet'], 'sorties': ['Outlet'],
        'parametres': [
            {'k': 'V_rev', 'l': 'Cylindrée par tour', 'u': 'm3', 'defaut': None},
            {'k': 'N_rpm', 'l': 'Vitesse de rotation', 'u': 'tr/min', 'defaut': None},
            {'k': 'Pdischarge_bar', 'l': 'Pression de refoulement', 'u': 'bar', 'defaut': None},
            {'k': 'slip_m3h', 'l': 'Glissement (constructeur)', 'u': 'm3/h', 'defaut': None},
            {'k': 'slip_fraction', 'l': 'Glissement en part du débit théorique (sinon : m3/h)', 'u': '-', 'defaut': None},
            {'k': 'dp_ref_bar', 'l': 'Écart de pression de lecture du glissement (proportionnel si renseigné)', 'u': 'bar', 'defaut': None},
            {'k': 'P_visc', 'l': 'Puissance visqueuse et mécanique (constructeur)', 'u': 'W', 'defaut': None},
            {'k': 'eta_mech', 'l': 'Rendement mécanique (sinon : puissance visqueuse)', 'u': '-', 'defaut': None},
        ],
        'choix': [],
        'resultats': [
            {'k': 'Qd_m3h', 'l': 'Débit théorique', 'u': 'm3/h'},
            {'k': 'S_m3h', 'l': 'Glissement', 'u': 'm3/h'},
            {'k': 'Q_m3h', 'l': 'Débit net', 'u': 'm3/h'},
            {'k': 'F', 'l': 'Débit massique', 'u': 'kg/s'},
            {'k': 'delta_p', 'l': 'Élévation de pression', 'u': 'Pa'},
            {'k': 'eta_vol', 'l': 'Rendement volumétrique', 'u': '-'},
            {'k': 'eta', 'l': 'Rendement global', 'u': '-'},
            {'k': 'W_hydraulic', 'l': 'Puissance hydraulique utile', 'u': 'W'},
            {'k': 'W_total_fluid', 'l': 'Puissance fluide totale (glissement compris)', 'u': 'W'},
            {'k': 'W_pump', 'l': "Puissance à l'arbre", 'u': 'W'},
            {'k': 'torque', 'l': "Couple à l'arbre", 'u': 'N.m'},
            {'k': 'To', 'l': 'Température au refoulement', 'u': 'K'},
        ],
    }

    def __init__(self):
        self.Timestamp = None
        self.Inlet = FluidPort()
        self.Outlet = FluidPort()

        self.V_rev = None           # m3/tr
        self.N_rpm = None           # tr/min
        self.Pdischarge_bar = None  # bar absolu
        self.slip_m3h = None
        self.slip_fraction = None
        self.dp_ref_bar = None
        self.P_visc = None          # W
        self.eta_mech = None

        self.Qd_m3h = None
        self.S_m3h = None
        self.Q_m3h = None
        self.F = None
        self.F_upstream = None      # débit porté par Inlet avant calcul (kg/s)
        self.delta_p = None
        self.eta_vol = None
        self.eta = None
        self.W_hydraulic = None
        self.W_total_fluid = None
        self.W_pump = None
        self.torque = None
        self.To = None
        self.citation = cite('karassik_2008', chapter=3, section='3.8', page='3.139-3.150')
        self.df = []

    def _glissement(self, Qd, dp):
        """Glissement (m3/h) selon l'écriture choisie."""
        if (self.slip_m3h is None) == (self.slip_fraction is None):
            raise ValueError("VolumetricPump : donner slip_m3h OU slip_fraction (donnée constructeur, sans défaut)")
        if self.slip_fraction is not None:
            if self.dp_ref_bar is not None:
                raise ValueError("VolumetricPump : dp_ref_bar ne s'emploie qu'avec slip_m3h")
            if not 0 <= self.slip_fraction < 1:
                raise ValueError("VolumetricPump : 0 <= slip_fraction < 1 attendu")
            return self.slip_fraction * Qd
        if self.slip_m3h < 0:
            raise ValueError("VolumetricPump : slip_m3h >= 0 attendu")
        if self.dp_ref_bar is None:
            return self.slip_m3h
        if not self.dp_ref_bar > 0:
            raise ValueError("VolumetricPump : dp_ref_bar > 0 attendu")
        return self.slip_m3h * dp / (self.dp_ref_bar * 1e5)

    @vider_si_refus
    def calculate(self):
        for nom in ('V_rev', 'N_rpm', 'Pdischarge_bar'):
            v = getattr(self, nom)
            if v is None or not v > 0:
                raise ValueError("VolumetricPump : %s > 0 attendu (reçu %r)" % (nom, v))
        if self.Inlet.P is None or self.Inlet.h is None:
            raise ValueError("VolumetricPump : pression et enthalpie d'entrée requises")
        if (self.P_visc is None) == (self.eta_mech is None):
            raise ValueError("VolumetricPump : donner P_visc OU eta_mech (donnée constructeur, sans défaut)")

        fluid, Pi, hi = self.Inlet.fluid, self.Inlet.P, self.Inlet.h
        Po = self.Pdischarge_bar * 1e5
        dp = Po - Pi
        if not dp > 0:
            raise ValueError("VolumetricPump : pression de refoulement supérieure à l'aspiration attendue")

        Qd = self.V_rev * self.N_rpm * 60.0
        S = self._glissement(Qd, dp)
        if not S < Qd:
            raise ValueError("VolumetricPump : glissement %.4g m3/h >= débit théorique %.4g m3/h, aucun débit "
                             "refoulé (vitesse trop faible à cette pression)" % (S, Qd))
        W_tf = Qd / 3600.0 * dp
        if self.eta_mech is not None:
            if not 0 < self.eta_mech <= 1:
                raise ValueError("VolumetricPump : 0 < eta_mech <= 1 attendu")
            W = W_tf / self.eta_mech
        else:
            if self.P_visc < 0:
                raise ValueError("VolumetricPump : P_visc >= 0 attendu")
            W = W_tf + self.P_visc

        self.delta_p = dp
        self.Qd_m3h, self.S_m3h, self.Q_m3h = Qd, S, Qd - S
        self.eta_vol = self.Q_m3h / Qd
        self.W_total_fluid = W_tf
        self.W_hydraulic = self.Q_m3h / 3600.0 * dp
        self.W_pump = W
        self.eta = self.W_hydraulic / W
        self.torque = W / (2 * math.pi * self.N_rpm / 60.0)
        self.F = self.Q_m3h / 3600.0 * ThermoPropsSI('D', 'P', Pi, 'H', hi, fluid)

        ho = hi + W / self.F
        self.To = ThermoPropsSI('T', 'P', Po, 'H', ho, fluid)
        self.Outlet.fluid = fluid
        self.Outlet.h = ho
        self.Outlet.F = self.F
        self.Outlet.P = Po
        # Débit IMPOSÉ par la cylindrée : le port d'entrée est aligné, le débit
        # amont reste lisible (même convention que VolumetricCompressor).
        self.F_upstream = self.Inlet.F
        self.Inlet.F = self.F

        self.df = build_df(self, {
            'fluid': fluid, 'V_rev_m3': self.V_rev, 'N_rpm': self.N_rpm,
            'Qd_m3h': Qd, 'slip_m3h': S, 'Q_m3h': self.Q_m3h, 'F_kgs': self.F,
            'F_upstream_kgs': self.F_upstream, 'delta_p_bar': dp / 1e5,
            'eta_vol': self.eta_vol, 'eta': self.eta,
            'W_hydraulic_W': self.W_hydraulic, 'W_total_fluid_W': W_tf, 'W_pump_W': W,
            'torque_Nm': self.torque, 'To_degC': self.To - 273.15,
            'citation': str(self.citation),
        }, name='VolumetricPump')
