# -*- coding: utf-8 -*-
"""Noeud SolutionHEX (echangeur de solution SHE) d'une machine a absorption -- tout couple.

Entrees : 1 = solution riche (froide, vers generateur), 2 = solution pauvre (chaude,
vers absorbeur). Sorties : 1 = riche prechauffee, 2 = pauvre refroidie."""
from PyqtSimulator.calc_conf import register_node, OP_NODE_SOLUTIONHEX
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, fmt
from PyqtSimulator.nodes.absorption_helpers import (
    make_solution_port, solution_out, pair_of, PAIR_CHOICES)

from ThermodynamicCycles.SolutionHEX.SolutionHEX import Object as SolutionHEX


@register_node(OP_NODE_SOLUTIONHEX)
class CalcNode_SolutionHEX(CalcNode):
    icon = "icons/iso_echangeur_plaques.svg"
    op_code = OP_NODE_SOLUTIONHEX
    op_title = "Échangeur de solution (SHE)"
    content_label_objname = "calc_node_solution_hex"

    # Emplacement des sockets (editable) : ("side", y%, dx_px, dy_px).
    SOCKET_POS_INPUTS = [("center", 50, -37, -22), ("center", 50, -37, 0)]
    SOCKET_POS_OUTPUTS = [("center", 50, 37, -33), ("center", 50, 37, -11)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2, 2]           # 1 = solution riche (froide), 2 = solution pauvre (chaude)
    OUTPUTS = [2, 2]          # 1 = riche prechauffee, 2 = pauvre refroidie
    HEIGHT = 300
    WIDTH = 250
    CHOICES = [
        ("pair", "Couple", PAIR_CHOICES, "LiBr-H2O"),
        ("method", "Méthode", ["Bilan d'enthalpie", "cp constant (historique)"],
         "Bilan d'enthalpie"),
    ]
    FIELDS = [
        ("eff", "Efficacité (-)", 0.7),
    ]
    RESULTS = [
        ("trich", "T° riche préchauffée (°C)"),
        ("tpoor", "T° pauvre refroidie (°C)"),
        ("q", "Chaleur échangée (kW)"),
    ]

    def evalOperation(self, input1, input2):
        pair, name = pair_of(input1, self.choice("pair", "LiBr-H2O"))
        M = SolutionHEX(); M.pair = pair
        M.effectiveness = self.num("eff")
        M.method = ("cp_constant"
                    if self.choice("method", "Bilan d'enthalpie") == "cp constant (historique)"
                    else "enthalpy")
        r = make_solution_port(input1)
        p = make_solution_port(input2)
        # Plus de 0,4 / 0,3 par defaut : un courant sans composition est refuse
        # par make_solution_port (invariant n.2).
        M.Rich_Inlet.F = r.F; M.Rich_Inlet.T = r.T; M.Rich_Inlet.w_refrig = r.w_refrig
        M.Poor_Inlet.F = p.F; M.Poor_Inlet.T = p.T; M.Poor_Inlet.w_refrig = p.w_refrig
        M.calculate()
        # Publie le modele pour le releve de flux du noeud << Etude de pincement >>
        self._model = M
        self.show_result("trich", fmt(M.T_rich_out_degC, "%.2f"))
        self.show_result("tpoor", fmt(M.T_poor_out_degC, "%.2f"))
        self.show_result("q", fmt(M.Q_she_W, "%.3f", 1e-3))
        # L'echangeur ne change pas la pression de chaque solution.
        self.value = [solution_out(M.Rich_Outlet, name, P_kPa=r.P_solution_kPa),
                      solution_out(M.Poor_Outlet, name, P_kPa=p.P_solution_kPa)]
        return self.value
