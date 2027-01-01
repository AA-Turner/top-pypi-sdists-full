# -*- coding: utf-8 -*-
'''Nœud capteur terminal configurable, à brancher sur une sortie d'équipement.'''

from PyqtSimulator.calc_conf import OP_NODE_SENSOR, register_node
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port
from PyqtSimulator.nodes.absorption_helpers import is_solution_stream, make_solution_port
from ThermodynamicCycles.Sensor import Sensor
from PyqtSimulator.nodes.signal_bus import scene_time


@register_node(OP_NODE_SENSOR)
class CalcNode_Sensor(CalcNode):
    #: décimales de la valeur dans le critère de point fixe d'une scène (défaut des nœuds : 9).
    #: Un capteur lit T par inversion de (P, h) : au-delà de 1e-6 sa valeur n'est que du bruit
    #: numérique, différent d'un système à l'autre. Mesuré le 24/12/2026 sur « Air comprimé -
    #: compresseur tout-ou-rien » : courants stables à la passe 4, capteurs à 39,145379103 puis
    #: 39,145379102 ; point fixe à la 6e passe sur 6 permises sous Windows, non convergé sous Linux.
    SIGNATURE_DECIMALS = 6
    icon = 'icons/iso_instrument_salle_controle.svg'  # ISO 14617-6 réf 1101
    op_code = OP_NODE_SENSOR
    op_title = 'Capteur'
    content_label_objname = 'calc_node_sensor'
    # Emplacement des sockets (editable) : ("side", y%, dx_px, dy_px).
    # Mesure (entree) ancree sur le bord inferieur.
    SOCKET_POS_INPUTS = [("center", 100, 0, 0)]
    SOCKET_POS_OUTPUTS = []
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2]
    OUTPUTS = []
    # Le capteur est terminal pour le FLUX, mais doit emettre une mesure via
    # la socket de SIGNAL (ex: boucle de regulation PID).
    HAS_SIGNAL_SOCKET = True
    # Ne pas marquer TOUTES les liaisons du nœud comme "signal" : seule la
    # socket type 5 doit porter le style pointillé personnalisé.
    SIGNAL_PORT = False
    # Active un style dedie pour la liaison de prise de mesure (flux -> capteur)
    # afin de la differencier des liaisons de transport process.
    SENSOR_TAP_PORT = True
    #: « Arranger » le pose au-dessus de son piquage, perpendiculaire à la
    #: ligne, au lieu de le ranger dans une colonne (scene_layout).
    LAYOUT_SATELLITE = True
    COMPACT_UI = True
    COMPACT_SYMBOL_ONLY = True   # pas de carte : symbole SVG + cadran au-dessus
    COMPACT_SHOW_RESULTS = True
    COMPACT_RESULT_COUNT = 1
    COMPACT_RESULTS_ABOVE_ICON = True
    COMPACT_SHOW_RESULT_LABELS = False
    COMPACT_SHOW_HINT = False
    COMPACT_ICON_SIZE = 52
    COMPACT_RESULTS_ICON_GAP = 0
    COMPACT_RESULT_STYLE = (
        'QLabel { background-color: #101820; color: #5cff72; '
        'border: 1px solid #6a7a88; border-radius: 4px; '
        'padding: 2px 5px; font-size: 9px; font-weight: bold; }'   # pas de marge negative : le bas n'est pas rogne
    )
    COMPACT_HEIGHT = 110
    COMPACT_WIDTH = 150
    COMPACT_AUTO_WIDTH = False
    # « Grandeurs mesurées » est une SÉLECTION MULTIPLE : une ligne du dialogue par grandeur,
    # avec sa case à cocher et sa liste d'unités ; une ligne du cadran par grandeur cochée, dans
    # l'ordre où elles ont été cochées, chacune dans son unité. La grandeur principale (`value`,
    # champ « Décimales affichées ») est la première grandeur numérique cochée.
    # La sélection ne règle que le cadran : une liaison de signal transporte n'importe quelle
    # grandeur du modèle, dans son unité de base (menu « Configurer la liaison de signal »).
    # Les deux CHOICES sont les vues simples de cette sélection (grandeur principale et son
    # unité) : elles ne sont plus dans le dialogue, restent lues dans les scènes héritées et
    # écrites pour le solveur nodal et les versions précédentes.
    CHOICES = [
        ('measurement', 'Grandeur mesurée', list(Sensor.MEASUREMENTS), 'Température'),
        ('display_unit', 'Unité affichée', Sensor.units_for_measurement('Température'), '°C'),
    ]
    MULTI_CHOICES = [
        ('measurement', 'Grandeurs mesurées', list(Sensor.MEASUREMENTS), ['Température']),
    ]
    #: une unité par grandeur cochée (l'état du fluide n'en a pas)
    MULTI_CHOICE_UNITS = {'measurement': {name: units for name, units in Sensor.MEASUREMENT_UNITS.items()
                                          if name not in Sensor.TEXT_MEASUREMENTS}}
    #: ancienne liste « Unité affichée » : l'unité de la grandeur principale
    MULTI_CHOICE_UNIT_CHOICE = {'measurement': 'display_unit'}
    #: ancien choix combiné « Température et pression » : accepté, plus proposé
    MULTI_CHOICE_ALIASES = {'measurement': Sensor.LEGACY_MEASUREMENTS}
    #: l'état du fluide est un texte : jamais grandeur principale
    MULTI_CHOICE_NON_PRINCIPAL = {'measurement': list(Sensor.TEXT_MEASUREMENTS)}
    CHOICE_OPTIONS_BY_CHOICE = {
        'display_unit': ('measurement', Sensor.MEASUREMENT_UNITS),
    }
    #: décimales des lignes du cadran APRÈS la grandeur principale, selon l'unité de la ligne
    #: (trois décimales pour une unité absente de la table). Le bar garde les deux décimales de
    #: l'ancien choix « Température et pression ».
    EXTRA_DECIMALS = {
        '°C': 1, 'K': 1, '°F': 1, 'bar': 2, 'kPa': 1, 'Pa': 0, 'MPa': 4, 'psi': 1,
        'kg/s': 3, 'kg/h': 1, 'g/s': 1, 't/h': 3, 'm³/h': 2, 'm³/s': 5, 'L/s': 3, 'L/min': 1,
        'Nm³/h': 2, 'Nm³/s': 5, 'NL/min': 1, 'kJ/kg': 1, 'J/kg': 0, 'Wh/kg': 2,
        'kg/m³': 2, 'g/cm³': 5, '%': 1, 'fraction': 3, '-': 3,
    }
    #: ligne d'une grandeur cochée qui n'existe pas pour ce fluide
    UNAVAILABLE = '—'
    FIELDS = [
        ('normal_t', 'Température normale (°C)', 0.0),
        ('normal_p', 'Pression normale (bar abs)', 1.01325),
        ('decimals', 'Décimales affichées', 1),
        # Constante de temps de l'élément sensible (donnée constructeur) ;
        # 0 = instantané (historique). N'agit que sous l'horloge d'un
        # régulateur qui fait avancer le temps (PID adaptatif).
        ('tau', 'Constante de temps (s, 0 = instantané)', 0.0),
    ]
    RESULTS = [
        ('display', 'Afficheur'),
        ('measurement', 'Mesure'),
        ('unit', 'Unité'),
        ('temperature', 'Température (°C)'),
        ('pressure', 'Pression (bar)'),
        ('mass_flow', 'Débit massique (kg/s)'),
        ('volume_flow', 'Débit réel (m³/h)'),
        ('normal_flow', 'Débit normal (Nm³/h)'),
        ('humidity', 'Humidité relative (%)'),
        ('vapor_quality', 'Titre vapeur (-)'),
        ('phase', 'État du fluide'),
    ]

    def initSettings(self):
        super().initSettings()
        # Expose un modele des l'initialisation pour que la boite de liaison
        # de signal puisse lister les grandeurs emises avant le 1er calcul.
        self._model = Sensor.Object()
        self._lag_state = None   # memoire du retard du 1er ordre


    # --- protocole d'équipement à mémoire (nœud « Séries chronologiques ») ---
    # La mémoire du retard du 1er ordre avance avec l'horloge de scène ; une
    # simulation sur toute la série repart d'une sonde sans passé (sinon la 2e
    # simulation reprend l'état de fin de la 1re : « le temps recule »).
    _time_pending = False

    def reset_time_state(self):
        self._lag_state = None
        self._time_pending = False

    def arm_time_step(self, dt_s):
        self._time_pending = True

    def time_step_pending(self):
        return bool(self._time_pending)

    def time_memory_active(self):
        """Vrai si la sonde garde un passé d'un pas au suivant (constante de temps non nulle)."""
        return max(0.0, self.num('tau', 0.0)) > 0.0

    def _display_lines(self, model, formatted_value, decimals):
        """Lignes du cadran : une par grandeur cochée, dans l'ordre de la sélection."""
        principal = Sensor.principal_measurement(model.measurements)
        extras = {name: (value, unit) for name, value, unit in model.extra_measurements}
        lines = []
        for name in model.measurements:
            if name == principal:
                value, unit, shown = model.value, model.unit, formatted_value
                if name == 'Titre vapeur' and unit == '-':
                    # une fraction à une décimale ne dit rien : trois décimales au moins
                    shown = '%.*f' % (max(3, decimals), value)
            else:
                value, unit = extras[name]
                if name == 'Titre vapeur' and value is None:
                    # hors saturation le titre n'existe pas : la ligne dit l'état, jamais 0 ni 1
                    lines.append(model.phase or 'x ' + self.UNAVAILABLE)
                    continue
                if value is None:
                    lines.append(self.UNAVAILABLE)
                    continue
                if name in Sensor.TEXT_MEASUREMENTS:
                    lines.append(str(value))
                    continue
                shown = '%.*f' % (self.EXTRA_DECIMALS.get(unit, 3), value)
            if name == 'Titre vapeur':
                lines.append('x = %s' % shown if unit == '-' else 'x = %s %s' % (shown, unit))
            else:
                lines.append('%s %s' % (shown, unit))
        return lines

    #: épargné à lectures identiques (CalcNode.MEMO_EVAL), sauf constante de temps (mémoire du retard)
    MEMO_EVAL = True

    def memo_eval_extra(self):
        return None if max(0.0, self.num('tau', 0.0)) > 0.0 else ()

    def memo_eval_rejoue(self):
        self._time_pending = False

    def evalOperation(self, input1, input2):
        # Entrée non connectée / amont invalide : ne pas planter (make_fluid_port
        # sur None -> TypeError). Le capteur reste simplement sans mesure.
        if input1 is None:
            self.markInvalid()
            self.grNode.setToolTip("Entrée non connectée")
            self.value = None
            return None
        if is_solution_stream(input1):
            inlet = make_solution_port(input1)
            inlet.P = inlet.P_solution_kPa * 1000.0
            inlet.h = inlet.h_solution_kJ * 1000.0
        else:
            inlet = make_fluid_port(input1)
        model = Sensor.Object()
        # Le capteur est terminal : il observe directement le port amont sans
        # recopier ni modifier son état.
        model.Inlet = inlet
        model.measurement_type = self.choice('measurement', 'Température')
        model.measurements = self.multi_choice('measurement')
        model.display_units = dict(self.multi_choice_units('measurement'))
        model.display_unit = self.choice('display_unit', None)
        model.normal_temperature_K = self.num('normal_t', 0.0) + 273.15
        model.normal_pressure_Pa = self.num('normal_p', 1.01325) * 1e5
        tau = max(0.0, self.num('tau', 0.0))
        if tau > 0.0:
            clock = scene_time(getattr(self, 'scene', None))
            if clock is None:
                self._lag_state = None          # regime permanent
            model.time_constant_s = tau
            model.lag_state = self._lag_state
            model.Timestamp = clock
        model.calculate()
        if tau > 0.0:
            self._lag_state = model.lag_state
        self._time_pending = False
        self._model = model

        decimals = max(0, min(12, int(round(self.num('decimals', 1)))))
        pattern = '%%.%df' % decimals
        formatted_value = pattern % model.value
        lines = self._display_lines(model, formatted_value, decimals)
        self.show_result('display', '\n'.join(lines))
        self.fit_compact_dial(len(lines))
        self.show_result('measurement', formatted_value)
        self.show_result('unit', model.unit)
        self.show_result('temperature', '%.3f' % model.temperature_degC)
        self.show_result('pressure', '%.5f' % model.pressure_bar)
        self.show_result('mass_flow', '%.6f' % model.mass_flow_kgs)
        for cle, v in (('volume_flow', model.volume_flow_m3h), ('normal_flow', model.normal_volume_flow_Nm3h)):
            self.show_result(cle, '-' if v is None else '%.6f' % v)
        humidity = model.relative_humidity_percent
        self.show_result('humidity', '-' if humidity is None else '%.3f' % humidity)
        quality = model.vapor_quality
        self.show_result('vapor_quality', '-' if quality is None else '%.4f' % quality)
        self.show_result('phase', model.phase or '-')
        self.value = model.value
        return self.value
