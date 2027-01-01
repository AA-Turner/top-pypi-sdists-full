# -*- coding: utf-8 -*-
"""Nœud Tuyère (Nozzle) : détente accélérée d'un fluide (composant d'éjecteur).

Débit (corrigé le 10/11/2026) : le modèle `Ejector.Nozzle` (Modelica) DÉDUIT
le débit de la section, m = v·ρ·A, et écrasait celui de l'amont. Dans une
scène, le débit vient de l'amont : la tuyère rendait donc un débit différent de
celui qui y entrait (turboréacteur : +0,003 %), en violation de la
conservation de la masse. Par défaut, le débit amont est conservé. La section
qu'il exige est affichée, avec son écart à la section saisie. L'ancien
comportement reste disponible (choix « Débit imposé par la section »).
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_NOZZLE
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out

from ThermodynamicCycles.Ejector import Nozzle
from ThermodynamicCycles.Connect import Fluid_connect


@register_node(OP_NODE_NOZZLE)
class CalcNode_Nozzle(CalcNode):
    icon = "icons/cta_nozzle.svg"
    op_code = OP_NODE_NOZZLE
    op_title = "Tuyère"
    content_label_objname = "calc_node_nozzle"

    # Emplacement des sockets (editable) : ("side", y%, dx_px, dy_px).
    SOCKET_POS_INPUTS = [("center", 50, -37, -11)]
    SOCKET_POS_OUTPUTS = [("center", 50, 37, -22)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2]
    OUTPUTS = [1]
    HEIGHT = 400
    CHOICES = [
        ("debit", "Débit", ["Amont (continuité)", "Imposé par la section"],
         "Amont (continuité)"),
    ]
    FIELDS = [
        ("es", "Rendement isentropique", 0.7),
        ("area", "Section sortie (m²)", 1e-3),
        ("pout", "Pression sortie cible (bar)", 3.0),
    ]
    RESULTS = [
        ("v", "Vitesse sortie (m/s)"),
        ("mflow", "Débit (kg/s)"),
        ("x", "Titre vapeur (-)"),
        ("areq", "Section requise par le débit amont (m²)"),
        ("ecart", "Écart section saisie / requise (%)"),
    ]

    def evalOperation(self, input1, input2):
        a = make_fluid_port(input1)
        M = Nozzle.Object()
        Fluid_connect(M.Inlet, a)
        M.epsilon_s = self.num("es")
        M.A = self.num("area")
        # La pression de sortie (contre-pression cible) est un paramètre.
        M.Outlet.P = self.num("pout") * 1e5
        F_amont = a.F
        M.calculate()
        self._signal_model = M
        self.show_result("v", "%.2f" % M.v_1)
        self.show_result("x", "%.3f" % M.x)
        if F_amont and M.m_flow:
            # m = v·ρ·A, à v et ρ fixés par la détente : A_req = A · F_amont / m.
            a_req = M.A * F_amont / M.m_flow
            self.show_result("areq", "%.6g" % a_req)
            self.show_result("ecart", "%.4f" % (100.0 * (M.A - a_req) / a_req))
        else:
            self.show_result("areq", "-")
            self.show_result("ecart", "-")
        if self.choice("debit", "Amont (continuité)") != "Imposé par la section":
            if F_amont is None:
                raise ValueError("Tuyère : le débit amont n'est pas connu ; choisir "
                                 "« Imposé par la section » pour le déduire de la section.")
            M.Outlet.F = F_amont
            M.Inlet.F = F_amont
        self.show_result("mflow", "%.4f" % M.Outlet.F)
        self.value = fluid_out(M.Outlet)
        return self.value
