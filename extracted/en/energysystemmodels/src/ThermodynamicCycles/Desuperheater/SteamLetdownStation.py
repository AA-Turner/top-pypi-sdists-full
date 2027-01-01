# -*- coding: utf-8 -*-
"""Station de detente vapeur, avec ou sans desurchauffe par injection d'eau.

    Inlet (vapeur HP) --> [detendeur] --> [melange avec l'eau injectee] --> Outlet
                                            ^
                                Water_Inlet (eau alimentaire)

Element des reseaux d'utilites entre deux collecteurs. Modele COMPOSE : la
detente est ``Expansion_Valve`` (isenthalpique), le melange est ``Mixer`` ;
seul le debit d'eau de desurchauffe est calcule ici.

SOURCE : Varbanov, Doyle & Smith 2004 (`varbanov_2004`), p. 573 :
    sans desurchauffe  m_in - m_out = 0 ; h_in = h_out             (58), (59)
    avec desurchauffe  m_in + m_DSH - m_out = 0                     (60)
                       m_in h_in + m_DSH h_DSH - m_out h_out = 0    (61)
d'ou m_DSH = m_in (h_detendu - h_cible) / (h_cible - h_DSH), h_cible =
h(P_out, T_cible) (CoolProp via ``ThermoPropsSI``).

``T_out_K`` : temperature visee apres desurchauffe ; ``None`` -> detente seule ;
``'saturation'`` (option du 2026-12-12) -> vapeur SATUREE SECHE en sortie,
h_cible = h(P_out, Q = 1). Avec une temperature numerique egale a T_sat,
CoolProp refuse l'etat (P, T) (« within 1e-4 % » de la saturation) : il
fallait viser T_sat + 0,05 K (Turton 2018 Ex. 8.6, test_turton_2018_utilites).
``Desuperheater.Desuperheater`` (existant) retire de la CHALEUR jusqu'a la
vapeur saturee ; il n'injecte pas d'eau : les deux modeles coexistent.

REFUS (``LetdownError``) : P_out >= P_in ; cible plus chaude que la vapeur
detendue (une injection ne rechauffe pas) ; cible sous la saturation a P_out
(vapeur humide en sortie, non traitee) ; eau d'injection absente ou plus
chaude que la cible.

VALIDATION (test/ThermodynamicCycles/Desuperheater/test_station_detente.py, 2026-12-01)
------------------------------------------------------------------------------------
* eq. 58-61 de Varbanov 2004 fermees a 1e-9 ; temperature de sortie
  recalculee par CoolProp egale a la cible a 1e-6 K ; cas du collecteur HP
  42 bara / 400 C -> MP 9,6 bara de leur etude de cas (Fig. 24, 59,6 t/h).
* Turton et al. 2018 (5e ed.), ch. 8, Ex. 8.6 : station 41 barg -> HP / MP / LP
  avec eau alimentaire a 115 C, vapeur saturee en sortie : 1174,8 / 1184,6 /
  1196,7 kg par tonne retrouves a moins de 0,1 %
  (test/Reference/test_turton_2018_utilites.py, cible 'saturation' et
  T_sat + 0,05 K).
"""
from __future__ import annotations

from ThermodynamicCycles.Expansion_Valve import Expansion_Valve
from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.Mixer import Mixer
from ThermodynamicCycles.References import cite

CITATION = cite('varbanov_2004', page='573', note='eq. 58-61')


class LetdownError(ValueError):
    """Specification de station de detente incoherente."""


def _copier_etat(source, cible):
    cible.fluid, cible.P, cible.h, cible.F = source.fluid, source.P, source.h, source.F


