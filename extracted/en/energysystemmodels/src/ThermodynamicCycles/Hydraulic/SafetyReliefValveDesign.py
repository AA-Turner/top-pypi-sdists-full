# -*- coding: utf-8 -*-
"""Choix d'une soupape de sûreté : section requise pour un débit à évacuer, puis orifice normalisé (DESIGN).

Équations, facteurs et refus de ``SafetyReliefValve`` ; ici le débit ``Inlet.F`` est donné et la section est cherchée.

    P1 = tarage + surpression + atmosphère
    surpression (champ vide) : 10 % du tarage, au moins 20,7 kPa ; avec plusieurs soupapes 16 %, au moins 27,58 kPa

``Inlet`` porte le fluide, le débit à évacuer et l'état de service. ``T_relief_in`` vide : la décharge se fait à la
température d'entrée ; si la vapeur serait alors condensée à P1, elle est prise saturée sèche à P1.
Orifices : lettres D à T2 (soupapes à ressort, table T7-11 p. 7-30), D à T (pilotées, table T7-12 p. 7-31). ``Outlet``
porte le débit à évacuer, détendu à enthalpie constante jusqu'à la contre-pression.

SOURCES (``references()``) : celles de ``SafetyReliefValve``.

VALIDATION (test/ThermodynamicCycles/Hydraulic/test_soupape_de_surete.py), Crosby 1997 TP-V300, calculé / publié, mm2
    Vapeur saturée, 9 750 kg/h, 1 550 kPa, p. 6-6 ex. 1 : 1 054 / 1 054, orifice K ; surchauffée 400 °C, 49 200 kg/h,
        p. 6-6 ex. 2 : 2 753 / 2 751, N ; saturée à 18 960 kPa, p. 6-6 ex. 3 : 322 / 322, G.
    Air, deux soupapes, 68 038,9 kg/h, p. 6-9 ex. 2 : 5 188 / 5 188, 2 x N ; air à 138 kPa, p. 6-4 ex. 3 : 105,6 / 106.
    Gaz naturel, p. 6-3 ex. 1 : 255 / 255, G ; contre-pression de 85,3 %, p. 6-4 ex. 2 : 335 / 335, H ; deux soupapes,
        p. 6-9 ex. 1 : 242,6 / 242,7 ; avec disque de rupture, p. 6-10 : 354,9 / 355,4, H.
    Air, contre-pression variable, Kb = 0,65 lu par la source, p. 6-4 ex. 4 : 46,4 / 46,42.
    Liquide, p. 6-7 ex. 1 (Kw = 0,866 lu par la source) : 411,7 / 412, H ; ex. 2 : 160,8 / 160,8 ; pilotée, p. 6-8 : 272,7 / 273, G.
    Écarts dus à l'arrondi de C (344, 356) et de l'atmosphère (101 kPa) dans la source.

LIMITES : celles de ``SafetyReliefValve``. Le choix entre les séries d'un constructeur, les brides et la tenue en pression
    ne sont pas traités ; la section de l'orifice est la section effective, pas la section réelle certifiée.
"""
from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.Hydraulic.SafetyReliefValve import (
    ReliefValveError, check_common, check_positive, inlet_phase, references, set_discharge, set_outlet)  # noqa: F401
from ThermodynamicCycles.Hydraulic.fluid_regime import detect_regime
from ThermodynamicCycles.results_frame import build_df, clear_results, vider_si_refus

#: Tables T7-11 et T7-12, p. 7-30 et 7-31 : lettre, section effective (mm2)
ORIFICES = (('D', 71.0), ('E', 126.0), ('F', 198.0), ('G', 325.0), ('H', 506.0), ('J', 830.0), ('K', 1186.0), ('L', 1841.0),
            ('M', 2323.0), ('N', 2800.0), ('P', 4116.0), ('Q', 7129.0), ('R', 10323.0), ('T', 16774.0), ('T2', 17982.0))


