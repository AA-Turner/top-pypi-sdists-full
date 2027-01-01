# -*- coding: utf-8 -*-
'''CTA composite avec récupération de chaleur sur l'air extrait.'''

import pandas as pd

from AHU.GenericAHU.AirRecoveryAHU import Object as AirRecoveryAHU
from PyqtSimulator.calc_conf import OP_NODE_AIR_RECOVERY_AHU, register_node
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, air_out, fmt
from PyqtSimulator.nodes.generic_ahu_helpers import (
    AHU_SIGNAL_LABELS, AIDES_MODULES, CHAMPS_MODULES, INVITES_MODULES, ORDRE_MODULES, RESULTATS_MODULES, VISIBILITE_CHOIX,
    VISIBILITE_MODULES, ahu_signals, air_state, enabled, ensure_air_flow, montrer_modules, reglages_modules, saisie,
    tableau_modules)


@register_node(OP_NODE_AIR_RECOVERY_AHU)
class CalcNode_AirRecoveryAHU(CalcNode):
    icon = 'icons/cta_recuperation.svg'
    op_code = OP_NODE_AIR_RECOVERY_AHU
    op_title = 'CTA récupération air'
    content_label_objname = 'calc_node_air_recovery_ahu'
    # Emplacement des sockets (editable) : ("side", y%, dx_px, dy_px).
    SOCKET_POS_INPUTS = [("center", 50, -37, -22), ("center", 50, -37, 0)]
    SOCKET_POS_OUTPUTS = [("center", 50, 37, -33), ("center", 50, 37, -11)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2, 2]
    OUTPUTS = [1, 1]
    FIELDS = [
        ('target_t', 'Consigne soufflage (°C)', 18.0),
        ('target_rh', 'Consigne soufflage HR (%)', 50.0),
        ('defrost_t', 'Consigne antigivre (°C)', 5.0),
        ('efficiency', 'Efficacité récupération (%)', 70.0),
        ('exc_t', 'Récupérateur : température maximale de sortie (°C)', ''),
    ] + CHAMPS_MODULES
    FIELD_VISIBILITY = VISIBILITE_MODULES
    CHOICE_VISIBILITY = VISIBILITE_CHOIX
    FIELD_TIPS = dict(AIDES_MODULES, exc_t="Vide : la consigne de soufflage. L'échange est réduit pour ne pas la dépasser.")
    FIELD_PLACEHOLDERS = dict(INVITES_MODULES, exc_t='consigne de soufflage')
    FORM_ORDER = ['target_t', 'target_rh', 'exchange_type', 'efficiency', 'exc_t'] + ORDRE_MODULES
    CHOICES = [
        ('exchange_type', 'Récupérateur',
         ['heat plate exchanger', 'energy wheel exchanger'], 'heat plate exchanger'),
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
        ('texhaust', 'Température rejet (°C)'),
        ('flow', 'Débit soufflage (kg/s)'),
        ('Q_recovery_kW', 'Puissance récupérée (kW)'),
    ] + RESULTATS_MODULES
    SIGNAL_LABELS = AHU_SIGNAL_LABELS

    def evalOperation(self, input1, input2):
        self.df = None
        self._model = None        # pas de modèle périmé publié si le calcul échoue
        fresh = air_state(input1)
        extracted = air_state(input2)
        data = pd.DataFrame({
            'Timestamp': [pd.Timestamp.now()],
            'Supply Air flow [m3/h]': [fresh['volume_flow']],
            'Fresh Air [m3/h]': [fresh['volume_flow']],
            'Extracted Air [m3/h]': [extracted['volume_flow']],
            'Fresh Air [T°C]': [fresh['temperature']],
            'Fresh Air [HR %]': [fresh['humidity']],
            'Extracted Air [T°C]': [extracted['temperature']],
            'Extracted Air [HR %]': [extracted['humidity']],
            'Supply Air Set Point [T°C]': [self.num('target_t', 18.0)],
            'Supply Air Set Point [HR %]': [self.num('target_rh', 50.0)],
            'Defrost Coil Set Point [T°C]': [self.num('defrost_t', 5.0)],
            'Heat exchanger efficiency [%]': [self.num('efficiency', 70.0)],
        })
        config = {
            'heat_exchanger': True,
            'exchange_type': self.choice('exchange_type', 'heat plate exchanger'),
            'pre_heating_coil': enabled(self, 'preheat'),
            'heating_coil': enabled(self, 'heating', 'Oui'),
            'cooling_coil': enabled(self, 'cooling', 'Oui'),
            'humidifier': enabled(self, 'humidifier', 'Oui'),
            'humidifier_type': self.choice('humidifier_type', 'adiabatique'),
            'post_heating_coil': enabled(self, 'postheat', 'Oui'),
        }
        reglages = dict(reglages_modules(self), EXC={'T_target': saisie(self, 'exc_t')})
        model = AirRecoveryAHU(config=config, data=data, reglages=reglages)
        model.calculate()
        self.df = tableau_modules(model)
        supply = ensure_air_flow(model.Outlet)
        exhaust = ensure_air_flow(model.ExhaustOutlet)
        self.show_result('to', fmt(supply.T, '%.2f'))
        self.show_result('rho', fmt(supply.RH, '%.2f'))
        self.show_result('texhaust', fmt(exhaust.T, '%.2f'))
        self.show_result('flow', fmt(supply.F, '%.4f'))
        self._model = ahu_signals(model, supply, exhaust=exhaust)            # afficheur 921
        self.show_result('Q_recovery_kW', fmt(self._model.Q_recovery_kW, '%.2f'))
        montrer_modules(self, self._model)
        self.value = [air_out(supply), air_out(exhaust)]
        return self.value
