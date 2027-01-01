# -*- coding: utf-8 -*-
"""Audit énergétique, bâtiment : test d'étanchéité à l'air, degrés-jours mensuels à toute base, économies d'eau chaude.

Nœuds autonomes (sans prise) construits depuis l'``INTERFACE`` de leur classe ; tous les résultats sont émis en signaux.
Les degrés-jours (``hdd``) se relient à ``degree_days`` du nœud « Chauffage par degrés-jours ».
"""
from PyqtSimulator.calc_conf import (
    register_node, OP_NODE_AIR_LEAKAGE_TEST, OP_NODE_HOT_WATER_SAVINGS, OP_NODE_MONTHLY_DEGREE_DAYS)
from PyqtSimulator.interface_node import InterfaceNode

from Building import AirLeakageTest, HotWaterSavings, MonthlyDegreeDays


@register_node(OP_NODE_AIR_LEAKAGE_TEST)
class CalcNode_AirLeakageTest(InterfaceNode):
    MODELE = AirLeakageTest.Object
    icon = "icons/etancheite_air.svg"
    op_code = OP_NODE_AIR_LEAKAGE_TEST
    op_title = "Test d'étanchéité à l'air"
    content_label_objname = "calc_node_air_leakage_test"
    INPUTS = []
    OUTPUTS = []
    # Krarti 2011, ex. 6.1 p. PDF 143-145, essai en pression, 28 350 pi³ ; publié : n 0,679, 331 cfm et 0,70 vol/h
    EXEMPLE = dict(
        pressure_Pa=[7, 7.5, 8.5, 11, 10.5, 12.5, 13, 14.2, 16, 18.5, 20.5, 24.5, 28.5, 32.5],
        flow_m3_h=[3398, 3823, 4163, 4842, 4290, 5352, 5437, 5651, 6286, 6711, 7221, 8240, 9005, 10194],
        volume_m3=802.8, air_density=1.009, dT_K=7.683, wind_m_s=3.8, stories=2, shelter_class=4)


@register_node(OP_NODE_MONTHLY_DEGREE_DAYS)
class CalcNode_MonthlyDegreeDays(InterfaceNode):
    MODELE = MonthlyDegreeDays.Object
    icon = "icons/degres_jours_mensuels.svg"
    op_code = OP_NODE_MONTHLY_DEGREE_DAYS
    op_title = "Degrés-jours mensuels"
    content_label_objname = "calc_node_monthly_degree_days"
    INPUTS = []
    OUTPUTS = []
    # ASHRAE Fundamentals 2021, ch. 14, ex. 10 : Atlanta, octobre ; publié : 19,4 et 96,9 K.j
    EXEMPLE = dict(T_mean_C=[17.5], sd_C=3.93, days=[31], base_heating_C=15.0)


@register_node(OP_NODE_HOT_WATER_SAVINGS)
class CalcNode_HotWaterSavings(InterfaceNode):
    MODELE = HotWaterSavings.Object
    icon = "icons/economie_eau_chaude.svg"
    op_code = OP_NODE_HOT_WATER_SAVINGS
    op_title = "Économies d'eau chaude"
    content_label_objname = "calc_node_hot_water_savings"
    INPUTS = []
    OUTPUTS = []
    # Krarti 2011, ex. 15.1 p. PDF 326 : pomme de douche 2,5 → 1,6 gal/min ; publié : 5 400 gal, 763 kWh et 75 $ par an
    EXEMPLE = dict(flow_L_min=9.4635, minutes=10.0, uses_per_day=2.0, days=300.0, T_use_C=43.333, T_cold_C=12.778,
                   efficiency=0.95, flow_after_L_min=6.0567, energy_price=0.07, water_price=1.0567)
