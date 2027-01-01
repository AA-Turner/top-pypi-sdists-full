# -*- coding: utf-8 -*-
"""Nœud Purgeur de vapeur (en ligne) : entrée 0 = vapeur humide ; sortie 0 =
vapeur sèche qui continue ; sortie 1 = purge (condensat + fuite de vapeur
vive si le purgeur est défaillant), à la pression du retour condensat.
Modèle : ``ThermodynamicCycles.Hydraulic.SteamTrap`` (validé Taplin 2014,
Tableau 14.1 p. 265)."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_STEAM_TRAP
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out, fmt

from ThermodynamicCycles.Hydraulic import SteamTrap as ST
from ThermodynamicCycles.Connect import Fluid_connect

ETATS = {"Sain": "ok", "Défaillant ouvert": "failed_open", "Fuite partielle": "leaking"}
ESTIM = {"Haute (vapeur seule)": "high", "Basse (freinée par le condensat)": "low"}


@register_node(OP_NODE_STEAM_TRAP)
class CalcNode_SteamTrap(CalcNode):
    icon = "icons/iso_purgeur_vapeur.svg"
    op_code = OP_NODE_STEAM_TRAP
    op_title = "Purgeur de vapeur"
    content_label_objname = "calc_node_steam_trap"

    SOCKET_POS_INPUTS = [("center", 50, -37, -11)]
    SOCKET_POS_OUTPUTS = [("center", 50, 37, -22), ("center", 50, 37, 0)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2]
    OUTPUTS = [1, 1]
    HEIGHT = 420
    WIDTH = 260
    CHOICES = [
        ("etat", "État du purgeur", list(ETATS), "Sain"),
        ("estim", "Estimation de fuite (Taplin)", list(ESTIM), "Haute (vapeur seule)"),
    ]
    FIELDS = [
        ("pback", "Pression du retour condensat (bar abs)", 1.01325),
        ("dor", "Diamètre de l'orifice (mm)", 6.35),
        ("frac", "Part de l'orifice ouverte (fuite partielle)", 0.25),
        ("prix", "Prix de la vapeur (€/t, 0 = non chiffré)", 0.0),
    ]
    RESULTS = [
        ("cond", "Condensat purgé (kg/h)"),
        ("fuite", "Fuite de vapeur vive (kg/h)"),
        ("cout", "Coût annuel de la fuite (€/an)"),
    ]

    def evalOperation(self, input1, input2):
        t = ST.Object()
        Fluid_connect(t.Inlet, make_fluid_port(input1))
        t.P_back = self.num("pback") * 1e5
        t.orifice_diameter = self.num("dor") * 1e-3
        t.state = ETATS[self.choice("etat", "Sain")]
        t.leak_area_fraction = self.num("frac", 1.0)
        t.leak_estimate = ESTIM[self.choice("estim", "Haute (vapeur seule)")]
        t.calculate()
        self._model = t
        self.show_result("cond", fmt(t.condensate_flow, "%.2f", 3600.0))
        self.show_result("fuite", fmt(t.leak_flow, "%.2f", 3600.0))
        prix = self.num("prix", 0.0)
        self.show_result("cout", fmt(ST.annual_leak_cost(t.leak_flow, prix / 1000.0), "%.0f")
                         if prix > 0 else "-")
        self.value = [fluid_out(t.Outlet), fluid_out(t.Drain)]
        return self.value
