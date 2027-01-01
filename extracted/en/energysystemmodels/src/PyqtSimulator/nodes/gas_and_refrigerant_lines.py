# -*- coding: utf-8 -*-
"""Longues conduites de gaz, écoulement de Fanno, gaz-liquide et tuyauterie frigorifique (VB144).

Nœuds construits depuis l'``INTERFACE`` des classes, pré-remplis avec un cas publié.
"""
from PyqtSimulator.calc_conf import (
    register_node, OP_NODE_FANNO_PIPE, OP_NODE_GAS_PIPELINE, OP_NODE_GAS_PIPELINE_DESIGN, OP_NODE_REFRIGERANT_LINE,
    OP_NODE_REFRIGERANT_LINE_DESIGN, OP_NODE_TWO_PHASE_PIPE)
from PyqtSimulator.interface_node import InterfaceNode

from ThermodynamicCycles.Hydraulic import FannoPipe, GasPipeline, GasPipelineDesign, RefrigerantLine, RefrigerantLineDesign, TwoPhasePipe


@register_node(OP_NODE_GAS_PIPELINE)
class CalcNode_GasPipeline(InterfaceNode):
    MODELE = GasPipeline.Object
    icon = "icons/iso_conduite_gaz.svg"
    op_code = OP_NODE_GAS_PIPELINE
    op_title = "Conduite de gaz longue distance"
    content_label_objname = "calc_node_gas_pipeline"
    SOCKET_POS_INPUTS = [("left", 50, 0, 0)]
    SOCKET_POS_OUTPUTS = [("right", 50, 0, 0)]
    INPUTS = [1]
    OUTPUTS = [1]
    # Menon 2004, Example 7.22 p. 432 : 36 Mm3/j (325,8 kg/s), 150 km, 8000 kPa, Panhandle A, D 878,78 mm -> 5000 kPa
    EXEMPLE = dict(D=0.87878, L=150e3, gravity=0.64, T_avg_degC=19.85, Tb_degC=14.85, Pb=101e3, efficiency=0.95, Z=0.85,
                   method='panhandle_a', z_model='impose')


@register_node(OP_NODE_GAS_PIPELINE_DESIGN)
class CalcNode_GasPipelineDesign(InterfaceNode):
    MODELE = GasPipelineDesign.Object
    icon = "icons/iso_conduite_gaz_dim.svg"
    op_code = OP_NODE_GAS_PIPELINE_DESIGN
    op_title = "Diamètre d'une conduite de gaz"
    content_label_objname = "calc_node_gas_pipeline_design"
    SOCKET_POS_INPUTS = [("left", 50, 0, 0)]
    INPUTS = [1]
    OUTPUTS = []
    # Menon 2004, Example 7.22 p. 432 et 433 : 36 Mm3/j (325,8 kg/s), 150 km, 8000 -> 5000 kPa, Panhandle A
    EXEMPLE = dict(L=150e3, P_out=5e6, gravity=0.64, T_avg_degC=19.85, Tb_degC=14.85, Pb=101e3, efficiency=0.95, Z=0.85,
                   method='panhandle_a', z_model='impose')


@register_node(OP_NODE_FANNO_PIPE)
class CalcNode_FannoPipe(InterfaceNode):
    MODELE = FannoPipe.Object
    icon = "icons/iso_conduite_fanno.svg"
    op_code = OP_NODE_FANNO_PIPE
    op_title = "Conduite adiabatique avec frottement (Fanno)"
    content_label_objname = "calc_node_fanno_pipe"
    SOCKET_POS_INPUTS = [("left", 50, 0, 0)]
    SOCKET_POS_OUTPUTS = [("right", 50, 0, 0)]
    INPUTS = [1]
    OUTPUTS = [1]
    # Babu 2015, Example 5.1 p. 78 : réservoir d'air à 100 kPa et 300 K, D 3 cm, 14,5 m, écoulement bloqué
    EXEMPLE = dict(D=0.03, L=14.5, f_darcy=0.02, gamma=1.4, molar_mass=28.8e-3, calcul='debit')


@register_node(OP_NODE_TWO_PHASE_PIPE)
class CalcNode_TwoPhasePipe(InterfaceNode):
    MODELE = TwoPhasePipe.Object
    icon = "icons/iso_conduite_gaz_liquide.svg"
    op_code = OP_NODE_TWO_PHASE_PIPE
    op_title = "Conduite gaz-liquide"
    content_label_objname = "calc_node_two_phase_pipe"
    SOCKET_POS_INPUTS = [("left", 75, 0, 0), ("left", 25, 0, 0)]
    SOCKET_POS_OUTPUTS = [("right", 25, 0, 0), ("right", 75, 0, 0)]
    INPUTS = [2, 1]
    OUTPUTS = [2, 1]
    ENTREES_FACULTATIVES = ('Gas_Inlet', 'Liquid_Inlet')
    # VDI Heat Atlas 2010, L2.2 Example 1 p. 1128 : R-12, DN 150 vertical, 10 m, 13 kg/s, titre 0,02
    EXEMPLE = dict(D=0.15, L=10.0, angle=90.0, m_gas=0.26, rho_gas=9.1, mu_gas=9.3e-6, m_liquid=12.74, rho_liquid=1460.0,
                   mu_liquid=0.3e-3, sigma=0.01456, method='Chisholm', voidage_method='Smith')


@register_node(OP_NODE_REFRIGERANT_LINE)
class CalcNode_RefrigerantLine(InterfaceNode):
    MODELE = RefrigerantLine.Object
    icon = "icons/iso_tuyauterie_frigorifique.svg"
    op_code = OP_NODE_REFRIGERANT_LINE
    op_title = "Tuyauterie frigorifique"
    content_label_objname = "calc_node_refrigerant_line"
    SOCKET_POS_INPUTS = [("left", 50, 0, 0)]
    SOCKET_POS_OUTPUTS = [("right", 50, 0, 0)]
    INPUTS = [1]
    OUTPUTS = [1]
    # McQuay AG 31-011, p. 28 : aspiration R-134a, 50 tons (1,2897 kg/s à 40 °F + 10 °F), 3-1/8 in, 64 ft équivalents
    EXEMPLE = dict(D=0.074803, L=19.5072)


@register_node(OP_NODE_REFRIGERANT_LINE_DESIGN)
class CalcNode_RefrigerantLineDesign(InterfaceNode):
    MODELE = RefrigerantLineDesign.Object
    icon = "icons/iso_tuyauterie_frigorifique_dim.svg"
    op_code = OP_NODE_REFRIGERANT_LINE_DESIGN
    op_title = "Diamètre d'une tuyauterie frigorifique"
    content_label_objname = "calc_node_refrigerant_line_design"
    SOCKET_POS_INPUTS = [("left", 50, 0, 0)]
    SOCKET_POS_OUTPUTS = [("right", 50, 0, 0)]
    INPUTS = [1]
    OUTPUTS = [1]
    # McQuay AG 31-011, p. 25 à 28 : aspiration R-134a, 50 tons, 64 ft équivalents, moins de 2 °F
    EXEMPLE = dict(L=19.5072)
