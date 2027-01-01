# -*- coding: utf-8 -*-
"""Nœud Compresseur volumétrique (VolumetricCompressor)."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_VOL_COMP
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out

from ThermodynamicCycles.Compressor import VolumetricCompressor
from ThermodynamicCycles.Connect import Fluid_connect


@register_node(OP_NODE_VOL_COMP)
class CalcNode_VolComp(CalcNode):
    LAYOUT_ROLE = "monte"   # « Arranger » : voir scene_cycle_frigo
    icon = "icons/iso_compresseur_vis.svg"
    op_code = OP_NODE_VOL_COMP
    op_title = "Compresseur volumétrique"
    content_label_objname = "calc_node_vol_comp"
    SOCKET_POS_INPUTS = [("center", 50, 0, 30)]
    SOCKET_POS_OUTPUTS = [("center", 50, 0, -30)]

    INPUTS = [2]
    OUTPUTS = [1]
    HEIGHT = 520
    FIELDS = [
        ("hp", "Pression refoulement (bar)", 15.0),
        ("ev", "Rendement volumétrique", 1.0),
        ("es", "Rendement isentropique", 0.7),
        ("vs", "Cylindrée (m³)", 1e-4),
        ("f", "Fréquence rotor (Hz)", 50.0),
        # 0 = machine Ã  clapets (taux de compression variable, auto-adaptée).
        # > 0 = machine Ã  lumières (vis, lobes, spiro-orbital) : le rapport
        # est fixé par le carter et la sous/surcompression est calculée.
        ("rv", "Rapport volumétrique interne (0 = clapets)", 0.0),
    ]
    RESULTS = [
        ("p", "Puissance arbre (kW)"),
        ("mflow", "Débit (kg/s)"),
        ("tout", "T° refoulement (°C)"),
        ("pi", "Pression interne (bar)"),
        ("rvopt", "Rapport volum. adapté"),
        ("etath", "Rdt théorique / régime"),
    ]

    def evalOperation(self, input1, input2):
        a = make_fluid_port(input1)
        M = VolumetricCompressor.Object()
        Fluid_connect(M.Inlet, a)
        M.epsilon_v = self.num("ev")
        M.epsilon_s = self.num("es")
        M.V_s = self.num("vs")
        M.f_rotor = self.num("f")
        # Champ vide ou <= 0 : machine a clapets, aucun rapport impose.
        rv = self.num("rv")
        M.Rv = rv if rv > 0 else None
        # La pression de refoulement est lue sur Outlet.P (en Pa) avant le calcul.
        M.Outlet.P = self.num("hp") * 1e5
        M.calculate()
        self._signal_model = M
        self.show_result("p", "%.3f" % (M.P_ext / 1000.0))
        self.show_result("mflow", "%.4f" % M.m_flow)
        self.show_result("tout", "%.2f" % (M.T_out_K - 273.15))
        self.show_result("pi", "%.3f" % (M.P_i / 1e5))
        self.show_result("rvopt", "%.2f" % M.Rv_optimal)
        self.show_result("etath", "%.3f  %s" % (M.eta_th, M.regime))
        self.value = fluid_out(M.Outlet)
        return self.value


