# -*- coding: utf-8 -*-
from PyqtSimulator.calc_conf import OP_NODE_DCV_4_3_B, register_node
from PyqtSimulator.nodes import dcv_catalogue
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, fluid_out, fmt, make_fluid_port
from ThermodynamicCycles.Connect import Fluid_connect
from ThermodynamicCycles.DirectionalControl import DCV_4_3_B

@register_node(OP_NODE_DCV_4_3_B)
class CalcNode_DCV_4_3_B(CalcNode):
    icon = 'icons/iso_distributeur_4_3.svg'
    op_code = OP_NODE_DCV_4_3_B
    op_title = 'Distributeur 4/3 B'
    content_label_objname = 'calc_node_dcv_4_3_b'
    # Emplacement des sockets (editable) : ("side", y%, dx_px, dy_px).
    SOCKET_POS_INPUTS = [("center", 50, -37, -22), ("center", 50, -37, 0)]
    SOCKET_POS_OUTPUTS = [("center", 50, 37, -33), ("center", 50, 37, -11)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2, 2]
    OUTPUTS = [1, 1]
    CHOICES = [('route', 'Position', ['P-A / B-T', 'Centre bloque', 'P-B / A-T'], 'Centre bloque')]
    RESULTS = [('active', 'Voie active'), ('supply', 'Debit actionneur (kg/s)'), ('return', 'Debit retour (kg/s)')]
    RESULTS = RESULTS + dcv_catalogue.RESULTS
    FIELDS = list(dcv_catalogue.FIELDS)

    def evalOperation(self, input1, input2):
        supply = make_fluid_port(input1)
        actuator_return = make_fluid_port(input2)
        model = DCV_4_3_B.Object()
        Fluid_connect(model.Inlet_P, supply)
        # Le modèle centre-fermé ne renseigne que F=0 sur Outlet_T. On lui
        # fournit donc l'état thermodynamique du retour avant le calcul.
        Fluid_connect(model.Outlet_T, actuator_return)
        route = self.choice('route', 'Centre bloque')
        if route.startswith('P-A'):
            model.u = 1
            Fluid_connect(model.port_B, actuator_return)
            active = model.port_A
            active_name = 'A'
        elif route.startswith('P-B'):
            model.u = -1
            Fluid_connect(model.port_A, actuator_return)
            active = model.port_B
            active_name = 'B'
        else:
            model.u = 0
            Fluid_connect(model.port_A, supply)
            Fluid_connect(model.port_B, actuator_return)
            active = model.port_A
            active_name = 'bloquee'
        dcv_catalogue.configurer(self, model)
        model.calculate()
        dcv_catalogue.afficher(self, model)
        self.show_result('active', active_name)
        self.show_result('supply', fmt(active.F, '%.4f'))
        self.show_result('return', fmt(model.Outlet_T.F, '%.4f'))
        self.value = [fluid_out(active), fluid_out(model.Outlet_T)]
        return self.value
