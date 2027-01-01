# -*- coding: utf-8 -*-
"""Conduites enterrées (réseau de chaleur ou de froid) : cinq nœuds construits depuis l'``INTERFACE`` des classes (VB141).

Pré-remplis avec un exemple publié : ASHRAE Handbook HVAC Systems and Equipment 2024 (SI), ch. 12.

Température du fluide : soit le champ (nœud non relié, prises de sortie vides), soit la prise d'entrée (champ à vider).
Les deux ensemble sont refusés par le modèle.
"""
from PyqtSimulator.calc_conf import (
    register_node, OP_NODE_BURIED_PIPE, OP_NODE_BURIED_PIPE_DESIGN, OP_NODE_BURIED_PIPE_PAIR, OP_NODE_BURIED_TRENCH,
    OP_NODE_SOIL_TEMPERATURE)
from PyqtSimulator.interface_node import InterfaceNode

from HeatTransfer import BuriedPipe
from HeatTransfer import BuriedPipeDesign


@register_node(OP_NODE_BURIED_PIPE)
class CalcNode_BuriedPipe(InterfaceNode):
    MODELE = BuriedPipe.Object
    icon = "icons/iso_conduite_enterree.svg"
    op_code = OP_NODE_BURIED_PIPE
    op_title = "Conduite enterrée"
    content_label_objname = "calc_node_buried_pipe"
    SOCKET_POS_INPUTS = [("left", 62, 0, 0)]
    SOCKET_POS_OUTPUTS = [("right", 62, 0, 0)]
    INPUTS = [1]
    OUTPUTS = [1]
    ENTREES_FACULTATIVES = ('Inlet',)
    # Exemples 3 et 4, p. 12.19 : eau glacée à 7 °C, PVC, 25 mm de polyuréthane, gaine PVC ; R = 3,85 m.K/W
    EXEMPLE = dict(T_fluid=7.0, D=0.078, layers='5,5|0,17 ; 25|0,021 ; 3|0,17', depth=1.0, k_soil=1.7, T_soil=15.0)


@register_node(OP_NODE_BURIED_PIPE_PAIR)
class CalcNode_BuriedPipePair(InterfaceNode):
    MODELE = BuriedPipe.BuriedPipePair
    icon = "icons/iso_conduite_enterree_double.svg"
    op_code = OP_NODE_BURIED_PIPE_PAIR
    op_title = "Conduites enterrées : aller et retour"
    content_label_objname = "calc_node_buried_pipe_pair"
    # contre-courant (défaut du modèle) : le retour, en bas, entre à droite et sort à gauche
    SOCKET_POS_INPUTS = [("left", 44, 0, 0), ("right", 76, 0, 0)]
    SOCKET_POS_OUTPUTS = [("right", 44, 0, 0), ("left", 76, 0, 0)]
    INPUTS = [1, 2]
    OUTPUTS = [1, 2]
    ENTREES_FACULTATIVES = ('Inlet1', 'Inlet2')
    # Exemple 9, p. 12.23 : 120 et 65 °C, 40 mm de polyuréthane, entraxe 600 mm ; 25,7 et 11,5 W/m
    EXEMPLE = dict(T_fluid1=120.0, T_fluid2=65.0, D1=0.112, D2=0.112, layers1='40|0,023 ; 6|neglige',
                   layers2='40|0,023 ; 6|neglige', depth1=1.2, depth2=1.2, spacing=0.6, k_soil=1.7, T_soil=15.0)


@register_node(OP_NODE_BURIED_TRENCH)
class CalcNode_BuriedTrench(InterfaceNode):
    MODELE = BuriedPipe.BuriedTrench
    icon = "icons/iso_conduite_enterree_caniveau.svg"
    op_code = OP_NODE_BURIED_TRENCH
    op_title = "Conduites en caniveau ou en fourreau"
    content_label_objname = "calc_node_buried_trench"
    SOCKET_POS_INPUTS = [("left", 44, 0, 0), ("right", 76, 0, 0)]
    SOCKET_POS_OUTPUTS = [("right", 44, 0, 0), ("left", 76, 0, 0)]
    INPUTS = [1, 2]
    OUTPUTS = [1, 2]
    ENTREES_FACULTATIVES = ('Inlet1', 'Inlet2')
    # Exemple 10, p. 12.24 (conduites de l'exemple 8) : caniveau de 1 x 0,7 m ; 79,3 W/m
    EXEMPLE = dict(T_fluid1=160.0, T_fluid2=100.0, D1=0.114, D2=0.114, layers1='60|0,045', layers2='50|0,041',
                   depth=1.25, width=1.0, height=0.7, wall_thickness=0.15, k_wall=1.7, k_soil=1.7, T_soil=15.0)


@register_node(OP_NODE_SOIL_TEMPERATURE)
class CalcNode_SoilTemperature(InterfaceNode):
    MODELE = BuriedPipe.SoilTemperature
    icon = "icons/iso_conduite_enterree_temperature_sol.svg"
    op_code = OP_NODE_SOIL_TEMPERATURE
    op_title = "Température du sol"
    content_label_objname = "calc_node_soil_temperature"
    INPUTS = []
    OUTPUTS = []
    # Exemple 6, p. 12.20 : sud du Texas, 3 m de profondeur ; 23,2 °C au plus
    EXEMPLE = dict(depth=3.0, T_mean=22.1, amplitude=8.3, k_soil=0.35, rho_dry=1680.0, moisture_pct=5.0)


@register_node(OP_NODE_BURIED_PIPE_DESIGN)
class CalcNode_BuriedPipeDesign(InterfaceNode):
    MODELE = BuriedPipeDesign.Object
    icon = "icons/iso_conduite_enterree_dim.svg"
    op_code = OP_NODE_BURIED_PIPE_DESIGN
    op_title = "Isolant d'une conduite enterrée (dimensionnement)"
    content_label_objname = "calc_node_buried_pipe_design"
    INPUTS = []
    OUTPUTS = []
    # Exemple 6, p. 12.20 : silicate de calcium qui garde la mousse à 120 °C au plus ; « about 125 mm »
    EXEMPLE = dict(T_fluid=200.0, D=0.168, depth=3.0, k_soil=0.35, T_soil=23.2, target='couche_protegee', T_max=120.0,
                   layers='0|0,066@100/0,073@150/0,080@200 ; 25|0,022@40/0,024@90/0,026@135 ; 13|neglige')
