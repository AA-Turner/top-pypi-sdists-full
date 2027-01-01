# -*- coding: utf-8 -*-
"""Nœud Condenseur segmenté : condenseur à tubes dimensionné par segments.

Entrée 0 : frigorigène (vapeur surchauffée, refoulement du compresseur) ;
entrée 1 : fluide secondaire à réchauffer (eau, air). Sortie 0 : condensat
(éventuellement sous-refroidi) ; sortie 1 : fluide secondaire réchauffé.
Contre-courant. Modèle : ``ThermodynamicCycles.HEX.SegmentedTubeCondenser``
(Cavallini 2006 / Shah 2009 / Dobson-Chato 1998 par cellule, VDI G1 en
monophasique ; voir sa section VALIDATION et ses hypothèses).
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_SEGMENTED_CONDENSER
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out, fmt

from ThermodynamicCycles.HEX import SegmentedTubeCondenser as SE
from ThermodynamicCycles.Connect import Fluid_connect


@register_node(OP_NODE_SEGMENTED_CONDENSER)
class CalcNode_SegmentedCondenser(CalcNode):
    icon = "icons/iso_condenseur_segmente.svg"
    op_code = OP_NODE_SEGMENTED_CONDENSER
    op_title = "Condenseur segmenté (tubes)"
    content_label_objname = "calc_node_segmented_condenser"

    SOCKET_POS_INPUTS = [("center", 50, -37, -22), ("center", 50, -37, 0)]
    SOCKET_POS_OUTPUTS = [("center", 50, 37, -33), ("center", 50, 37, -11)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2, 2]
    OUTPUTS = [1, 1]
    HEIGHT = 560
    WIDTH = 270
    CHOICES = [
        ("corr", "Corrélation de condensation",
         ["cavallini", "shah_2009", "dobson_chato"], "cavallini"),
    ]
    FIELDS = [
        ("di", "Diamètre intérieur d_i (mm)", 8.0),
        ("do", "Diamètre extérieur d_o (mm)", 9.52),
        ("l", "Longueur d'un tube L (m)", 6.0),
        ("nt", "Nombre de tubes en parallèle (-)", 4),
        ("lw", "Conductivité de la paroi (W/m.K)", 380.0),
        ("ho", "h côté secondaire (W/m2K)", 3000.0),
        ("n", "Nombre de segments N (-)", 40),
        ("max_iter", "Itérations max du tir (-)", 200),
        ("tol", "Tolérance (K)", 1e-4),
        ("dttol", "Tolérance relative sur ΔT paroi (-)", 1e-6),
        ("dtit", "Itérations max sur ΔT paroi (-)", 100),
    ]
    RESULTS = [
        ("q", "Puissance (kW)"),
        ("ua", "UA (W/K)"),
        ("xo", "Titre de sortie (-)"),
        ("tro", "T sortie frigorigène (°C)"),
        ("tso", "T sortie secondaire (°C)"),
        ("hmin", "h intérieur min / max (W/m2K)"),
    ]

    def evalOperation(self, input1, input2):
        e = SE.Object()
        Fluid_connect(e.Refrigerant_Inlet, make_fluid_port(input1))
        Fluid_connect(e.Secondary_Inlet, make_fluid_port(input2))
        e.correlation = self.choice("corr", "cavallini")
        e.d_i = self.num("di") * 1e-3
        e.d_o = self.num("do") * 1e-3
        e.L = self.num("l")
        e.n_tubes = max(1, int(round(self.num("nt", 1))))
        e.lambda_wall = self.num("lw")
        e.h_o = self.num("ho")
        e.N = max(1, int(round(self.num("n", 40))))
        e.max_iter = max(1, int(round(self.num("max_iter", 200))))
        e.tol = max(1e-12, self.num("tol", 1e-4))
        e.dT_tol = max(1e-12, self.num("dttol", 1e-6))
        e.dT_max_iter = max(1, int(round(self.num("dtit", 100))))
        e.calculate()
        self._signal_model = e
        self.show_result("q", fmt(e.Q_W, "%.3f", 1e-3))
        self.show_result("ua", fmt(e.UA_WK, "%.1f"))
        self.show_result("xo", fmt(e.x_profile[-1], "%.3f"))
        self.show_result("tro", fmt(e.T_ref_profile_degC[-1], "%.2f"))
        self.show_result("tso", fmt(e.T_sec_profile_degC[0], "%.2f"))
        self.show_result("hmin", "%.0f / %.0f" % (min(e.h_i_profile), max(e.h_i_profile)))
        self.value = [fluid_out(e.Refrigerant_Outlet), fluid_out(e.Secondary_Outlet)]
        return self.value
