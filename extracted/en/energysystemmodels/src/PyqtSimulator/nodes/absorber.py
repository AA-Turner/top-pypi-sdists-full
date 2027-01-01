# -*- coding: utf-8 -*-
"""Noeud Absorber d'une machine a absorption -- tout couple.

Entrees : 1 = solution pauvre (du generateur), 2 = vapeur de refrigerant (de
l'evaporateur). Sortie = solution riche (vers la pompe/generateur)."""
from PyqtSimulator.calc_conf import register_node, OP_NODE_ABSORBER
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fmt
from PyqtSimulator.nodes.absorption_helpers import (
    make_solution_port, solution_out, pair_of, PAIR_CHOICES)

from ThermodynamicCycles.Absorber.Absorber import Object as Absorber


@register_node(OP_NODE_ABSORBER)
class CalcNode_Absorber(CalcNode):
    icon = "icons/iso_absorbeur.svg"
    op_code = OP_NODE_ABSORBER
    op_title = "Absorbeur"
    content_label_objname = "calc_node_absorber"

    # Emplacement des sockets (editable) : ("side", y%, dx_px, dy_px).
    SOCKET_POS_INPUTS = [("center", 50, -37, -22), ("center", 50, -37, 0)]
    SOCKET_POS_OUTPUTS = [("center", 50, 37, -22)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2, 1]           # entree 1 = solution pauvre, entree 2 = vapeur refrigerant
    OUTPUTS = [2]
    HEIGHT = 320
    WIDTH = 250
    CHOICES = [
        ("pair", "Couple", PAIR_CHOICES, "LiBr-H2O"),
    ]
    FIELDS = [
        ("tabs", "T° absorbeur (°C)", 35.0),
        ("pevap", "Pression évaporateur (kPa)", 0.87),
    ]
    RESULTS = [
        ("wrich", "Fraction réfrigérant riche (-)"),
        ("mrich", "Débit solution riche (kg/s)"),
        ("qa", "Chaleur absorbeur (kW)"),
        ("bilan", "Écart bilan absorbant (kg/s)"),
    ]

    def evalOperation(self, input1, input2):
        pair, name = pair_of(input1, self.choice("pair", "LiBr-H2O"))
        M = Absorber(); M.pair = pair
        M.T_abs_degC = self.num("tabs")
        M.P_evap_kPa = self.num("pevap")
        # Sortie SATUREE a (T_abs, P_evap) : seule regle qui donne un point fixe
        # unique a la boucle de solution (cf. Absorber.w_rich_mode). Le bilan
        # d'absorbant est mesure et affiche : nul quand la boucle a converge.
        M.w_rich_mode = 'equilibrium'
        sol = make_solution_port(input1)
        M.Solution_Inlet.F = sol.F; M.Solution_Inlet.T = sol.T
        M.Solution_Inlet.w_refrig = sol.w_refrig
        vap = make_fluid_port(input2)
        # Vapeur de l'evaporateur (reference CoolProp) ramenee a la reference
        # du couple (`h_offset_coolprop_kJ`, nul quand elles concordent).
        M.Vapor_Inlet.F = vap.F
        M.Vapor_Inlet.h = vap.h - getattr(pair, 'h_offset_coolprop_kJ', 0.0) * 1000.0
        M.calculate()
        # Publie le modele pour le releve de flux du noeud << Etude de pincement >>
        self._model = M
        self.show_result("wrich", fmt(M.w_rich, "%.4f"))
        self.show_result("mrich", fmt(M.mdot_rich, "%.5f"))
        self.show_result("qa", fmt(M.Qa_W, "%.3f", 1e-3))
        self.show_result("bilan", "%.2e" % M.absorbent_imbalance_kgs)
        self.value = [solution_out(M.Outlet, name, P_kPa=M.P_evap_kPa)]
        return self.value
