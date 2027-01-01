# -*- coding: utf-8 -*-
"""Utilités industrielles, comptage et cuves : nœuds à raccords (VB117).

Champs, choix, résultats et ordre des raccords viennent de l'``INTERFACE`` de chaque classe
(``PyqtSimulator.interface_node``). Les valeurs pré-remplies sont celles du cas indiqué ;
les courants d'entrée viennent des nœuds amont.
"""
from PyqtSimulator.calc_conf import (
    register_node, OP_NODE_ADSORPTION_DRYER,
    OP_NODE_REFRIGERATED_DRYER,
    OP_NODE_DEAERATOR,
    OP_NODE_HYDRAULIC_SEPARATOR,
    OP_NODE_CONDENSING_ECONOMIZER,
    OP_NODE_DP_METER,
    OP_NODE_DP_METER_DESIGN,
    OP_NODE_THERMAL_ENERGY_METER,
    OP_NODE_CONVECTIVE_DRYER,
    OP_NODE_VOLUMETRIC_PUMP,
    OP_NODE_STEAM_BOILER,
    OP_NODE_SURFACE_CONDENSER,
    OP_NODE_SURFACE_CONDENSER_BEHAVIOR,
    OP_NODE_SURFACE_CONDENSER_DESIGN,
    OP_NODE_AGITATOR,
    OP_NODE_BATCH_VESSEL)
from PyqtSimulator.interface_node import InterfaceNode

from ThermodynamicCycles.AirDryer import AdsorptionDryer
from ThermodynamicCycles.AirDryer import RefrigeratedDryer
from ThermodynamicCycles.Deaerator import Deaerator
from ThermodynamicCycles.HydraulicSeparator import HydraulicSeparator
from ThermodynamicCycles.CondensingEconomizer import CondensingEconomizer
from ThermodynamicCycles.Metering import DifferentialPressureMeter
from ThermodynamicCycles.Metering import DifferentialPressureMeterDesign
from ThermodynamicCycles.Metering import ThermalEnergyMeter
from ThermodynamicCycles.ProcessDryer import ConvectiveDryer
from ThermodynamicCycles.Pump import VolumetricPump
from ThermodynamicCycles.SteamBoiler import SteamBoiler
from ThermodynamicCycles.SurfaceCondenser import SurfaceCondenser
from ThermodynamicCycles.Tank import Agitator
from ThermodynamicCycles.Tank import BatchVessel


@register_node(OP_NODE_ADSORPTION_DRYER)
class CalcNode_AdsorptionDryer(InterfaceNode):
    MODELE = AdsorptionDryer.Object
    icon = "icons/iso_secheur_adsorption.svg"
    op_code = OP_NODE_ADSORPTION_DRYER
    op_title = "Sécheur d'air à adsorption"
    content_label_objname = "calc_node_adsorption_dryer"
    SOCKET_POS_INPUTS = [("left", 50, 0, 0)]
    SOCKET_POS_OUTPUTS = [("right", 33, 0, 0), ("right", 66, 0, 0)]
    INPUTS = [2]
    OUTPUTS = [1, 1]
    # Atlas Copco 2015, § 2.4.1
    EXEMPLE = {}


@register_node(OP_NODE_REFRIGERATED_DRYER)
class CalcNode_RefrigeratedDryer(InterfaceNode):
    MODELE = RefrigeratedDryer.Object
    icon = "icons/iso_secheur_frigo.svg"
    op_code = OP_NODE_REFRIGERATED_DRYER
    op_title = "Sécheur d'air frigorifique"
    content_label_objname = "calc_node_refrigerated_dryer"
    SOCKET_POS_INPUTS = [("left", 50, 0, 0)]
    SOCKET_POS_OUTPUTS = [("right", 33, 0, 0), ("right", 66, 0, 0)]
    INPUTS = [2]
    OUTPUTS = [1, 1]
    # Atlas Copco 2015, § 5.4.1 p. 118 : point de rosée +6 °C
    EXEMPLE = dict(PDP_C=6.0)


