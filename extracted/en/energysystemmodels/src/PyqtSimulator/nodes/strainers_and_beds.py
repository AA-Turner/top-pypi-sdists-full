# -*- coding: utf-8 -*-
"""Filtre sur liquide, débitmètre à bas Reynolds, lit de ZnO : cinq nœuds à raccords construits depuis l'``INTERFACE``.

Pré-remplis avec un cas publié : Han 2008, Hollingshead et al. 2011, Higman et van der Burgt 2003.
"""
from PyqtSimulator.calc_conf import (
    register_node, OP_NODE_LIQUID_STRAINER, OP_NODE_LIQUID_STRAINER_DESIGN, OP_NODE_LOW_REYNOLDS_FLOW_METER,
    OP_NODE_ZINC_OXIDE_BED, OP_NODE_ZINC_OXIDE_BED_DESIGN)
from PyqtSimulator.interface_node import InterfaceNode

from ThermodynamicCycles.Hydraulic import LiquidStrainer
from ThermodynamicCycles.Hydraulic import LiquidStrainerDesign
from ThermodynamicCycles.Metering import LowReynoldsFlowMeter
from ThermodynamicCycles.Separation import ZincOxideBed
from ThermodynamicCycles.Separation import ZincOxideBedDesign


@register_node(OP_NODE_LIQUID_STRAINER)
class CalcNode_LiquidStrainer(InterfaceNode):
    MODELE = LiquidStrainer.Object
    icon = "icons/iso_filtre_y.svg"
    op_code = OP_NODE_LIQUID_STRAINER
    op_title = "Filtre sur liquide (existant)"
    content_label_objname = "calc_node_liquid_strainer"
    SOCKET_POS_INPUTS = [("left", 50, 0, 0)]
    SOCKET_POS_OUTPUTS = [("right", 50, 0, 0)]
    INPUTS = [2]
    OUTPUTS = [1]
    # Han 2008, p. 177 : crépine K = 20 sur une conduite de 10 cm, 14 L/s, 3,24 m d'eau
    EXEMPLE = dict(clean_loss='K', K=20.0, D=0.1)


@register_node(OP_NODE_LIQUID_STRAINER_DESIGN)
class CalcNode_LiquidStrainerDesign(InterfaceNode):
    MODELE = LiquidStrainerDesign.Object
    icon = "icons/iso_filtre_y_dim.svg"
    op_code = OP_NODE_LIQUID_STRAINER_DESIGN
    op_title = "Filtre sur liquide (dimensionnement)"
    content_label_objname = "calc_node_liquid_strainer_design"
    SOCKET_POS_INPUTS = [("left", 50, 0, 0)]
    SOCKET_POS_OUTPUTS = [("right", 50, 0, 0)]
    INPUTS = [2]
    OUTPUTS = [1]
    # Han 2008, p. 177, à l'envers : 3,24 m d'eau à 14 L/s ; perte avant nettoyage et toile ajoutées
    EXEMPLE = dict(dP_clean_max=31677.0, dP_max=50e3, f_open=0.5, clogging=0.5, D=0.1)


@register_node(OP_NODE_LOW_REYNOLDS_FLOW_METER)
class CalcNode_LowReynoldsFlowMeter(InterfaceNode):
    MODELE = LowReynoldsFlowMeter.Object
    icon = "icons/iso_venturi_bas_reynolds.svg"
    op_code = OP_NODE_LOW_REYNOLDS_FLOW_METER
    op_title = "Débitmètre à dP, bas Reynolds"
    content_label_objname = "calc_node_low_reynolds_flow_meter"
    SOCKET_POS_INPUTS = [("left", 50, 0, 0)]
    SOCKET_POS_OUTPUTS = [("right", 50, 0, 0)]
    INPUTS = [2]
    OUTPUTS = [1]
    # Hollingshead 2011, p. 565 : coin H/D = 0,4, huile à 2,64e-4 m2/s, 1,27 cm d'eau -> 2,475 L/s ;
    # rho = 1 000 déduit de l'exemple ; perte permanente non publiée, prise à son maximum (la dP mesurée)
    EXEMPLE = dict(meter='coin', mode='debit', D=0.1541, d=0.06164, dP=124.54, mu_impose=0.264, rho_impose=1000.0,
                   dP_permanent_impose=124.54)


@register_node(OP_NODE_ZINC_OXIDE_BED)
class CalcNode_ZincOxideBed(InterfaceNode):
    MODELE = ZincOxideBed.Object
    icon = "icons/iso_lit_oxyde_zinc.svg"
    op_code = OP_NODE_ZINC_OXIDE_BED
    op_title = "Lit d'oxyde de zinc (existant)"
    content_label_objname = "calc_node_zinc_oxide_bed"
    SOCKET_POS_INPUTS = [("left", 50, 0, 0)]
    SOCKET_POS_OUTPUTS = [("right", 50, 0, 0)]
    INPUTS = [2]
    OUTPUTS = [1]
    # Higman 2003, p. 312 : 397 kmol/h de gaz naturel à 100 ppmv de soufre, environ 50 t/an de ZnO (8 000 h/an ajoutées)
    EXEMPLE = dict(m_ZnO=50e3, S_in_ppmv=100.0, hours_per_year=8000.0)


@register_node(OP_NODE_ZINC_OXIDE_BED_DESIGN)
class CalcNode_ZincOxideBedDesign(InterfaceNode):
    MODELE = ZincOxideBedDesign.Object
    icon = "icons/iso_lit_oxyde_zinc_dim.svg"
    op_code = OP_NODE_ZINC_OXIDE_BED_DESIGN
    op_title = "Lit d'oxyde de zinc (dimensionnement)"
    content_label_objname = "calc_node_zinc_oxide_bed_design"
    SOCKET_POS_INPUTS = [("left", 50, 0, 0)]
    SOCKET_POS_OUTPUTS = [("right", 50, 0, 0)]
    INPUTS = [2]
    OUTPUTS = [1]
    # Higman 2003, p. 312 : un an (8 000 h ajoutées) entre deux remplacements, environ 50 t de ZnO
    EXEMPLE = dict(duration_h=8000.0, S_in_ppmv=100.0)
