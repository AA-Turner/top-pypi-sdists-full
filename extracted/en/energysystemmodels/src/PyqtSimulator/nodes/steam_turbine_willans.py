# -*- coding: utf-8 -*-
"""Nœud Turbine vapeur (Willans) : turbine à charge partielle des réseaux
d'utilités (Varbanov, Doyle & Smith 2004), à ports fluides.

Modèle : ``ThermodynamicCycles.Turbine.SteamTurbineWillans`` (voir sa section
VALIDATION). Valeurs pré-remplies = turbine T3 de l'étude de cas de l'article
(Table 9 p. 574 : L 0,429 ; A 0 ; B 1,43 ; 63,6 t/h max ; HP 42 bara / 400 °C
-> MP 9,6 bara) et rendement machine 0,994 (Table 3 p. 566, 0,9939 à 0,9953) :
alimentée par de la vapeur à 42 bara / 400 °C et 20 t/h, le nœud rend
0,0925 MW pour 0,092 publiés (Fig. 24).
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_STEAM_TURBINE_WILLANS
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out, fmt

from ThermodynamicCycles.Turbine import SteamTurbineWillans
from ThermodynamicCycles.Connect import Fluid_connect


@register_node(OP_NODE_STEAM_TURBINE_WILLANS)
class CalcNode_SteamTurbineWillans(CalcNode):
    icon = "icons/iso_turbine_vapeur.svg"
    op_code = OP_NODE_STEAM_TURBINE_WILLANS
    op_title = "Turbine vapeur (Willans)"
    content_label_objname = "calc_node_steam_turbine_willans"

    SOCKET_POS_INPUTS = [("center", 50, -30, 0)]
    SOCKET_POS_OUTPUTS = [("center", 50, 30, 0)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2]
    OUTPUTS = [1]
    HEIGHT = 400
    FIELDS = [
        ("pout", "Pression de sortie (bar)", 9.6),
        ("mmax", "Débit maximal (t/h)", 63.6),
        ("b", "Coefficient B (-)", 1.43),
        ("l", "Rapport d'ordonnée L (-)", 0.429),
        ("a", "Coefficient A (MW)", 0.0),
        ("etam", "Rendement machine (-)", 0.994),
    ]
    RESULTS = [
        ("w", "Puissance (MW)"),
        ("wmax", "Puissance maxi (MW)"),
        ("load", "Charge (%)"),
        ("dhis", "Δh isentropique (kJ/kg)"),
    ]
    SIGNAL_LABELS = {
        "W": "Puissance à l'arbre (W)",
        "W_max": "Puissance maximale (W)",
        "W_int": "Ordonnée de Willans (W)",
        "load": "Charge (-)",
        "dh_is": "Δh isentropique (J/kg)",
    }

    def evalOperation(self, input1, input2):
        self._model = None
        t = SteamTurbineWillans.Object()
        Fluid_connect(t.Inlet, make_fluid_port(input1))
        t.P_out = 1e5 * self.num("pout")
        t.m_max = self.num("mmax") / 3.6
        t.B = self.num("b")
        t.L = self.num("l")
        t.A_MW = self.num("a")
        t.eta_machine = self.num("etam")
        t.calculate()
        self._model = t
        self.show_result("w", fmt(t.W, "%.4f", 1e-6))
        self.show_result("wmax", fmt(t.W_max, "%.4f", 1e-6))
        self.show_result("load", fmt(t.load, "%.1f", 100.0))
        self.show_result("dhis", fmt(t.dh_is, "%.2f", 1e-3))
        self.value = fluid_out(t.Outlet)
        return self.value
