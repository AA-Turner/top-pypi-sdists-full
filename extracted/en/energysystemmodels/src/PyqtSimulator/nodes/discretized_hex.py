# -*- coding: utf-8 -*-
"""Noud Echangeur discretise (contre-courant) : UA et N imposes -> sorties.

Entree 1 = canal 1, Entree 2 = canal 2.
Sortie 1 = canal 1, Sortie 2 = canal 2.
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_DISCRETIZED_HEX
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out, fmt

from ThermodynamicCycles.HEX import TwoStreamDiscretizedCounterflowHEX
from ThermodynamicCycles.Connect import Fluid_connect


@register_node(OP_NODE_DISCRETIZED_HEX)
class CalcNode_Discretized_HEX(CalcNode):
    icon = "icons/iso_echangeur_discretise.svg"
    op_code = OP_NODE_DISCRETIZED_HEX
    op_title = "Echangeur discretise"
    content_label_objname = "calc_node_discretized_hex"

    # Emplacement des sockets (editable) : ("side", y%, dx_px, dy_px).
    SOCKET_POS_INPUTS = [("center", 50, -37, -22), ("center", 50, -37, 0)]
    SOCKET_POS_OUTPUTS = [("center", 50, 37, -33), ("center", 50, 37, -11)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2, 2]
    OUTPUTS = [1, 1]
    HEIGHT = 480
    FIELDS = [
        ("u", "Coeff global U (W/m2K)", 200.0),
        ("a", "Surface A (m2)", 10.0),
        ("n", "Nombre de noeuds N (-)", 10),
        ("max_iter", "Iterations max (-)", 200),
        ("tol", "Tolerance (K)", 1e-3),
        ("refine", "Doublements de N si le tir echoue (-)", 4),
    ]
    RESULTS = [
        ("q", "Puissance (kW)"),
        ("t1o", "T sortie canal 1 (C)"),
        ("t2o", "T sortie canal 2 (C)"),
        # Statut MESURE par le modele (ecart d'enthalpie du canal 2 a son
        # entree apres le tir) -- jamais affiche s'il n'a pas ete calcule.
        ("residu", "Residu (J/kg)"),
        ("statut", "Convergence"),
        ("nused", "Maillage retenu N (-)"),
    ]

    def evalOperation(self, input1, input2):
        a = make_fluid_port(input1)
        b = make_fluid_port(input2)

        model = TwoStreamDiscretizedCounterflowHEX()
        Fluid_connect(model.Inlet1, a)
        Fluid_connect(model.Inlet2, b)

        model.U = self.num("u")
        model.A = self.num("a")
        model.N = max(1, int(round(self.num("n", 10))))
        model.max_iter = max(1, int(round(self.num("max_iter", 200))))
        model.tol = max(1e-9, self.num("tol", 1e-3))
        model.refine_max = max(0, int(round(self.num("refine", 4))))
        model.calculate()
        # Publie le modele pour le releve de flux du noeud << Etude de pincement >>
        self._model = model

        # Le modele ne gere pas de pertes de charge: P sortie = P entree.
        model.Outlet1.P = input1[2] * 1e5
        model.Outlet2.P = input2[2] * 1e5

        t1o = None
        t2o = None
        if isinstance(model.T1_profile_degC, list) and model.T1_profile_degC:
            t1o = model.T1_profile_degC[-1]
        if isinstance(model.T2_profile_degC, list) and model.T2_profile_degC:
            t2o = model.T2_profile_degC[0]

        self.show_result("q", fmt(model.Q_total_W, "%.3f", 1e-3))
        self.show_result("t1o", fmt(t1o, "%.2f", 1.0))
        self.show_result("t2o", fmt(t2o, "%.2f", 1.0))
        self.show_result("residu", fmt(model.residual, "%.3g"))
        self.show_result("statut", {True: "convergé", False: "NON convergé"}.get(
            model.converged, "non mesuré"))
        self.show_result("nused", fmt(model.N_used, "%d"))

        self.value = [fluid_out(model.Outlet1), fluid_out(model.Outlet2)]
        return self.value