class Object:
    INTERFACE = {
        'titre': 'Soupape de sûreté (dimensionnement)', 'entrees': ['Inlet'], 'sorties': ['Outlet'],
        'parametres': [
            {'k': 'P_set', 'l': 'Pression de tarage (manométrique)', 'u': 'Pa', 'defaut': None},
            {'k': 'overpressure', 'l': 'Surpression admise (part du tarage ; vide = règle ASME)', 'u': '', 'defaut': None},
            {'k': 'n_valves', 'l': 'Nombre de soupapes', 'u': '', 'defaut': 1},
            {'k': 'T_relief_in', 'l': "Température de décharge (vide = température d'entrée)", 'u': 'K', 'defaut': None},
            {'k': 'P_back_superimposed', 'l': 'Contre-pression permanente constante (manométrique)', 'u': 'Pa', 'defaut': 0.0},
            {'k': 'P_back_built_up', 'l': 'Contre-pression créée par la décharge (manométrique)', 'u': 'Pa', 'defaut': 0.0},
            {'k': 'P_atm', 'l': 'Pression atmosphérique', 'u': 'Pa', 'defaut': 101325.0},
            {'k': 'K', 'l': 'Coefficient de décharge (gaz, vapeur)', 'u': '', 'defaut': 0.975},
            {'k': 'K_liquid', 'l': 'Coefficient de décharge (liquide ; vide = formule Crosby)', 'u': '', 'defaut': None},
            {'k': 'F_comb', 'l': 'Facteur du disque de rupture en amont (1 = sans disque)', 'u': '', 'defaut': 1.0},
            {'k': 'Kb', 'l': 'Correction de contre-pression, gaz (vide = table)', 'u': '', 'defaut': None},
            {'k': 'Kw', 'l': 'Correction de contre-pression, liquide (vide = 1)', 'u': '', 'defaut': None},
            {'k': 'Kv', 'l': 'Correction de viscosité (vide = 1 si Re suffit)', 'u': '', 'defaut': None},
            {'k': 'Ksh', 'l': 'Correction de surchauffe (vide = table)', 'u': '', 'defaut': None},
            {'k': 'k_gas', 'l': 'Rapport des chaleurs massiques (vide = CoolProp)', 'u': '', 'defaut': None},
            {'k': 'M_gas', 'l': 'Masse molaire du gaz (vide = CoolProp)', 'u': 'g/mol', 'defaut': None},
            {'k': 'Z', 'l': 'Facteur de compressibilité (vide = CoolProp)', 'u': '', 'defaut': None},
            {'k': 'G_liquid', 'l': 'Densité du liquide (vide = CoolProp)', 'u': '', 'defaut': None}],
        'choix': [{'k': 'valve_type', 'l': 'Type de soupape', 'options': ['conventionnelle', 'equilibree', 'pilotee'],
                   'defaut': 'conventionnelle'}],
        'resultats': [
            {'k': 'A_required', 'l': 'Section requise (total)', 'u': 'mm2'},
            {'k': 'orifice', 'l': 'Orifice retenu (chaque soupape)', 'u': ''},
            {'k': 'A_selected', 'l': 'Section retenue (chaque soupape)', 'u': 'mm2'},
            {'k': 'capacity', 'l': 'Débit de décharge des soupapes retenues', 'u': 'kg/s'},
            {'k': 'phase', 'l': 'Phase', 'u': ''},
            {'k': 'choked', 'l': 'Écoulement critique', 'u': ''},
            {'k': 'P_relief', 'l': 'Pression de décharge (absolue)', 'u': 'Pa'},
            {'k': 'T_relief', 'l': 'Température de décharge', 'u': 'K'},
            {'k': 'Kb_used', 'l': 'Correction de contre-pression retenue', 'u': ''},
            {'k': 'Ksh_used', 'l': 'Correction de surchauffe retenue', 'u': ''},
            {'k': 'Kn', 'l': 'Correction de haute pression (vapeur)', 'u': ''},
            {'k': 'C_used', 'l': 'Coefficient C du gaz', 'u': ''},
            {'k': 'Re', 'l': 'Nombre de Reynolds (liquide)', 'u': ''},
            {'k': 'T_out', 'l': 'Température après la soupape', 'u': 'K'}],
        'exemple_entrees': [{'fluide': 'Water', 'debit_kg_s': 2.7, 't_c': 205.0, 'p_bar': 15.0}]}

    def __init__(self):
        self.Timestamp = None
        self.Inlet, self.Outlet = FluidPort(), FluidPort()
        self.P_set = self.overpressure = self.T_relief_in = None
        self.n_valves = 1
        self.P_back_superimposed = self.P_back_built_up = 0.0
        self.P_atm = 101325.0
        self.K, self.F_comb = 0.975, 1.0
        self.K_liquid = self.Kb = self.Kw = self.Kv = self.Ksh = None
        self.k_gas = self.M_gas = self.Z = self.G_liquid = None
        self.valve_type = 'conventionnelle'
        clear_results(self)

    def _relieving_pressure(self):
        if self.overpressure is not None:
            check_positive(overpressure=self.overpressure)
            if self.overpressure < 0.10 * (1 - 1e-9):
                raise ReliefValveError("surpression de %.1f %% : les coefficients de la source valent à partir de 10 %%"
                                       % (100 * self.overpressure))
            extra = self.overpressure * self.P_set
        elif self.n_valves == 1:
            extra = max(0.10 * self.P_set, 20.7e3)        # p. 6-4
        else:
            extra = max(0.16 * self.P_set, 27.58e3)       # p. 6-9
        return self.P_set + extra + self.P_atm

    def _relieving_state(self, phase, P1):
        """(T, h) à la pression de décharge."""
        fluid = self.Inlet.fluid
        T1 = self.T_relief_in
        if T1 is None:
            T1 = ThermoPropsSI('T', 'P', self.Inlet.P, 'H', self.Inlet.h, fluid)
        check_positive(T_relief_in=T1)
        pure = isinstance(fluid, str) and '&' not in fluid
        if phase != 'liquide' and pure and P1 < ThermoPropsSI('PCRIT', 'P', P1, 'T', T1, fluid):
            T_sat = ThermoPropsSI('T', 'P', P1, 'Q', 1, fluid)
            if T1 <= T_sat + 0.01:
                if self.T_relief_in is not None and T1 < T_sat - 0.5:
                    raise ReliefValveError("température de décharge %.1f °C sous la saturation à P1 (%.1f °C)"
                                           % (T1 - 273.15, T_sat - 273.15))
                return T_sat, ThermoPropsSI('H', 'P', P1, 'Q', 1, fluid)
        h1 = ThermoPropsSI('H', 'P', P1, 'T', T1, fluid)
        if phase != 'liquide' and detect_regime(fluid, P1, h1).regime in ('two_phase', 'liquid'):
            raise ReliefValveError("le gaz se condense à la pression de décharge (%.0f kPa) : décharge diphasique non traitée"
                                   % (P1 / 1e3))
        return T1, h1

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        if self.n_valves is None or self.n_valves < 1 or self.n_valves != int(self.n_valves):
            raise ReliefValveError("nombre de soupapes : entier >= 1 exigé (reçu %r)" % (self.n_valves,))
        P_back = check_common(self)
        phase = inlet_phase(self)
        W = self.Inlet.F
        check_positive(**{'Inlet.F (débit à évacuer)': W})
        P1 = self._relieving_pressure()
        T1, self.h_relief = self._relieving_state(phase, P1)
        self.A_required = W / set_discharge(self, phase, P1, T1, self.h_relief, P_back)
        each = self.A_required / self.n_valves
        orifices = ORIFICES[:-1] if self.valve_type == 'pilotee' else ORIFICES
        found = next((o for o in orifices if o[1] >= each * (1 - 1e-9)), None)
        if found is None:
            raise ReliefValveError("section requise de %.0f mm2 par soupape : au-delà du plus grand orifice (%s, %.0f mm2) ; "
                                   "augmenter le nombre de soupapes" % (each, *orifices[-1]))
        self.orifice, self.A_selected = found
        # recalcul à la section retenue : contrôle de Reynolds (liquide) et débit des soupapes choisies
        self.capacity = self.n_valves * self.A_selected * set_discharge(
            self, phase, P1, T1, self.h_relief, P_back, self.A_selected)
        set_outlet(self, W, P_back)
        self.df = build_df(self, {
            'Phase': phase, 'Pression de décharge (kPa abs)': P1 / 1e3, 'Section requise (mm2)': self.A_required,
            'Orifice retenu': '%d x %s' % (self.n_valves, self.orifice), 'Section retenue (mm2)': self.A_selected,
            'Débit des soupapes retenues (kg/h)': 3600 * self.capacity, 'Écoulement critique': self.choked,
            'Correction de contre-pression': self.Kb_used})