@register_node(OP_NODE_DEAERATOR)
class CalcNode_Deaerator(InterfaceNode):
    MODELE = Deaerator.Object
    icon = "icons/iso_ballon_botte.svg"
    op_code = OP_NODE_DEAERATOR
    op_title = "Dégazeur thermique"
    content_label_objname = "calc_node_deaerator"
    SOCKET_POS_INPUTS = [("left", 25, 0, 0), ("left", 50, 0, 0), ("left", 75, 0, 0)]
    SOCKET_POS_OUTPUTS = [("right", 33, 0, 0), ("right", 66, 0, 0)]
    INPUTS = [2, 2, 2]
    OUTPUTS = [1, 1]
    ENTREES_FACULTATIVES = ('Inlet_condensate',)
    # Spirax Sarco 2007, ex. 3.21.1 : 334 kg/h de vapeur
    EXEMPLE = dict(P_bar=1.2090)


@register_node(OP_NODE_HYDRAULIC_SEPARATOR)
class CalcNode_HydraulicSeparator(InterfaceNode):
    MODELE = HydraulicSeparator.Object
    icon = "icons/iso_bouteille_decouplage.svg"
    op_code = OP_NODE_HYDRAULIC_SEPARATOR
    op_title = "Bouteille de découplage"
    content_label_objname = "calc_node_hydraulic_separator"
    SOCKET_POS_INPUTS = [("left", 33, 0, 0), ("left", 66, 0, 0)]
    SOCKET_POS_OUTPUTS = [("right", 33, 0, 0), ("right", 66, 0, 0)]
    INPUTS = [2, 2]
    OUTPUTS = [1, 1]
    # Wang 2001, table 7.8 p. 7.42
    EXEMPLE = {}


@register_node(OP_NODE_CONDENSING_ECONOMIZER)
class CalcNode_CondensingEconomizer(InterfaceNode):
    MODELE = CondensingEconomizer.Object
    icon = "icons/iso_economiseur.svg"
    op_code = OP_NODE_CONDENSING_ECONOMIZER
    op_title = "Économiseur à condensation"
    content_label_objname = "calc_node_condensing_economizer"
    SOCKET_POS_INPUTS = [("left", 50, 0, 0)]
    SOCKET_POS_OUTPUTS = [("right", 50, 0, 0)]
    INPUTS = [2]
    OUTPUTS = [1]
    # fumées de méthane, 15 % d'excès d'air ; données d'essai, pas un cas publié
    EXEMPLE = dict(F_fumees_kg_s=1.0, T_fumees_entree_degC=150.0, T_fumees_sortie_degC=35.0,
                   composition={'CO2': 0.083612, 'H2O': 0.167224, 'O2': 0.025084, 'N2': 0.72408})


@register_node(OP_NODE_DP_METER)
class CalcNode_DifferentialPressureMeter(InterfaceNode):
    MODELE = DifferentialPressureMeter.Object
    icon = "icons/iso_diaphragme_mesure.svg"
    op_code = OP_NODE_DP_METER
    op_title = "Débitmètre à organe déprimogène"
    content_label_objname = "calc_node_dp_meter"
    SOCKET_POS_INPUTS = [("left", 50, 0, 0)]
    SOCKET_POS_OUTPUTS = [("right", 50, 0, 0)]
    INPUTS = [2]
    OUTPUTS = [1]
    # Çengel et Cimbala 2013, 8-113 p. 8-86 (600/300 mm)
    EXEMPLE = dict(D=0.6, d=0.3, C_impose=0.61)


@register_node(OP_NODE_DP_METER_DESIGN)
class CalcNode_DifferentialPressureMeterDesign(InterfaceNode):
    MODELE = DifferentialPressureMeterDesign.Object
    icon = "icons/iso_diaphragme_dim.svg"
    op_code = OP_NODE_DP_METER_DESIGN
    op_title = "Diaphragme (dimensionnement)"
    content_label_objname = "calc_node_dp_meter_design"
    SOCKET_POS_INPUTS = [("left", 50, 0, 0)]
    SOCKET_POS_OUTPUTS = []
    INPUTS = [2]
    OUTPUTS = []
    # même problème lu à l'envers : orifice de 30 cm
    EXEMPLE = dict(D=0.6, dP_max=40250.0, C_impose=0.61)


