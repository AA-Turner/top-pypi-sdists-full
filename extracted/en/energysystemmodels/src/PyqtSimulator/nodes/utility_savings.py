# -*- coding: utf-8 -*-
"""Fuites d'air comprimé (VB144) ; purge, condensats, purgeurs et vannes nues, avant/après (VB154).

Nœuds construits depuis l'``INTERFACE`` des classes, pré-remplis avec un cas publié.
"""
from PyqtSimulator.calc_conf import (
    register_node, OP_NODE_BARE_FITTING_LOSS, OP_NODE_BLOWDOWN_SAVINGS, OP_NODE_COMPRESSED_AIR_LEAK,
    OP_NODE_COMPRESSED_AIR_LEAK_TEST, OP_NODE_CONDENSATE_RETURN_SAVINGS, OP_NODE_STEAM_TRAP_SURVEY)
from PyqtSimulator.interface_node import InterfaceNode

from HeatTransfer import BareFittingLoss
from ThermodynamicCycles.Compressor import CompressedAirLeak, CompressedAirLeakTest
from ThermodynamicCycles.FlashTank import BlowdownSavings, CondensateReturnSavings
from ThermodynamicCycles.Hydraulic import SteamTrapSurvey


@register_node(OP_NODE_COMPRESSED_AIR_LEAK)
class CalcNode_CompressedAirLeak(InterfaceNode):
    MODELE = CompressedAirLeak.Object
    icon = "icons/iso_fuite_air_comprime.svg"
    op_code = OP_NODE_COMPRESSED_AIR_LEAK
    op_title = "Fuite d'air comprimé"
    content_label_objname = "calc_node_compressed_air_leak"
    SOCKET_POS_INPUTS = [("left", 50, 0, 0)]
    SOCKET_POS_OUTPUTS = [("right", 50, 0, 0)]
    INPUTS = [1]
    OUTPUTS = [1]
    ENTREES_FACULTATIVES = ('Inlet',)
    # Saidur 2010, Table 6 p. 1142 : orifice de 0,64 cm à 689,5 kPa effectifs, marche continue
    EXEMPLE = dict(P_line=790825.0, d_hole=0.0064, Cd=0.634, eta_is=0.8, eta_motor=0.9)


@register_node(OP_NODE_COMPRESSED_AIR_LEAK_TEST)
class CalcNode_CompressedAirLeakTest(InterfaceNode):
    MODELE = CompressedAirLeakTest.Object
    icon = "icons/iso_essai_fuites_air.svg"
    op_code = OP_NODE_COMPRESSED_AIR_LEAK_TEST
    op_title = "Essai de fuites d'air comprimé"
    content_label_objname = "calc_node_compressed_air_leak_test"
    INPUTS = []
    OUTPUTS = []
    # BREF ENE 2009, p. 223 : compresseur de 50 kW, 3000 h/an, 20 % de fuites (2 min de marche sur 10)
    EXEMPLE = dict(t_on=120, t_off=480, P_electric=50e3, hours=3000)


@register_node(OP_NODE_BLOWDOWN_SAVINGS)
class CalcNode_BlowdownSavings(InterfaceNode):
    MODELE = BlowdownSavings.Object
    icon = "icons/iso_purge_chaudiere_economie.svg"
    op_code = OP_NODE_BLOWDOWN_SAVINGS
    op_title = "Purge de chaudière : économie"
    content_label_objname = "calc_node_blowdown_savings"
    SOCKET_POS_INPUTS = [("left", 50, 0, 0)]
    SOCKET_POS_OUTPUTS = [("right", 50, 0, 0)]
    INPUTS = [1]
    OUTPUTS = [1]
    ENTREES_FACULTATIVES = ('Steam_Inlet',)
    # BREF ENE 2009, p. 370 et 371 : 25 t/h à 25 bar effectifs, purge de 8 à 6 % de la vapeur, 5500 h, 82 %
    EXEMPLE = dict(steam_flow=6.944444, P_boiler=2601325.0, rate_before=0.08, rate_after=0.06, T_makeup_degC=20.0,
                   eta_boiler=0.82, hours=5500)


@register_node(OP_NODE_CONDENSATE_RETURN_SAVINGS)
class CalcNode_CondensateReturnSavings(InterfaceNode):
    MODELE = CondensateReturnSavings.Object
    icon = "icons/iso_retour_condensats_economie.svg"
    op_code = OP_NODE_CONDENSATE_RETURN_SAVINGS
    op_title = "Retour de condensats : économie"
    content_label_objname = "calc_node_condensate_return_savings"
    SOCKET_POS_INPUTS = [("left", 50, 0, 0)]
    SOCKET_POS_OUTPUTS = [("right", 25, 0, 0), ("right", 75, 0, 0)]
    INPUTS = [1]
    OUTPUTS = [2, 1]
    ENTREES_FACULTATIVES = ('Condensate_Inlet',)
    # BREF ENE 2009, p. 374 et 375 : 2268 kg/h de condensats détendus de 10 à 2 bar effectifs, 8760 h
    EXEMPLE = dict(condensate_flow=0.63, P_process=1101325.0, P_receiver=301325.0, return_before=1.0, flash_after=1.0,
                   T_makeup_degC=21.1, eta_boiler=0.8)


@register_node(OP_NODE_STEAM_TRAP_SURVEY)
class CalcNode_SteamTrapSurvey(InterfaceNode):
    MODELE = SteamTrapSurvey.Object
    icon = "icons/iso_releve_purgeurs.svg"
    op_code = OP_NODE_STEAM_TRAP_SURVEY
    op_title = "Relevé de purgeurs"
    content_label_objname = "calc_node_steam_trap_survey"
    INPUTS = []
    OUTPUTS = []
    # BREF ENE 2009, p. 157 : purgeur de 1,5 cm qui fuit, 16 -> 1 atm, 6000 h/an
    EXEMPLE = dict(traps=[('P1', 15, 16.212, 1.01325, 'fuite', 'procede', 6000)], eta_boiler=0.85)


@register_node(OP_NODE_BARE_FITTING_LOSS)
class CalcNode_BareFittingLoss(InterfaceNode):
    MODELE = BareFittingLoss.Object
    icon = "icons/iso_vannes_nues.svg"
    op_code = OP_NODE_BARE_FITTING_LOSS
    op_title = "Vannes et brides nues"
    content_label_objname = "calc_node_bare_fitting_loss"
    SOCKET_POS_INPUTS = [("left", 50, 0, 0)]
    INPUTS = [1]
    OUTPUTS = []
    ENTREES_FACULTATIVES = ('Inlet',)
    # BREF ENE 2009, p. 372 : vanne de 150 mm à 208 °C, housse de 25 mm, 8760 h, 80 %
    EXEMPLE = dict(T_fluid_degC=208.0, DN=150, eta_boiler=0.8)
