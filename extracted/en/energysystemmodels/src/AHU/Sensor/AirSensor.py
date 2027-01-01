'''Capteur configurable pour un port d'air humide AHU.AirPort.

Sélection multiple (25/12/2026) : `Object.measurements` est la liste ORDONNÉE des grandeurs
mesurées ; la première est la grandeur principale (`value`, `unit`), les suivantes sont
publiées dans `extra_measurements` (libellé, valeur, unité). `measurement_type` reste
accepté (sélection d'une grandeur). L'ancien choix combiné « Température et humidité » n'est
plus proposé ; il reste accepté comme alias de ['Température', 'Humidité relative']
(`LEGACY_MEASUREMENTS`), avec `second_value` / `second_unit` remplis comme avant.
Pas de titre vapeur pour l'air humide : son état est donné par l'humidité relative.

Unité par grandeur : `display_units` = {grandeur: unité}, prise dans `MEASUREMENT_UNITS` ;
absente ou non admise : unité de base. Les attributs (`temperature_degC`...) restent dans
leur unité de base.
'''

import pandas as pd

from AHU.AirPort.AirPort import AirPort
from AHU.air_humide import air_humide


MEASUREMENTS = {
    'Température': ('temperature_degC', '°C'),
    'Humidité absolue': ('absolute_humidity_gkg', 'g/kg air sec'),
    'Humidité relative': ('relative_humidity_percent', '%'),
    'Débit air humide': ('humid_mass_flow_kgs', 'kg/s'),
    'Débit air humide kg/h': ('humid_mass_flow_kgh', 'kg/h'),
    'Débit air sec': ('dry_mass_flow_kgs', 'kg air sec/s'),
    'Débit volumique': ('volume_flow_m3h', 'm³/h'),
    'Débit normal': ('normal_volume_flow_Nm3h', 'Nm³/h'),
    'Enthalpie': ('enthalpy_kJkg', 'kJ/kg air sec'),
    'Pression': ('pressure_bar', 'bar'),
}

#: unités proposées par grandeur : {unité: (facteur, décalage)} depuis l'unité de base, qui est la
#: première. Facteurs exacts du SI ; °F = °C x 9/5 + 32 (définition).
UNIT_CONVERSIONS = {
    'Température': {'°C': (1.0, 0.0), 'K': (1.0, 273.15), '°F': (9.0 / 5.0, 32.0)},
    'Humidité absolue': {'g/kg air sec': (1.0, 0.0), 'kg/kg air sec': (1e-3, 0.0)},
    'Humidité relative': {'%': (1.0, 0.0), 'fraction': (0.01, 0.0)},
    'Débit air humide': {'kg/s': (1.0, 0.0)},
    'Débit air humide kg/h': {'kg/h': (1.0, 0.0)},
    'Débit air sec': {'kg air sec/s': (1.0, 0.0), 'kg air sec/h': (3600.0, 0.0)},
    'Débit volumique': {'m³/h': (1.0, 0.0), 'm³/s': (1.0 / 3600.0, 0.0), 'L/s': (1.0 / 3.6, 0.0)},
    'Débit normal': {'Nm³/h': (1.0, 0.0), 'Nm³/s': (1.0 / 3600.0, 0.0)},
    'Enthalpie': {'kJ/kg air sec': (1.0, 0.0), 'J/kg air sec': (1000.0, 0.0)},
    'Pression': {'bar': (1.0, 0.0), 'kPa': (100.0, 0.0), 'Pa': (1e5, 0.0), 'hPa': (1000.0, 0.0)},
}

MEASUREMENT_UNITS = {name: list(units) for name, units in UNIT_CONVERSIONS.items()}


def units_for_measurement(measurement_type):
    '''Unités d'affichage de la grandeur (pour un alias hérité : celles de sa grandeur principale).'''
    for item in LEGACY_MEASUREMENTS.get(measurement_type, [measurement_type])[:1]:
        return list(MEASUREMENT_UNITS.get(item, []))


def unit_for_measurement(measurement, display_units=None):
    '''Unité retenue pour une grandeur : celle de `display_units` si elle est admise, sinon l'unité de base.'''
    unit = (display_units or {}).get(measurement)
    return unit if unit in MEASUREMENT_UNITS[measurement] else MEASUREMENTS[measurement][1]


