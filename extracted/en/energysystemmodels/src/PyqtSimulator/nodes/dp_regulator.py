# -*- coding: utf-8 -*-
"""Nœud Régulateur de pression différentielle (STAP / STAM IMI TA).

Modèle : ``ThermodynamicCycles.Hydraulic.DpRegulator`` (2026-09). En mode
nœud-à-nœud la pression de référence du capillaire est un paramètre
(`pret`, bar ; 0 = inconnue → vanne pleinement ouverte) ; dans le solveur
nodal (`ESM_BACKEND_SOLVER=nodal`) elle est prise au nœud d'arrivée de la
branche et la consigne est tenue automatiquement.
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_DP_REGULATOR
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out

from ThermodynamicCycles.Hydraulic import DpRegulator
from ThermodynamicCycles.Connect import Fluid_connect

DEFAULT_REGULATOR_TYPE = "STAP-DN25"


KV_SAISI = "Kv max saisi"


def regulator_types():
    try:
        types = DpRegulator.regulator_types()
        return types or [DEFAULT_REGULATOR_TYPE]
    except Exception:
        return [DEFAULT_REGULATOR_TYPE]


@register_node(OP_NODE_DP_REGULATOR)
class CalcNode_DpRegulator(CalcNode):
    icon = "icons/iso_regulateur_dp.svg"
    op_code = OP_NODE_DP_REGULATOR
    op_title = "Régulateur de Δp"
    content_label_objname = "calc_node_dp_regulator"

    SOCKET_POS_INPUTS = [("center", 50, -35, 0)]
    SOCKET_POS_OUTPUTS = [("center", 50, 35, 0)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2]
    OUTPUTS = [1]
    HEIGHT = 410

    FIELDS = [
        ("setpoint", "Consigne Δp (kPa)", 20.0),
        ("kvmaxin", "Kv max saisi (m³/h), type « Kv max saisi »", 2.5),
        ("pret", "P de référence capillaire (bar, 0 = inconnue)", 0.0),
        # Solveur nodal : titre du nœud (té convergent) qui FERME le circuit
        # régulé. Vide = le circuit régulé est le reste de la branche
        # (comportement historique). Crash-test 2026-09-24.
        ("circuit_end", "Fin du circuit régulé (titre du nœud, nodal)", ""),
    ]
    CHOICES = [
        ("dn", "Type (Kv max catalogue)", regulator_types() + [KV_SAISI], DEFAULT_REGULATOR_TYPE),
    ]
    RESULTS = [
        ("q", "Débit (m³/h)"),
        ("kvmax", "Kv max (m³/h)"),
        ("dpopen", "Perte de charge ouvert en grand (Pa)"),
        ("dp", "Perte de charge absorbée (Pa)"),
        ("mode", "Régime"),
        ("pout", "Pression sortie (bar)"),
    ]

    def evalOperation(self, input1, input2):
        a = make_fluid_port(input1)
        m = DpRegulator.Object()
        Fluid_connect(m.Inlet, a)
        dn = self.choice("dn", DEFAULT_REGULATOR_TYPE)
        if dn == KV_SAISI:
            m.dn = None                               # hors catalogue : Kv max direct
            m.kv_max = self.num("kvmaxin")
        else:
            m.dn = dn
        m.dp_setpoint = self.num("setpoint") * 1e3
        pret = self.num("pret")
        m.p_return = pret * 1e5 if pret > 0 else None
        m.calculate()
        self._model = m

        self.show_result("q", "%.4f" % (m.q or 0.0))
        self.show_result("kvmax", "%.2f" % (m.Kv_max or 0.0))
        self.show_result("dpopen", "%.2f" % (m.dp_open or 0.0))
        self.show_result("dp", "%.2f" % (m.delta_P or 0.0))
        self.show_result("mode", {True: "régule", False: "ouvert en grand (Δp insuffisant)",
                                  None: "ouvert (P réf. inconnue)"}[m.regulating])
        self.show_result("pout", "%.5f" % ((m.Outlet.P or 0.0) / 1e5))

        self.value = fluid_out(m.Outlet)
        return self.value
