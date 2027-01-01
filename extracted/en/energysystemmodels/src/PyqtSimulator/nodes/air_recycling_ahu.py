# -*- coding: utf-8 -*-
'''CTA composite avec mélange d'air neuf et d'air repris.'''

import pandas as pd

from AHU.GenericAHU.AirRecyclingAHU import Object as AirRecyclingAHU
from PyqtSimulator.calc_conf import OP_NODE_AIR_RECYCLING_AHU, register_node
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, air_out, fmt
from PyqtSimulator.nodes.generic_ahu_helpers import (
    AHU_SIGNAL_LABELS, AIDES_MODULES, CHAMPS_MODULES, INVITES_MODULES, ORDRE_MODULES, RESULTATS_MODULES, VISIBILITE_CHOIX,
    VISIBILITE_MODULES, ahu_signals, air_state, enabled, ensure_air_flow, montrer_modules, reglages_modules,
    tableau_modules)


@register_node(OP_NODE_AIR_RECYCLING_AHU)
class CalcNode_AirRecyclingAHU(CalcNode):
    icon = 'icons/cta_recyclage.svg'
    op_code = OP_NODE_AIR_RECYCLING_AHU
    op_title = 'CTA recyclage air'
    content_label_objname = 'calc_node_air_recycling_ahu'
    # Emplacement des sockets (editable) : ("side", y%, dx_px, dy_px).
    # Alignes sur les branches du symbole en Y (icons/cta_melange_air.svg).
    SOCKET_POS_INPUTS = [("center", 50, -37, -20), ("center", 50, -37, 20)]
    SOCKET_POS_OUTPUTS = [("center", 50, 37, 0)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2, 2]
    OUTPUTS = [1]
    FIELDS = [
        ('target_t', 'Consigne soufflage (°C)', 18.0),
        ('target_rh', 'Consigne soufflage HR (%)', 50.0),
        ('defrost_t', 'Consigne antigivre (°C)', 5.0),
    ] + CHAMPS_MODULES
    FIELD_VISIBILITY = VISIBILITE_MODULES
    CHOICE_VISIBILITY = VISIBILITE_CHOIX
    FIELD_TIPS = AIDES_MODULES
    FIELD_PLACEHOLDERS = INVITES_MODULES
    FORM_ORDER = ['target_t', 'target_rh'] + ORDRE_MODULES
    CHOICES = [
        ('preheat', 'Batterie antigivre', ['Non', 'Oui'], 'Non'),
        ('heating', 'Batterie chaude', ['Oui', 'Non'], 'Oui'),
        ('cooling', 'Batterie froide', ['Oui', 'Non'], 'Oui'),
        ('humidifier', 'Humidificateur', ['Oui', 'Non'], 'Oui'),
        ('humidifier_type', 'Type humidification', ['adiabatique', 'vapeur'], 'adiabatique'),
        ('postheat', 'Batterie post-chauffage', ['Oui', 'Non'], 'Oui'),
    ]
    RESULTS = [
        ('to', 'Température soufflage (°C)'),
        ('rho', 'Humidité soufflage (%)'),
        ('flow', 'Débit soufflage (kg/s)'),
        ('recycling', 'Taux recyclage (%)'),
    ] + RESULTATS_MODULES
    SIGNAL_LABELS = AHU_SIGNAL_LABELS

    def evalOperation(self, input1, input2):
        self.df = None
        self._model = None        # pas de modèle périmé publié si le calcul échoue
        fresh = air_state(input1)
        recycled = air_state(input2)
        total_volume = fresh['volume_flow'] + recycled['volume_flow']
        if total_volume <= 0:
            raise ValueError('Le débit total de la CTA doit être positif')
        recycling = 100.0 * recycled['volume_flow'] / total_volume
        data = pd.DataFrame({
            'Timestamp': [pd.Timestamp.now()],
            'Supply Air flow [m3/h]': [total_volume],
            'Mix Recycled Air [%]': [recycling],
            'Fresh Air [T°C]': [fresh['temperature']],
            'Fresh Air [HR %]': [fresh['humidity']],
            'Recycled Air [T°C]': [recycled['temperature']],
            'Recycled Air [HR %]': [recycled['humidity']],
            'Supply Air Set Point [T°C]': [self.num('target_t', 18.0)],
            'Supply Air Set Point [HR %]': [self.num('target_rh', 50.0)],
            'Defrost Coil Set Point [T°C]': [self.num('defrost_t', 5.0)],
        })
        config = {
            'recycling': True,
            'pre_heating_coil': enabled(self, 'preheat'),
            'heating_coil': enabled(self, 'heating', 'Oui'),
            'cooling_coil': enabled(self, 'cooling', 'Oui'),
            'humidifier': enabled(self, 'humidifier', 'Oui'),
            'humidifier_type': self.choice('humidifier_type', 'adiabatique'),
            'post_heating_coil': enabled(self, 'postheat', 'Oui'),
        }
        model = AirRecyclingAHU(config=config, data=data, reglages=reglages_modules(self))
        model.calculate()
        self.df = tableau_modules(model)
        outlet = ensure_air_flow(model.Outlet)
        self.show_result('to', fmt(outlet.T, '%.2f'))
        self.show_result('rho', fmt(outlet.RH, '%.2f'))
        self.show_result('flow', fmt(outlet.F, '%.4f'))
        self.show_result('recycling', fmt(recycling, '%.2f'))
        self._model = ahu_signals(model, outlet, recycling_pct=recycling)   # afficheur 921
        montrer_modules(self, self._model)
        self.value = air_out(outlet)
        return self.value