#: choix combinés des versions précédentes : acceptés en entrée, plus proposés
LEGACY_MEASUREMENTS = {
    'Température et humidité': ['Température', 'Humidité relative'],
}

#: grandeur principale d'une sélection vide
DEFAULT_MEASUREMENT = 'Température'


def normalize_measurements(selection):
    '''Liste ordonnée et sans doublon des grandeurs : un texte ou une liste, alias hérités développés.'''
    if selection is None:
        return [DEFAULT_MEASUREMENT]
    if isinstance(selection, str):
        selection = [selection]
    out = []
    for name in selection:
        for item in LEGACY_MEASUREMENTS.get(name, [name]):
            if item not in out:
                out.append(item)
    return out or [DEFAULT_MEASUREMENT]


def principal_measurement(selection):
    '''Grandeur principale d'une sélection : la première.'''
    return normalize_measurements(selection)[0]


def legacy_measurement_name(selection):
    '''Nom du choix simple équivalent : l'alias hérité si la sélection en est un, sinon la principale.'''
    selection = normalize_measurements(selection)
    for name, items in LEGACY_MEASUREMENTS.items():
        if selection == items:
            return name
    return selection[0]


class Object:
    '''Observe un unique AirPort sans modifier son état.'''

    INTERFACE = {
        'titre': "Capteur d'air humide",
        'entrees': ['Inlet'], 'sorties': [],
        'parametres': [
            {'k': 'normal_temperature_degC', 'l': 'Température des conditions normales', 'u': '°C', 'defaut': 0.0},
            {'k': 'normal_relative_humidity_percent', 'l': 'Humidité relative des conditions normales', 'u': '%', 'defaut': 0.0},
            {'k': 'normal_pressure_Pa', 'l': 'Pression des conditions normales', 'u': 'Pa', 'defaut': 101325.0},
        ],
        'choix': [
            {'k': 'measurement_type', 'l': 'Grandeur mesurée', 'options': ['Température', 'Humidité absolue', 'Humidité relative', 'Débit air humide', 'Débit air humide kg/h', 'Débit air sec', 'Débit volumique', 'Débit normal', 'Enthalpie', 'Pression'], 'defaut': 'Température'},
        ],
        'resultats': [
            {'k': 'value', 'l': 'Valeur mesurée', 'u': '-'},
            {'k': 'second_value', 'l': 'Seconde valeur mesurée (humidité relative)', 'u': '%'},
            {'k': 'temperature_degC', 'l': 'Température', 'u': '°C'},
            {'k': 'relative_humidity_percent', 'l': 'Humidité relative', 'u': '%'},
            {'k': 'absolute_humidity_gkg', 'l': 'Humidité absolue', 'u': 'g/kg air sec'},
            {'k': 'volume_flow_m3h', 'l': 'Débit volumique', 'u': 'm3/h'},
            {'k': 'enthalpy_kJkg', 'l': 'Enthalpie', 'u': 'kJ/kg air sec'},
            {'k': 'pressure_bar', 'l': 'Pression', 'u': 'bar'},
        ],
    }

    @property
    def measurements(self):
        '''Liste ordonnée des grandeurs mesurées ; la première est la principale.'''
        return list(self._measurements)

    @measurements.setter
    def measurements(self, selection):
        self._measurements = normalize_measurements(selection)

    @property
    def measurement_type(self):
        '''Choix simple équivalent : grandeur principale, ou l'alias hérité « Température et humidité ».'''
        return legacy_measurement_name(self._measurements)

    @measurement_type.setter
    def measurement_type(self, name):
        self._measurements = normalize_measurements(name)

    def __init__(self):
        self.Timestamp = None
        self.Inlet = AirPort()
        self._measurements = [DEFAULT_MEASUREMENT]
        #: {grandeur: unité} ; absente ou non admise : unité de base de la grandeur
        self.display_units = {}
        self.normal_temperature_degC = 0.0
        self.normal_relative_humidity_percent = 0.0
        self.normal_pressure_Pa = 101325.0

        self.value = None
        self.unit = None
        #: humidité relative (%), seulement pour la mesure « Température et humidité »
        self.second_value = None
        self.second_unit = None
        self.temperature_degC = None
        self.absolute_humidity_gkg = None
        self.relative_humidity_percent = None
        self.humid_mass_flow_kgs = None
        self.humid_mass_flow_kgh = None
        self.dry_mass_flow_kgs = None
        self.volume_flow_m3h = None
        self.normal_volume_flow_Nm3h = None
        self.enthalpy_kJkg = None
        self.pressure_bar = None
        self.density_kgm3 = None
        self.normal_density_kgNm3 = None
        #: grandeurs sélectionnées après la principale, chacune dans son unité : [(libellé, valeur, unité)]
        self.extra_measurements = []
        self.df = []

    def calculate(self):
        inlet = self.Inlet
        if inlet.w is None or inlet.h is None or inlet.F is None or inlet.P is None:
            raise ValueError("Le port d'air humide du capteur est incomplet")
        for name in self._measurements:
            if name not in MEASUREMENTS:
                raise ValueError('Type de mesure inconnu : %s' % name)

        inlet.update_properties()
        temperature = inlet.T
        humidity = inlet.RH
        if temperature is None or humidity is None:
            raise ValueError("Impossible de calculer l'état de l'air humide")

        density = air_humide.Air_rho_hum(temperature, humidity, inlet.P)
        normal_density = air_humide.Air_rho_hum(
            self.normal_temperature_degC,
            self.normal_relative_humidity_percent,
            self.normal_pressure_Pa,
        )
        if density <= 0 or normal_density <= 0:
            raise ValueError("Masse volumique de l'air humide invalide")

        self.temperature_degC = temperature
        self.absolute_humidity_gkg = inlet.w
        self.relative_humidity_percent = humidity
        self.humid_mass_flow_kgs = inlet.F
        self.humid_mass_flow_kgh = inlet.F * 3600.0
        self.dry_mass_flow_kgs = (
            inlet.F_dry if inlet.F_dry is not None
            else inlet.F / (1.0 + inlet.w / 1000.0)
        )
        self.volume_flow_m3h = inlet.F / density * 3600.0
        self.normal_volume_flow_Nm3h = inlet.F / normal_density * 3600.0
        self.enthalpy_kJkg = inlet.h
        self.pressure_bar = inlet.P / 1e5
        self.density_kgm3 = density
        self.normal_density_kgNm3 = normal_density

        selection = list(self._measurements)
        publiees = []
        for name in selection:
            unit = unit_for_measurement(name, self.display_units)
            base = getattr(self, MEASUREMENTS[name][0])
            if unit != MEASUREMENTS[name][1]:
                factor, offset = UNIT_CONVERSIONS[name][unit]
                base = base * factor + offset
            publiees.append((name, base, unit))
        self.value, self.unit = publiees[0][1], publiees[0][2]
        self.extra_measurements = publiees[1:]
        # sorties héritées du choix combiné « Température et humidité » : la seconde grandeur
        double = selection == LEGACY_MEASUREMENTS['Température et humidité']
        self.second_value = publiees[1][1] if double else None
        self.second_unit = ('% HR' if publiees[1][2] == '%' else publiees[1][2]) if double else None
        self.df = pd.DataFrame(
            {'AirSensor': [
                self.Timestamp, self.measurement_type, self.value, self.unit,
                self.temperature_degC, self.absolute_humidity_gkg,
                self.relative_humidity_percent, self.humid_mass_flow_kgs,
                self.dry_mass_flow_kgs, self.volume_flow_m3h,
                self.normal_volume_flow_Nm3h, self.enthalpy_kJkg,
                self.pressure_bar, ', '.join(selection),
            ]},
            index=[
                'Timestamp', 'measurement_type', 'value', 'unit',
                'temperature_degC', 'absolute_humidity_gkg',
                'relative_humidity_percent', 'humid_mass_flow_kgs',
                'dry_mass_flow_kgs', 'volume_flow_m3h',
                'normal_volume_flow_Nm3h', 'enthalpy_kJkg', 'pressure_bar',
                'measurements',
            ],
        )
        return self.value