@register_node(OP_NODE_THERMAL_ENERGY_METER)
class CalcNode_ThermalEnergyMeter(InterfaceNode):
    MODELE = ThermalEnergyMeter.Object
    icon = "icons/iso_cpt_thermique.svg"
    op_code = OP_NODE_THERMAL_ENERGY_METER
    op_title = "Compteur d'énergie thermique"
    content_label_objname = "calc_node_thermal_energy_meter"
    SOCKET_POS_INPUTS = [("left", 33, 0, 0), ("left", 66, 0, 0)]
    SOCKET_POS_OUTPUTS = []
    INPUTS = [2, 2]
    OUTPUTS = []
    # incertitudes-types : exemple de la documentation
    EXEMPLE = dict(u_flow=0.01, u_T=0.1)


@register_node(OP_NODE_CONVECTIVE_DRYER)
class CalcNode_ConvectiveDryer(InterfaceNode):
    MODELE = ConvectiveDryer.Object
    icon = "icons/iso_secheur.svg"
    op_code = OP_NODE_CONVECTIVE_DRYER
    op_title = "Séchoir convectif"
    content_label_objname = "calc_node_convective_dryer"
    SOCKET_POS_INPUTS = [("left", 50, 0, 0)]
    SOCKET_POS_OUTPUTS = [("right", 50, 0, 0)]
    INPUTS = [2]
    OUTPUTS = [1]
    # Perry 2008, § 12, ex. 15 p. 12-26 : 100 kg/h, sortie 106 °C
    EXEMPLE = dict(mode='temperature_sortie', F_produit_kg_s=0.0277778, x_eau_in=0.20, x_eau_out=0.01,
                   cp_solide_J_kgK=2500.0, T_produit_in_degC=20.0, T_produit_out_degC=90.0, T_air_sechoir_degC=170.0)


@register_node(OP_NODE_VOLUMETRIC_PUMP)
class CalcNode_VolumetricPump(InterfaceNode):
    MODELE = VolumetricPump.Object
    icon = "icons/iso_pompe_vol.svg"
    op_code = OP_NODE_VOLUMETRIC_PUMP
    op_title = "Pompe volumétrique"
    content_label_objname = "calc_node_volumetric_pump"
    SOCKET_POS_INPUTS = [("left", 50, 0, 0)]
    SOCKET_POS_OUTPUTS = [("right", 50, 0, 0)]
    INPUTS = [2]
    OUTPUTS = [1]
    # Karassik 2008, § 3.8 p. 3.145-3.148 : 550 tr/min, 50 psi, 30 SSU
    EXEMPLE = dict(V_rev=0.000643520, N_rpm=550.0, Pdischarge_bar=5.44738, slip_m3h=1.90786, P_visc=745.7)


@register_node(OP_NODE_STEAM_BOILER)
class CalcNode_SteamBoiler(InterfaceNode):
    MODELE = SteamBoiler.Object
    icon = "icons/iso_chaudiere_te.svg"
    op_code = OP_NODE_STEAM_BOILER
    op_title = "Chaudière vapeur à tubes d'eau"
    content_label_objname = "calc_node_steam_boiler"
    SOCKET_POS_INPUTS = [("left", 50, 0, 0)]
    SOCKET_POS_OUTPUTS = [("right", 25, 0, 0), ("right", 50, 0, 0), ("right", 75, 0, 0)]
    INPUTS = [2]
    OUTPUTS = [1, 1, 1]
    # Ganapathy 2003, table 3.4, pleine charge : 118,71 MMBtu/h
    EXEMPLE = dict(P_drum_bar=35.4871, T_steam_C=398.889, T_eco_out_C=190.0, blowdown_ratio=0.01,
                   flue_gas_temperature_C=163.889, excess_air_pct=15.0, ambient_temperature_C=26.6667,
                   ambient_RH=0.6, design_useful_heat_kW=34790.5, unaccounted_loss_pct=0.5)


