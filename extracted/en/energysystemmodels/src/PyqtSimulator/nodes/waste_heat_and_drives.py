# -*- coding: utf-8 -*-
"""Chaudière de récupération, alternateur et réducteur et palier : cinq nœuds à raccords construits depuis l'``INTERFACE`` des classes.

Pré-remplis avec un cas publié : Ganapathy 1991, Bernot et Heuillard 2003 (D 3 552), Shigley 2024, Khonsari et Booser 2008.
"""
from PyqtSimulator.calc_conf import (
    register_node, OP_NODE_JOURNAL_BEARING, OP_NODE_SPEED_GEAR, OP_NODE_SYNCHRONOUS_GENERATOR, OP_NODE_WASTE_HEAT_BOILER,
    OP_NODE_WASTE_HEAT_BOILER_DESIGN)
from PyqtSimulator.interface_node import InterfaceNode

from Electrical import SynchronousGenerator
from ThermodynamicCycles.MechanicalDrive import JournalBearing
from ThermodynamicCycles.MechanicalDrive import SpeedGear
from ThermodynamicCycles.WasteHeatBoiler import WasteHeatBoiler
from ThermodynamicCycles.WasteHeatBoiler import WasteHeatBoilerDesign


@register_node(OP_NODE_WASTE_HEAT_BOILER)
class CalcNode_WasteHeatBoiler(InterfaceNode):
    MODELE = WasteHeatBoiler.Object
    icon = "icons/iso_chaudiere_recuperation.svg"
    op_code = OP_NODE_WASTE_HEAT_BOILER
    op_title = "Chaudière de récupération (existante)"
    content_label_objname = "calc_node_waste_heat_boiler"
    SOCKET_POS_INPUTS = [("left", 50, 0, 0), ("bottom", 50, 0, 0)]
    SOCKET_POS_OUTPUTS = [("right", 50, 0, 0), ("top", 50, 0, 0), ("bottom", 80, 0, 0)]
    INPUTS = [2, 1]
    OUTPUTS = [2, 1, 1]
    # Ganapathy 1991, fig. 4-3 p. 219 (cas 2) : UA et références du dimensionnement de la fig. 4-2, ballon à 456 psig
    EXEMPLE = dict(P_drum=3245330.0, dP_superheater=41368.5, F_gas_ref=18.8997, F_steam_ref=2.32149,
                   blowdown_ratio=0.02, heat_loss=0.01, UA_superheater=3926.93, UA_evaporator=61320.5,
                   UA_economizer=31961.9, gas_factor_superheater=38.6071, gas_factor_evaporator=36.2206,
                   gas_factor_economizer=33.2895)


@register_node(OP_NODE_WASTE_HEAT_BOILER_DESIGN)
class CalcNode_WasteHeatBoilerDesign(InterfaceNode):
    MODELE = WasteHeatBoilerDesign.Object
    icon = "icons/iso_chaudiere_recuperation_dim.svg"
    op_code = OP_NODE_WASTE_HEAT_BOILER_DESIGN
    op_title = "Chaudière de récupération (dimensionnement)"
    content_label_objname = "calc_node_waste_heat_boiler_design"
    SOCKET_POS_INPUTS = [("left", 50, 0, 0), ("bottom", 50, 0, 0)]
    SOCKET_POS_OUTPUTS = [("right", 50, 0, 0), ("top", 50, 0, 0), ("bottom", 80, 0, 0)]
    INPUTS = [2, 1]
    OUTPUTS = [2, 1, 1]
    # Ganapathy 1991, exemple 1, fig. 4-2 p. 215 : 450 psig et 650 °F, pincement 20 °F, approche 10 °F, purge 2 %
    EXEMPLE = dict(P_drum=3252229.0, dP_superheater=48263.0, pinch_design=11.1111, approach_design=5.5556,
                   T_steam_design=616.4833, blowdown_ratio=0.02, heat_loss=0.01)


@register_node(OP_NODE_SYNCHRONOUS_GENERATOR)
class CalcNode_SynchronousGenerator(InterfaceNode):
    MODELE = SynchronousGenerator.Object
    icon = "icons/iso_alternateur_pertes.svg"
    op_code = OP_NODE_SYNCHRONOUS_GENERATOR
    op_title = "Alternateur : rendement et réfrigérants"
    content_label_objname = "calc_node_synchronous_generator"
    SOCKET_POS_INPUTS = [("left", 50, 0, 0)]
    SOCKET_POS_OUTPUTS = [("right", 50, 0, 0)]
    INPUTS = [1]
    OUTPUTS = [1]
    ENTREES_FACULTATIVES = ('Inlet',)
    # Bernot et Heuillard, D 3 552 tableau 1 (machine 2, 900 MW) et D 3 551 tableau 5
    EXEMPLE = dict(P_el_kW=900e3, cos_phi=0.9, S_nominal_kVA=1e6, cos_phi_nominal=0.9, P_bearings_kW=683.8,
                   P_constant_kW=1797.9, P_stator_n_kW=5014.1, P_rotor_n_kW=3247.6, P_exciter_n_kW=300.5,
                   I_exc_0=1969.0, I_exc_n=6444.0)


@register_node(OP_NODE_SPEED_GEAR)
class CalcNode_SpeedGear(InterfaceNode):
    MODELE = SpeedGear.Object
    icon = "icons/iso_reducteur_vitesse.svg"
    op_code = OP_NODE_SPEED_GEAR
    op_title = "Réducteur ou multiplicateur"
    content_label_objname = "calc_node_speed_gear"
    SOCKET_POS_INPUTS = [("left", 50, 0, 0)]
    SOCKET_POS_OUTPUTS = [("right", 50, 0, 0)]
    INPUTS = [1]
    OUTPUTS = [1]
    ENTREES_FACULTATIVES = ('Inlet',)
    # Shigley 2024, exemple 15-3 p. 837 : vis de 3 in à 1 800 tr/min, 4,58 hp en sortie, carter de 600 in2, 70 °F
    EXEMPLE = dict(kind='roue et vis', P_kW=3.41531, speed_in_rpm=1800.0, ratio=24.0, d_worm=0.0762, lead_angle=4.764,
                   pressure_angle=14.5, fan='oui', A_case=0.387096, T_ambient=294.2611)


@register_node(OP_NODE_JOURNAL_BEARING)
class CalcNode_JournalBearing(InterfaceNode):
    MODELE = JournalBearing.Object
    icon = "icons/iso_palier_lisse.svg"
    op_code = OP_NODE_JOURNAL_BEARING
    op_title = "Palier lisse hydrodynamique"
    content_label_objname = "calc_node_journal_bearing"
    SOCKET_POS_INPUTS = [("left", 50, 0, 0)]
    SOCKET_POS_OUTPUTS = [("right", 50, 0, 0)]
    INPUTS = [1]
    OUTPUTS = [1]
    # Khonsari et Booser 2008, exemple 8.4 p. 237
    EXEMPLE = dict(load=11000.0, speed_rpm=1500.0, D=0.102, L=0.0765, C=6.375e-5, groove_length=0.067,
                   groove_width=4.76e-3, mu_inlet=0.03, beta=0.0414)
