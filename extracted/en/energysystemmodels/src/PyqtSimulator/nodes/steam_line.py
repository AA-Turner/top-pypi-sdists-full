# -*- coding: utf-8 -*-
"""Nœud Ligne vapeur : conduite de vapeur calorifugée avec purgeurs.

Entrée 0 : vapeur (saturée ou surchauffée). Sortie 0 : vapeur en bout de
ligne ; sortie 1 : condensat soutiré aux purgeurs. Modèle :
``ThermodynamicCycles.Hydraulic.SteamLine`` (perte de charge StraightPipe,
validée Crane TP-410 Ex. 7-10 ; déperditions ThermalNetwork, validées
Çengel & Ghajar Ex. 3-8 ; voir sa section VALIDATION et ses hypothèses).
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_STEAM_LINE
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out, fmt

from ThermodynamicCycles.Hydraulic import SteamLine as SL
from ThermodynamicCycles.Connect import Fluid_connect

EXT = ["Convection naturelle + rayonnement", "Coefficient combiné imposé"]


@register_node(OP_NODE_STEAM_LINE)
class CalcNode_SteamLine(CalcNode):
    icon = "icons/iso_ligne_vapeur.svg"
    op_code = OP_NODE_STEAM_LINE
    op_title = "Ligne vapeur"
    content_label_objname = "calc_node_steam_line"

    SOCKET_POS_INPUTS = [("center", 50, -37, -11)]
    SOCKET_POS_OUTPUTS = [("center", 50, 37, -22), ("center", 50, 37, 0)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2]
    OUTPUTS = [1, 1]
    HEIGHT = 640
    WIDTH = 270
    CHOICES = [
        ("ext", "Échange extérieur", EXT, EXT[0]),
        ("drain", "Condensat", ["Soutiré aux purgeurs", "Entraîné (vapeur humide)"],
         "Soutiré aux purgeurs"),
        ("dpmode", "Perte de charge", ["Globale (état d'entrée)", "Segmentée (état local)",
                                       "Aucune (déperditions seules)"],
         "Globale (état d'entrée)"),
        ("twophase", "Vapeur humide", ["lockhart_martinelli", "homogeneous", "muller_steinhagen_heck"],
         "lockhart_martinelli"),
    ]
    FIELDS = [
        ("di", "Diamètre intérieur (mm)", 77.9),
        ("do", "Diamètre extérieur du tube (mm)", 88.9),
        ("l", "Longueur (m)", 100.0),
        ("kpipe", "Conductivité du tube (W/m.K)", 50.0),
        ("eiso", "Épaisseur d'isolant (mm, 0 = nue)", 50.0),
        ("kiso", "Conductivité de l'isolant (W/m.K)", 0.04),
        ("tamb", "Température ambiante (°C)", 10.0),
        ("hin", "h intérieur (W/m²K, 0 = négligé)", 0.0),
        ("hout", "h extérieur combiné (W/m²K), si imposé", 10.0),
        ("eps", "Émissivité de surface (-)", 0.9),
        ("rough", "Rugosité (mm)", 0.046),
        ("nseg", "Nombre de segments (-)", 20),
    ]
    RESULTS = [
        ("q", "Déperdition (kW)"),
        ("ql", "Déperdition linéique (W/m)"),
        ("cond", "Condensat (kg/h)"),
        ("dp", "Perte de charge (bar)"),
        ("tsurf", "T de surface (°C)"),
        ("tout", "T vapeur en bout de ligne (°C)"),
    ]

    def evalOperation(self, input1, input2):
        m = SL.Object()
        Fluid_connect(m.Inlet, make_fluid_port(input1))
        m.d_i = self.num("di") * 1e-3
        m.d_o = self.num("do") * 1e-3
        m.L = self.num("l")
        m.k_pipe = self.num("kpipe")
        m.insulation_thickness = max(0.0, self.num("eiso", 0.0)) * 1e-3
        m.k_insulation = self.num("kiso")
        m.T_amb_C = self.num("tamb")
        hin = self.num("hin", 0.0)
        m.h_in = hin if hin > 0 else None
        m.h_out = self.num("hout") if self.choice("ext", EXT[0]) == EXT[1] else None
        m.emissivity = self.num("eps")
        m.roughness = self.num("rough") * 1e-3
        m.n_segments = max(1, int(round(self.num("nseg", 20))))
        m.drain = self.choice("drain", "").startswith("Soutiré")
        dpmode = self.choice("dpmode", "")
        m.with_pressure_drop = not dpmode.startswith("Aucune")
        m.pressure_drop_mode = "segmented" if dpmode.startswith("Segment") else "global"
        m.two_phase_policy = self.choice("twophase", "lockhart_martinelli")
        m.calculate()
        self._model = m
        self.show_result("q", fmt(m.Q_loss_W, "%.3f", 1e-3))
        self.show_result("ql", fmt(m.q_loss_W_m, "%.1f"))
        self.show_result("cond", fmt(m.condensate_flow, "%.2f", 3600.0))
        self.show_result("dp", fmt(m.delta_P, "%.4f", 1e-5))
        self.show_result("tsurf", fmt(m.T_surface_C, "%.1f"))
        self.show_result("tout", fmt(m.profile[-1][3], "%.2f"))
        self.value = [fluid_out(m.Outlet), fluid_out(m.Condensate_Outlet)]
        return self.value
