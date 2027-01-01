# -*- coding: utf-8 -*-
"""Nœud Évapocondenseur : échangeur frigorifique à bilan enthalpique sous pincement.

Entrée 1 = flux chaud (qui se condense / se sous-refroidit),
Entrée 2 = flux froid (qui s'évapore / se surchauffe).
Sortie 1 = flux chaud refroidi, Sortie 2 = flux froid réchauffé.

Aucun design n'est imposé : les deux débits viennent du réseau, la puissance
est la plus grande compatible avec le pincement ΔTmin le long du profil, et les
températures sont lues en (P, h) -- le changement de phase est donc suivi des
deux côtés. Sert aussi de sous-refroidisseur ou d'échangeur économiseur.
Modèle : `TwoStreamSteadyHEX`, mode `pinch_balance`."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_EVAPOCONDENSER
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out, fmt

from ThermodynamicCycles.HEX import TwoStreamPinchBalanceHEX
from ThermodynamicCycles.Connect import Fluid_connect


_LOCATIONS = {"hot_inlet": "entrée chaud", "hot_outlet": "sortie chaud", "internal": "intérieur"}


@register_node(OP_NODE_EVAPOCONDENSER)
class CalcNode_Evapocondenser(CalcNode):
    icon = "icons/iso_evapocondenseur.svg"
    op_code = OP_NODE_EVAPOCONDENSER
    op_title = "Évapocondenseur"
    content_label_objname = "calc_node_evapocondenser"

    # Emplacement des sockets (editable) : ("side", y%, dx_px, dy_px).
    SOCKET_POS_INPUTS = [("center", 50, -37, -22), ("center", 50, -37, 0)]
    SOCKET_POS_OUTPUTS = [("center", 50, 37, -33), ("center", 50, 37, -11)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2, 2]
    OUTPUTS = [1, 1]
    HEIGHT = 420
    FIELDS = [
        ("pinch", "Pincement ΔTmin (K)", 5.0),
        ("pdrop", "Perte de charge côté 1 (bar)", 0.0),
        ("nseg", "Points de contrôle du profil (-)", 40),
        # U ne sert qu'à l'information « surface équivalente » : il ne
        # contraint pas le calcul (aucun design imposé).
        ("u", "Coeff global U, pour la surface (W/m²K)", 200.0),
    ]
    RESULTS = [
        ("q", "Puissance (kW)"),
        ("t1o", "T° sortie chaud (°C)"),
        ("t2o", "T° sortie froid (°C)"),
        ("dtmin", "ΔT min profil (K)"),
        ("loc", "Pincement situé"),
        ("a", "Surface équivalente (m²)"),
    ]

    def evalOperation(self, input1, input2):
        a = make_fluid_port(input1)
        b = make_fluid_port(input2)
        M = TwoStreamPinchBalanceHEX()
        Fluid_connect(M.Inlet1, a)
        Fluid_connect(M.Inlet2, b)
        M.pinch = self.num("pinch")
        M.P_drop = self.num("pdrop") * 1e5
        M.n_segments = max(1, int(round(self.num("nseg", 40))))
        M.U = self.num("u")
        M.calculate()
        # Le modele est CONSERVE sur le noeud : l'etude de pincement releve les
        # flux thermiques de la scene en lisant `_model` de chaque noeud.
        self._model = M

        self.show_result("q", fmt(M.Qth, "%.3f", 1e-3))
        self.show_result("t1o", fmt(M.Outlet1.T, "%.2f", 1.0) if M.Outlet1.T is None
                         else "%.2f" % (M.Outlet1.T - 273.15))
        self.show_result("t2o", fmt(M.Outlet2.T, "%.2f", 1.0) if M.Outlet2.T is None
                         else "%.2f" % (M.Outlet2.T - 273.15))
        self.show_result("dtmin", fmt(M.dT_min, "%.2f"))
        self.show_result("loc", _LOCATIONS.get(M.pinch_location, "-"))
        self.show_result("a", fmt(M.A, "%.3f"))
        self.value = [fluid_out(M.Outlet1), fluid_out(M.Outlet2)]
        return self.value
