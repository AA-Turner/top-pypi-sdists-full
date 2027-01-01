# -*- coding: utf-8 -*-
"""Audit énergétique, coût de l'électricité : facture générique et stockage de glace.

Deux nœuds autonomes (sans prise) construits depuis l'``INTERFACE`` des classes ; tous les résultats sont émis en signaux.
"""
from PyqtSimulator.calc_conf import register_node, OP_NODE_GENERIC_TARIFF, OP_NODE_ICE_STORAGE_STRATEGY
from PyqtSimulator.interface_node import InterfaceNode

from Facture import GenericTariff
from ThermodynamicCycles.Refrigeration import IceStorageStrategy


@register_node(OP_NODE_GENERIC_TARIFF)
class CalcNode_GenericTariff(InterfaceNode):
    MODELE = GenericTariff.Object
    icon = "icons/facture_generique.svg"
    op_code = OP_NODE_GENERIC_TARIFF
    op_title = "Facture d'électricité générique"
    content_label_objname = "calc_node_generic_tariff"
    INPUTS = []
    OUTPUTS = []
    # Capehart 2008, ex. 3-1 p. PDF 121 : 7 409,26 € publiés ; septembre = 720 h
    EXEMPLE = dict(energy_kWh=54000.0, energy_price=[0.03528, 0.03113], energy_blocks=[2000000], energy_adder=0.0115,
                   demand_kW=250.0, demand_price=13.27, previous_peak_kW=500.0, ratchet_fraction=0.65, power_factor=0.75,
                   power_factor_rule='seuil', power_factor_reference=0.80, fixed_charge=151.0, tax_pct=6.0, hours=720.0,
                   currency='€')


# champs « nombre ou liste » : un défaut numérique ferait refuser la liste par la vérification des saisies ; en texte, le
# champ est lu par ``InterfaceNode._valeur``, qui accepte les deux et refuse un texte illisible
CalcNode_GenericTariff.FIELDS = [
    (k, libelle, str(defaut) if k in ('energy_kWh', 'energy_price', 'demand_price') else defaut)
    for k, libelle, defaut in CalcNode_GenericTariff.FIELDS]


@register_node(OP_NODE_ICE_STORAGE_STRATEGY)
class CalcNode_IceStorageStrategy(InterfaceNode):
    MODELE = IceStorageStrategy.Object
    icon = "icons/stockage_glace.svg"
    op_code = OP_NODE_ICE_STORAGE_STRATEGY
    op_title = "Stockage de glace"
    content_label_objname = "calc_node_ice_storage_strategy"
    INPUTS = []
    OUTPUTS = []
    # Beggs 2009, ex. 13.1 p. PDF 288 : 5 210 kWh et 620 kW publiés, répartition horaire choisie ; 341,6 kW et 1 793,6 kWh
    EXEMPLE = dict(load_profile=[0, 0, 0, 0, 0, 0, 0, 0, 400, 440, 480, 520, 560, 600, 620, 590, 540, 460, 0, 0, 0, 0, 0, 0],
                   offpeak_start=0.0, offpeak_end=7.0, COP_direct=3.0, COP_ice=2.25, ice_capacity_factor=0.75,
                   price_peak=0.055, price_offpeak=0.0257, days=365.0, chiller_cost=240.0, storage_cost=25.0, currency='£')