@register_node(OP_NODE_SURFACE_CONDENSER)
class CalcNode_SurfaceCondenser(InterfaceNode):
    MODELE = SurfaceCondenser.Object
    icon = "icons/iso_condenseur_consigne.svg"
    op_code = OP_NODE_SURFACE_CONDENSER
    op_title = "Condenseur de surface (consigne)"
    content_label_objname = "calc_node_surface_condenser"
    SOCKET_POS_INPUTS = [("left", 33, 0, 0), ("left", 66, 0, 0)]
    SOCKET_POS_OUTPUTS = [("right", 33, 0, 0), ("right", 66, 0, 0)]
    INPUTS = [2, 2]
    OUTPUTS = [1, 1]
    # Çengel et Ghajar 2015, ex. 11-3 p. 667 : 1 087 kW
    EXEMPLE = dict(P_cond_bar=0.0424697, T_water_out_degC=22.0)


@register_node(OP_NODE_SURFACE_CONDENSER_BEHAVIOR)
class CalcNode_SurfaceCondenserBehavior(InterfaceNode):
    MODELE = SurfaceCondenser.SurfaceCondenserBehavior
    icon = "icons/iso_condenseur_existant.svg"
    op_code = OP_NODE_SURFACE_CONDENSER_BEHAVIOR
    op_title = "Condenseur de surface (existant)"
    content_label_objname = "calc_node_surface_condenser_behavior"
    SOCKET_POS_INPUTS = [("left", 33, 0, 0), ("left", 66, 0, 0)]
    SOCKET_POS_OUTPUTS = [("right", 33, 0, 0), ("right", 66, 0, 0)]
    INPUTS = [2, 2]
    OUTPUTS = [1, 1]
    # Çengel et Ghajar 2015, ex. 11-3 à l'envers : UA = 94,5 kW/K
    EXEMPLE = dict(UA=94500.0)


@register_node(OP_NODE_SURFACE_CONDENSER_DESIGN)
class CalcNode_SurfaceCondenserDesign(InterfaceNode):
    MODELE = SurfaceCondenser.SurfaceCondenserDesign
    icon = "icons/iso_condenseur_dim.svg"
    op_code = OP_NODE_SURFACE_CONDENSER_DESIGN
    op_title = "Condenseur de surface (dimensionnement)"
    content_label_objname = "calc_node_surface_condenser_design"
    SOCKET_POS_INPUTS = [("left", 33, 0, 0), ("left", 66, 0, 0)]
    SOCKET_POS_OUTPUTS = [("right", 33, 0, 0), ("right", 66, 0, 0)]
    INPUTS = [2, 2]
    OUTPUTS = [1, 1]
    # Çengel et Ghajar 2015, ex. 11-3 : 45 m2
    EXEMPLE = dict(P_cond_bar=0.0424697, T_water_out_degC=22.0, U=2100.0)


@register_node(OP_NODE_AGITATOR)
class CalcNode_Agitator(InterfaceNode):
    MODELE = Agitator.Object
    icon = "icons/iso_agitateur.svg"
    op_code = OP_NODE_AGITATOR
    op_title = "Agitateur de cuve"
    content_label_objname = "calc_node_agitator"
    SOCKET_POS_INPUTS = [("left", 50, 0, 0)]
    SOCKET_POS_OUTPUTS = [("right", 50, 0, 0)]
    INPUTS = [2]
    OUTPUTS = [1]
    # Roustan 2002, J 3 800 § 5 p. 16 (défauts de la classe)
    EXEMPLE = {}


@register_node(OP_NODE_BATCH_VESSEL)
class CalcNode_BatchVessel(InterfaceNode):
    MODELE = BatchVessel.Object
    icon = "icons/iso_double_enveloppe.svg"
    op_code = OP_NODE_BATCH_VESSEL
    op_title = "Cuve discontinue (chauffe ou refroidissement)"
    content_label_objname = "calc_node_batch_vessel"
    SOCKET_POS_INPUTS = [("left", 50, 0, 0)]
    SOCKET_POS_OUTPUTS = [("right", 50, 0, 0)]
    INPUTS = [2]
    OUTPUTS = [1]
    # défauts de la classe ; les cas de Kern 1950 sont dans les tests
    EXEMPLE = {}