class Object:
    INTERFACE = {'titre': 'Poste de détente-désurchauffe vapeur', 'entrees': ['Inlet', 'Water_Inlet'], 'sorties': ['Outlet'], 'parametres': [{'k': 'P_out', 'l': 'Pression de sortie', 'u': 'Pa', 'defaut': 200000.0}, {'k': 'T_out_K', 'l': 'Température de sortie visée (vide = détente seule)', 'u': 'K', 'defaut': None}], 'choix': [], 'resultats': [{'k': 'm_spray', 'l': 'Débit d’eau injectée', 'u': 'kg/s'}, {'k': 'h_after_valve', 'l': 'Enthalpie après détente', 'u': 'J/kg'}, {'k': 'T_after_valve_K', 'l': 'Température après détente', 'u': 'K'}, {'k': 'T_out', 'l': 'Température de sortie', 'u': 'K'}]}

    def __init__(self):
        self.Timestamp = None
        self.Inlet = FluidPort()
        self.Water_Inlet = FluidPort()
        self.Outlet = FluidPort()
        self.P_out = None              # Pa (sans defaut)
        self.T_out_K = None            # K ; None -> detente seule
        # resultats
        self.m_spray = None            # kg/s d'eau injectee
        self.h_after_valve = None      # J/kg
        self.T_after_valve_K = None
        self.T_out = None              # K, recalcule sur l'etat de sortie
        self.valve = self.mixer = None
        self.df = None

    def calculate(self):
        if self.P_out is None:
            raise LetdownError("station de detente : P_out a specifier")
        if None in (self.Inlet.P, self.Inlet.h, self.Inlet.F):
            raise LetdownError("station de detente : etat et debit d'entree requis")
        if self.P_out >= self.Inlet.P:
            raise LetdownError("P_out doit etre inferieure a la pression d'entree")
        fluid = self.Inlet.fluid

        self.valve = Expansion_Valve.Object()
        _copier_etat(self.Inlet, self.valve.Inlet)
        self.valve.Outlet.P = self.P_out
        self.valve.calculate()
        self.h_after_valve = self.valve.Outlet.h
        self.T_after_valve_K = self.valve.Outlet.T

        if self.T_out_K is None:
            self.m_spray = 0.0
            _copier_etat(self.valve.Outlet, self.Outlet)
            self.T_out = self.valve.Outlet.T
            return self

        T_sat = ThermoPropsSI('T', 'P', self.P_out, 'Q', 1, fluid)
        saturee = isinstance(self.T_out_K, str)
        if saturee:
            if self.T_out_K != 'saturation':
                raise LetdownError("T_out_K : nombre (K), None ou 'saturation' ; "
                                   "recu %r" % self.T_out_K)
            # cible = vapeur saturee seche : etat (P, Q=1), pas (P, T)
            h_cible = ThermoPropsSI('H', 'P', self.P_out, 'Q', 1, fluid)
            if self.h_after_valve <= h_cible:
                raise LetdownError("vapeur detendue deja humide ou saturee : rien "
                                   "a desurchauffer")
        elif self.T_out_K < T_sat - 1e-9:
            raise LetdownError(
                "cible %.2f K sous la saturation (%.2f K) a P_out : vapeur humide "
                "en sortie, non traitee" % (self.T_out_K, T_sat))
        if not saturee and self.T_out_K > self.T_after_valve_K:
            raise LetdownError(
                "cible %.2f K au-dessus de la vapeur detendue (%.2f K) : une "
                "injection d'eau ne rechauffe pas" % (self.T_out_K, self.T_after_valve_K))
        w = self.Water_Inlet
        if None in (w.P, w.h):
            raise LetdownError("desurchauffe : etat de l'eau d'injection requis")
        if not saturee:
            h_cible = ThermoPropsSI('H', 'P', self.P_out, 'T', self.T_out_K, fluid)
        if w.h >= h_cible:
            raise LetdownError("eau d'injection plus chaude que la cible")
        self.m_spray = self.Inlet.F * (self.h_after_valve - h_cible) / (h_cible - w.h)

        self.mixer = Mixer.Object(n_inlets=2)
        _copier_etat(self.valve.Outlet, self.mixer.Inlets[0])
        eau = self.mixer.Inlets[1]
        eau.fluid, eau.P, eau.h, eau.F = fluid, w.P, w.h, self.m_spray
        self.mixer.Po_bar = self.P_out / 1e5
        self.mixer.calculate()
        _copier_etat(self.mixer.Outlet, self.Outlet)
        self.T_out = self.mixer.To + 273.15
        return self
