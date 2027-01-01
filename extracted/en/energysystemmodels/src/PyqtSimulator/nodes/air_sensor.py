# -*- coding: utf-8 -*-
'''Capteur terminal dédié aux ports d'air humide.'''

from AHU.Sensor import AirSensor
from PyqtSimulator.calc_conf import OP_NODE_AIR_SENSOR, register_node
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_air_port


@register_node(OP_NODE_AIR_SENSOR)
class CalcNode_AirSensor(CalcNode):
    #: mesure déduite du courant : 6 décimales dans le critère de point fixe (voir sensor.py)
    SIGNATURE_DECIMALS = 6
    icon = 'icons/cta_air_sensor.svg'
    op_code = OP_NODE_AIR_SENSOR
    op_title = 'Capteur air humide'
    content_label_objname = 'calc_node_air_sensor'
    # Emplacement des sockets (editable) : ("side", y%, dx_px, dy_px).
    # Mesure (entree) ancree sur le bord inferieur.
    SOCKET_POS_INPUTS = [("center", 100, 0, 0)]
    SOCKET_POS_OUTPUTS = []
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [3]
    OUTPUTS = []
    HAS_SIGNAL_SOCKET = True
    SIGNAL_PORT = False
    SENSOR_TAP_PORT = True
    LAYOUT_SATELLITE = True      # « Arranger » le pose à côté de son piquage, comme le capteur de fluide
    COMPACT_UI = True
    COMPACT_SYMBOL_ONLY = True   # pas de carte : symbole SVG + cadran au-dessus
    COMPACT_SHOW_RESULTS = True
    COMPACT_RESULT_COUNT = 1
    COMPACT_RESULTS_ABOVE_ICON = True
    COMPACT_SHOW_RESULT_LABELS = False
    COMPACT_SHOW_HINT = False
    COMPACT_ICON_SIZE = 52
    COMPACT_RESULT_STYLE = (
        'QLabel { background-color: #10202a; color: #68d8ff; '
        'border: 1px solid #6a7a88; border-radius: 4px; '
        'padding: 2px 5px; font-size: 9px; font-weight: bold; }'
    )
    COMPACT_HEIGHT = 110
    COMPACT_WIDTH = 150
    COMPACT_AUTO_WIDTH = False
    # Sélection multiple, comme le capteur sur fluide (sensor.py) : une ligne du cadran par
    # grandeur cochée, la première est la principale (`value`). CHOICES garde la vue simple.
    CHOICES = [
        ('measurement', 'Grandeur mesurée', list(AirSensor.MEASUREMENTS), 'Température'),
    ]
    MULTI_CHOICES = [
        ('measurement', 'Grandeurs mesurées', list(AirSensor.MEASUREMENTS), ['Température']),
    ]
    #: ancien choix combiné « Température et humidité » : accepté, plus proposé
    MULTI_CHOICE_ALIASES = {'measurement': AirSensor.LEGACY_MEASUREMENTS}
    #: une unité par grandeur cochée
    MULTI_CHOICE_UNITS = {'measurement': AirSensor.MEASUREMENT_UNITS}
    #: décimales des lignes du cadran APRÈS la grandeur principale, selon l'unité de la ligne
    #: (trois décimales pour une unité absente de la table). L'humidité relative en % garde
    #: l'écriture de l'ancien choix « Température et humidité » : entier, suivi de « % HR ».
    EXTRA_DECIMALS = {
        '°C': 1, 'K': 1, '°F': 1, 'g/kg air sec': 2, 'kg/kg air sec': 5, '%': 0, 'fraction': 3,
        'kg/s': 3, 'kg/h': 1, 'kg air sec/s': 3, 'kg air sec/h': 1, 'm³/h': 1, 'm³/s': 4, 'L/s': 1,
        'Nm³/h': 1, 'Nm³/s': 4, 'kJ/kg air sec': 1, 'J/kg air sec': 0,
        'bar': 3, 'kPa': 2, 'Pa': 0, 'hPa': 1,
    }
    FIELDS = [
        ('normal_t', 'Température normale (°C)', 0.0),
        ('normal_rh', 'Humidité normale (%)', 0.0),
        ('normal_p', 'Pression normale (bar abs)', 1.01325),
        ('decimals', 'Décimales affichées', 3),
    ]
    RESULTS = [
        ('display', 'Afficheur'),
        ('measurement', 'Mesure'),
        ('unit', 'Unité'),
        ('temperature', 'Température (°C)'),
        ('absolute_humidity', 'Humidité absolue (g/kg)'),
        ('relative_humidity', 'Humidité relative (%)'),
        ('humid_flow', 'Débit air humide (kg/s)'),
        ('dry_flow', 'Débit air sec (kg/s)'),
        ('volume_flow', 'Débit volumique (m³/h)'),
        ('normal_flow', 'Débit normal (Nm³/h)'),
    ]


    def evalOperation(self, input1, input2):
        model = AirSensor.Object()
        model.Inlet = make_air_port(input1)
        model.measurement_type = self.choice('measurement', 'Température')
        model.measurements = self.multi_choice('measurement')
        model.display_units = dict(self.multi_choice_units('measurement'))
        model.normal_temperature_degC = self.num('normal_t', 0.0)
        model.normal_relative_humidity_percent = self.num('normal_rh', 0.0)
        model.normal_pressure_Pa = self.num('normal_p', 1.01325) * 1e5
        model.calculate()

        decimals = max(0, min(12, int(round(self.num('decimals', 3)))))
        formatted = ('%%.%df' % decimals) % model.value
        texte = '%s %s' % (formatted, model.unit)
        for name, value, unit in model.extra_measurements:
            texte += '\n%.*f %s' % (self.EXTRA_DECIMALS.get(unit, 3), value,
                                    '% HR' if name == 'Humidité relative' and unit == '%' else unit)
        self.show_result('display', texte)
        self.fit_compact_dial(1 + len(model.extra_measurements))
        self.show_result('measurement', formatted)
        self.show_result('unit', model.unit)
        self.show_result('temperature', '%.3f' % model.temperature_degC)
        self.show_result('absolute_humidity', '%.4f' % model.absolute_humidity_gkg)
        self.show_result('relative_humidity', '%.3f' % model.relative_humidity_percent)
        self.show_result('humid_flow', '%.6f' % model.humid_mass_flow_kgs)
        self.show_result('dry_flow', '%.6f' % model.dry_mass_flow_kgs)
        self.show_result('volume_flow', '%.3f' % model.volume_flow_m3h)
        self.show_result('normal_flow', '%.3f' % model.normal_volume_flow_Nm3h)
        self.df = getattr(model, 'df', None)
        self._model = model          # expose le modele (bus de signaux : emission de la mesure)
        self.value = model.value
        return self.value
