# -*- coding: utf-8 -*-
from PyqtSimulator.calc_conf import OP_NODE_DCV_4_2, register_node
from PyqtSimulator.nodes import dcv_catalogue
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, fluid_out, fmt, make_fluid_port
from ThermodynamicCycles.Connect import Fluid_connect
from ThermodynamicCycles.DirectionalControl import DCV_4_2

@register_node(OP_NODE_DCV_4_2)
class CalcNode_DCV_4_2(CalcNode):
    icon = 'icons/iso_distributeur_4_2.svg'
    op_code = OP_NODE_DCV_4_2
    op_title = 'Distributeur 4/2'
    content_label_objname = 'calc_node_dcv_4_2'
    # Emplacement des sockets (editable) : ("side", y%, dx_px, dy_px).
    SOCKET_POS_INPUTS = [("center", 50, -37, -22), ("center", 50, -37, 0)]
    SOCKET_POS_OUTPUTS = [("center", 50, 37, -33), ("center", 50, 37, -11)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2, 2]
    OUTPUTS = [1, 1]
    CHOICES = [('route', 'Position', ['P-A / B-T', 'P-B / A-T'], 'P-A / B-T')]
    RESULTS = [('active', 'Voie active'), ('supply', 'Debit actionneur (kg/s)'), ('return', 'Debit retour (kg/s)')]
    RESULTS = RESULTS + dcv_catalogue.RESULTS
    FIELDS = list(dcv_catalogue.FIELDS)

    def evalOperation(self, input1, input2):
        supply = make_fluid_port(input1)
        actuator_return = make_fluid_port(input2)
        model = DCV_4_2.Object()
        Fluid_connect(model.Inlet_P, supply)
        reverse = self.choice('route', 'P-A / B-T').startswith('P-B')
        model.u = reverse
        Fluid_connect(model.port_A if reverse else model.port_B, actuator_return)
        dcv_catalogue.configurer(self, model)
        model.calculate()
        dcv_catalogue.afficher(self, model)
        active = model.port_B if reverse else model.port_A
        self.show_result('active', 'B' if reverse else 'A')
        self.show_result('supply', fmt(active.F, '%.4f'))
        self.show_result('return', fmt(model.Outlet_T.F, '%.4f'))
        self.value = [fluid_out(active), fluid_out(model.Outlet_T)]
        return self.value
