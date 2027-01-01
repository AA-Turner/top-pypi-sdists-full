'''Capteur terminal configurable, sans influence sur l'état thermodynamique observé.

Sélection multiple (25/12/2026) : `Object.measurements` est la liste ORDONNÉE des grandeurs
mesurées. La grandeur PRINCIPALE (`value`, `unit`, retard du 1er ordre) est la première
grandeur NUMÉRIQUE de la liste ; les autres sont publiées dans `extra_measurements`
(libellé, valeur, unité), valeur None quand la grandeur n'existe pas pour ce fluide.
« État du fluide » est un texte : il n'est jamais principal ; coché seul, `value` reste la
température (`DEFAULT_MEASUREMENT`). `measurement_type` reste accepté : c'est une sélection
d'une seule grandeur. La sélection ne règle que ce qui est publié dans `value` et
`extra_measurements` : toutes les grandeurs restent calculées et lisibles par leur attribut,
dans leur unité de base (température_degC, pressure_bar...), quelle que soit l'unité choisie.

Unité par grandeur : `display_units` = {grandeur: unité}, chaque unité prise dans
`MEASUREMENT_UNITS[grandeur]`. Unité absente ou non admise : unité de base de la grandeur.
`display_unit` (versions précédentes) reste l'unité de la grandeur principale quand
`display_units` ne dit rien pour elle.

L'ancien choix combiné « Température et pression » n'est plus proposé (`MEASUREMENTS`) ; il
reste accepté en entrée comme alias de ['Température', 'Pression'] (`LEGACY_MEASUREMENTS`),
avec `second_value` / `second_unit` remplis comme avant.

Titre vapeur et état : délégués à CoolProp (`ThermoPropsSI('Q', 'P', P, 'H', h)` et
`PhaseSI`). Hors du domaine diphasique le titre n'existe pas : `vapor_quality` vaut None,
jamais 0 ni 1 inventés ; `phase` dit l'état en clair (texte, '' si indéterminable) et
`phase_index` le donne en nombre (indice de phase de CoolProp). Mélange, gaz humide, solution d'absorption,
fluide incompressible, huile : titre non disponible, la raison est dans
`vapor_quality_reason`.
'''

import pandas as pd

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI


MEASUREMENTS = {
    'Température': ('temperature_degC', '°C'),
    'Pression': ('pressure_bar', 'bar'),
    'Débit massique': ('mass_flow_kgs', 'kg/s'),
    'Débit en m3/h': ('volume_flow_m3h', 'm³/h'),
    'Débit en Nm3/h': ('normal_volume_flow_Nm3h', 'Nm³/h'),
    'Enthalpie': ('enthalpy_kJkg', 'kJ/kg'),
    'Masse volumique': ('density_kgm3', 'kg/m³'),
    'Humidité relative': ('relative_humidity_percent', '%'),
    # fraction massique de vapeur d'un corps pur diphasique ; None hors saturation
    'Titre vapeur': ('vapor_quality', '-'),
    # texte (« liquide », « diphasique », « vapeur »...) : jamais grandeur principale
    'État du fluide': ('phase', ''),
}

#: choix combinés des versions précédentes : acceptés en entrée, plus proposés
LEGACY_MEASUREMENTS = {
    'Température et pression': ['Température', 'Pression'],
}

#: grandeurs rendues en texte : affichables, jamais grandeur principale (`value` est un nombre)
TEXT_MEASUREMENTS = ('État du fluide',)

#: grandeur principale quand aucune grandeur numérique n'est sélectionnée
DEFAULT_MEASUREMENT = 'Température'

#: libellés des phases rendues par `CoolProp.PhaseSI`
PHASES_FR = {
    'liquid': 'liquide',
    'gas': 'vapeur',
    'twophase': 'diphasique',
    'supercritical': 'supercritique',
    'supercritical_gas': 'gaz (T > T critique)',
    'supercritical_liquid': 'liquide (P > P critique)',
}

#: indice de phase de CoolProp (`PropsSI('Phase', ...)`), pour transporter l'état par un signal numérique
PHASE_INDEX_LABELS = {
    0: 'liquide', 1: 'supercritique', 2: 'gaz (T > T critique)', 3: 'liquide (P > P critique)',
    5: 'vapeur', 6: 'diphasique',
}

#: écart au titre 0 / 1 en deçà duquel un courant diphasique est dit saturé
SATURATION_TOL = 1e-6


MEASUREMENT_UNITS = {
    'Température': ['°C', 'K', '°F'],
    'Pression': ['bar', 'kPa', 'Pa', 'MPa', 'psi'],
    'Débit massique': ['kg/s', 'kg/h', 'g/s', 't/h'],
    'Débit en m3/h': ['m³/h', 'm³/s', 'L/s', 'L/min'],
    'Débit en Nm3/h': ['Nm³/h', 'Nm³/s', 'NL/min'],
    'Enthalpie': ['kJ/kg', 'J/kg', 'Wh/kg'],
    'Masse volumique': ['kg/m³', 'g/cm³'],
    'Humidité relative': ['%', 'fraction'],
    'Titre vapeur': ['-', '%'],
    'État du fluide': [''],
}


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
    '''Grandeur principale d'une sélection : la première qui est un nombre, sinon la température.'''
    for name in normalize_measurements(selection):
        if name not in TEXT_MEASUREMENTS:
            return name
    return DEFAULT_MEASUREMENT


def legacy_measurement_name(selection):
    '''Nom du choix simple équivalent : l'alias hérité si la sélection en est un, sinon la principale.'''
    selection = normalize_measurements(selection)
    for name, items in LEGACY_MEASUREMENTS.items():
        if selection == items:
            return name
    return principal_measurement(selection)


def units_for_measurement(measurement_type):
    '''Unités d'affichage de la grandeur (pour un alias hérité : celles de sa grandeur principale).'''
    if measurement_type in LEGACY_MEASUREMENTS:
        measurement_type = principal_measurement(measurement_type)
    return list(MEASUREMENT_UNITS.get(measurement_type, []))


def unit_for_measurement(measurement, display_units=None, principal_unit=None):
    '''Unité retenue pour une grandeur : celle de `display_units` si elle est admise, sinon
    `principal_unit` (ancien `display_unit`, pour la grandeur principale) si elle est admise,
    sinon l'unité de base de la grandeur.'''
    allowed = units_for_measurement(measurement)
    for unit in ((display_units or {}).get(measurement), principal_unit):
        if unit in allowed:
            return unit
    return MEASUREMENTS[measurement][1]


def fluid_state(fluid, pressure, enthalpy):
    '''(titre vapeur, état, indice de phase CoolProp, raison) d'un courant à (P, h).

    Délégué à CoolProp, rien n'est recodé. Titre None hors du domaine diphasique (CoolProp rend
    alors -1) ; état '' et indice None quand ils ne sont pas déterminables (mélange, gaz humide,
    huile) ; la raison dit pourquoi le titre manque ('' quand il existe). État et raison sont
    toujours des textes : le bus de signaux ne propose que les nombres (et les None).'''
    if not isinstance(fluid, str):
        return None, '', None, 'titre vapeur et état non disponibles pour un mélange ou un gaz humide'
    if fluid.upper().startswith('INCOMP::'):
        return None, 'liquide (incompressible)', None, 'pas de titre vapeur pour un fluide incompressible'
    if '&' in fluid or fluid == 'composition' or fluid.startswith('Oil_'):
        return None, '', None, 'titre vapeur et état non disponibles pour ce fluide (%s)' % fluid
    try:
        quality = ThermoPropsSI('Q', 'P', pressure, 'H', enthalpy, fluid)
        index = int(round(ThermoPropsSI('Phase', 'P', pressure, 'H', enthalpy, fluid)))
    except Exception as exc:
        return None, '', None, 'titre vapeur non calculable (%s)' % (str(exc).splitlines() or [''])[0]
    label = PHASE_INDEX_LABELS.get(index, 'phase CoolProp n° %d' % index)
    # Aux bornes du dôme (sortie de condenseur, de séparateur…), l'arrondi fait rendre à CoolProp tantôt
    # « twophase » avec un titre de -1e-13 ou 1 + 1e-13, tantôt « liquid » / « gas » avec -1, et pas le même
    # d'une plate-forme à l'autre (Windows / Linux, 25/12/2026). Le titre est donc relu sur les enthalpies de
    # saturation à la pression du courant : à SATURATION_TOL près de 0 ou de 1, le courant est saturé.
    saturated = _saturation_quality(fluid, pressure, enthalpy)
    if saturated is not None and abs(saturated) <= SATURATION_TOL:
        return 0.0, 'liquide saturé', 6, ''
    if saturated is not None and abs(saturated - 1.0) <= SATURATION_TOL:
        return 1.0, 'vapeur saturée', 6, ''
    if index == 6 and 0.0 <= quality <= 1.0:
        # aux bornes du dôme CoolProp dit « twophase » : le courant est saturé, son titre est 0 ou 1
        if quality >= 1.0 - SATURATION_TOL:
            label = 'vapeur saturée'
        elif quality <= SATURATION_TOL:
            label = 'liquide saturé'
        return float(quality), label, index, ''
    return None, label, index, "fluide hors saturation (%s) : le titre vapeur n'existe pas" % label


def _saturation_quality(fluid, pressure, enthalpy):
    """(h - h') / (h'' - h') à la pression du courant, ou None hors du dôme (P ≥ P critique, fluide sans
    saturation, calcul refusé). Enthalpies de saturation prises dans CoolProp."""
    try:
        h_liquid = ThermoPropsSI('H', 'P', pressure, 'Q', 0, fluid)
        h_vapor = ThermoPropsSI('H', 'P', pressure, 'Q', 1, fluid)
        span = float(h_vapor) - float(h_liquid)
        if not span > 0.0:
            return None
        return (float(enthalpy) - float(h_liquid)) / span
    except Exception:
        return None


def _convert_display_value(sensor, measurement_type, unit):
    if measurement_type == 'Température':
        if unit == '°C':
            return sensor.temperature_degC
        if unit == 'K':
            return sensor.temperature_degC + 273.15
        if unit == '°F':
            return sensor.temperature_degC * 9.0 / 5.0 + 32.0
    elif measurement_type == 'Pression':
        if unit == 'bar':
            return sensor.pressure_bar
        if unit == 'kPa':
            return sensor.pressure_bar * 100.0
        if unit == 'Pa':
            return sensor.pressure_bar * 1e5
        if unit == 'MPa':
            return sensor.pressure_bar * 0.1
        if unit == 'psi':
            return sensor.pressure_bar * 14.5037738
    elif measurement_type == 'Débit massique':
        if unit == 'kg/s':
            return sensor.mass_flow_kgs
        if unit == 'kg/h':
            return sensor.mass_flow_kgs * 3600.0
        if unit == 'g/s':
            return sensor.mass_flow_kgs * 1000.0
        if unit == 't/h':
            return sensor.mass_flow_kgs * 3.6
    elif measurement_type == 'Débit en m3/h':
        if unit == 'm³/h':
            return sensor.volume_flow_m3h
        if unit == 'm³/s':
            return sensor.volume_flow_m3h / 3600.0
        if unit == 'L/s':
            return sensor.volume_flow_m3h / 3.6
        if unit == 'L/min':
            return sensor.volume_flow_m3h * 1000.0 / 60.0
    elif measurement_type == 'Débit en Nm3/h':
        if unit == 'Nm³/h':
            return sensor.normal_volume_flow_Nm3h
        if unit == 'Nm³/s':
            return sensor.normal_volume_flow_Nm3h / 3600.0
        if unit == 'NL/min':
            return sensor.normal_volume_flow_Nm3h * 1000.0 / 60.0
    elif measurement_type == 'Enthalpie':
        if unit == 'kJ/kg':
            return sensor.enthalpy_kJkg
        if unit == 'J/kg':
            return sensor.enthalpy_kJkg * 1000.0
        if unit == 'Wh/kg':
            return sensor.enthalpy_kJkg / 3.6
    elif measurement_type == 'Masse volumique':
        if unit == 'kg/m³':
            return sensor.density_kgm3
        if unit == 'g/cm³':
            return sensor.density_kgm3 / 1000.0
    elif measurement_type == 'Humidité relative':
        if unit == '%':
            return sensor.relative_humidity_percent
        if unit == 'fraction':
            return sensor.relative_humidity_percent / 100.0
    elif measurement_type == 'Titre vapeur':
        if unit == '-':
            return sensor.vapor_quality
        if unit == '%':
            return sensor.vapor_quality * 100.0
    raise ValueError('Unité %s non supportée pour %s' % (unit, measurement_type))


def _property_fluid(port):
    if (getattr(port, 'thermo_backend', None) == 'humid_gas_mixture'
            or getattr(port, 'fluid', None) == 'humid_gas_mixture'):
        return {
            'fluid': 'humid_gas_mixture',
            'backend': 'humid_gas_mixture',
            'composition': dict(getattr(port, 'composition', {}) or {}),
        }
    return port.fluid


class Object:
    '''Mesure une grandeur physique sur son unique port d'entrée.'''

    INTERFACE = {
        'titre': 'Capteur sur fluide',
        'entrees': ['Inlet'], 'sorties': [],
        'parametres': [
            {'k': 'display_unit', 'l': "Unité d'affichage", 'u': '-', 'defaut': None},
            {'k': 'normal_temperature_K', 'l': 'Température des conditions normales', 'u': 'K', 'defaut': 273.15},
            {'k': 'normal_pressure_Pa', 'l': 'Pression des conditions normales', 'u': 'Pa', 'defaut': 101325.0},
            {'k': 'time_constant_s', 'l': "Constante de temps de l'élément sensible", 'u': 's', 'defaut': 0.0},
        ],
        'choix': [
            {'k': 'measurement_type', 'l': 'Grandeur mesurée', 'options': ['Température', 'Pression', 'Débit massique', 'Débit en m3/h', 'Débit en Nm3/h', 'Enthalpie', 'Masse volumique', 'Humidité relative', 'Titre vapeur', 'État du fluide'], 'defaut': 'Température'},
        ],
        'resultats': [
            {'k': 'value', 'l': 'Valeur mesurée', 'u': '-'},
            {'k': 'second_value', 'l': 'Seconde grandeur (hérité : sélection Température + Pression seulement, unité de display_units)', 'u': 'bar'},
            {'k': 'temperature_degC', 'l': 'Température', 'u': '°C'},
            {'k': 'pressure_bar', 'l': 'Pression', 'u': 'bar'},
            {'k': 'mass_flow_kgs', 'l': 'Débit massique', 'u': 'kg/s'},
            {'k': 'volume_flow_m3h', 'l': 'Débit volumique', 'u': 'm3/h'},
            {'k': 'enthalpy_kJkg', 'l': 'Enthalpie', 'u': 'kJ/kg'},
            {'k': 'density_kgm3', 'l': 'Masse volumique', 'u': 'kg/m3'},
            {'k': 'vapor_quality', 'l': 'Titre vapeur (vide hors saturation)', 'u': '-'},
            {'k': 'phase', 'l': 'État du fluide', 'u': '-'},
            {'k': 'phase_index', 'l': 'État du fluide (indice de phase CoolProp)', 'u': '-'},
        ],
    }

    @property
    def measurements(self):
        '''Liste ordonnée des grandeurs mesurées ; la première grandeur numérique est la principale.'''
        return list(self._measurements)

    @measurements.setter
    def measurements(self, selection):
        self._measurements = normalize_measurements(selection)

    @property
    def measurement_type(self):
        '''Choix simple équivalent : grandeur principale, ou l'alias hérité « Température et pression ».'''
        return legacy_measurement_name(self._measurements)

    @measurement_type.setter
    def measurement_type(self, name):
        self._measurements = normalize_measurements(name)

    def __init__(self):
        self.Timestamp = None
        self.Inlet = FluidPort()
        self._measurements = [DEFAULT_MEASUREMENT]
        #: unité de la grandeur principale (versions précédentes) ; `display_units` passe devant
        self.display_unit = None
        #: {grandeur: unité} ; absente ou non admise : unité de base de la grandeur
        self.display_units = {}
        self.normal_temperature_K = 273.15
        self.normal_pressure_Pa = 101325.0
        # Constante de temps de l'element sensible (s), DONNEE CONSTRUCTEUR
        # (doigt de gant, gaine, sonde nue) : pas de valeur par defaut physique.
        # 0 = capteur instantane, comportement historique bit a bit. Retard du
        # premier ordre (ASHRAE Fundamentals 2021, ch.7 p.7.2, « slow sensor ») :
        # il n'agit que si l'appelant impose une horloge `Timestamp` ; sans
        # horloge, la mesure est celle du regime permanent.
        self.time_constant_s = 0.0
        #: memoire du retard ; un appelant qui recree le modele a chaque pas
        #: (noeud PyqtSimulator) lui repasse la meme instance.
        self.lag_state = None
        #: grandeur mesuree AVANT le retard de l'element sensible
        self.instantaneous_value = None

        self.value = None
        self.unit = None
        #: pression (bar), seulement pour la mesure « Température et pression »
        self.second_value = None
        self.second_unit = None
        self.temperature_degC = None
        self.pressure_bar = None
        self.mass_flow_kgs = None
        self.volume_flow_m3h = None
        self.normal_volume_flow_Nm3h = None
        self.enthalpy_kJkg = None
        self.density_kgm3 = None
        self.normal_density_kgNm3 = None
        self.relative_humidity_percent = None
        #: titre vapeur (fraction massique, 0 à 1) ; None hors du domaine diphasique
        self.vapor_quality = None
        #: état du fluide en clair (« liquide », « diphasique », « vapeur »...) ; '' si indéterminable
        self.phase = ''
        #: indice de phase de CoolProp (0 liquide, 5 vapeur, 6 diphasique, 1 à 3 au-delà du point
        #: critique : `PHASE_INDEX_LABELS`) ; nombre, donc transportable par une liaison de signal
        self.phase_index = None
        #: pourquoi le titre vapeur manque ('' quand il existe ou avant le calcul)
        self.vapor_quality_reason = ''
        #: grandeurs sélectionnées autres que la principale, dans l'unité choisie pour chacune :
        #: [(libellé, valeur ou None, unité)]
        self.extra_measurements = []
        self.df = []

    def _lag(self, tau):
        """Memoire du retard (creee au premier besoin, conservee ensuite)."""
        from ThermodynamicCycles.Signals.dynamics import FirstOrderLag
        if not isinstance(self.lag_state, FirstOrderLag):
            self.lag_state = FirstOrderLag(tau)
        self.lag_state.tau_s = tau
        return self.lag_state

    def calculate(self):
        fluid = _property_fluid(self.Inlet)
        pressure = self.Inlet.P
        enthalpy = self.Inlet.h
        flow = self.Inlet.F
        if fluid is None or pressure is None or enthalpy is None or flow is None:
            raise ValueError('Le port d entrée du capteur est incomplet')
        for name in self._measurements:
            if name not in MEASUREMENTS:
                raise ValueError('Type de mesure inconnu : %s' % name)

        # Solution d'absorption (LiBr-H2O, NH3-H2O...) : le port porte sa fraction massique et sa
        # température. Les fonctions d'un corps pur donneraient la température de l'eau pure à la
        # même enthalpie (27,6 °C lus pour une solution à 40 °C, jusqu'au 24/12/2026).
        if getattr(self.Inlet, 'w_refrig', None) is not None and self.Inlet.T is not None:
            return self._calculate_solution(pressure, enthalpy, flow)

        temperature_K = ThermoPropsSI('T', 'P', pressure, 'H', enthalpy, fluid)
        density = ThermoPropsSI('D', 'P', pressure, 'H', enthalpy, fluid)
        try:
            normal_density = ThermoPropsSI(
                'D', 'P', self.normal_pressure_Pa,
                'T', self.normal_temperature_K, fluid,
            )
        except ValueError:
            # Certains liquides (notamment l'eau) refusent exactement 273.15 K
            # à cause de leur courbe de fusion. Le décalage reste négligeable
            # et ne modifie pas la convention normale des gaz.
            normal_density = ThermoPropsSI(
                'D', 'P', self.normal_pressure_Pa,
                'T', self.normal_temperature_K + 0.01, fluid,
            )
        if density <= 0 or normal_density <= 0:
            raise ValueError('Masse volumique invalide pour le calcul du débit')

        self.temperature_degC = temperature_K - 273.15
        self.pressure_bar = pressure / 1e5
        self.mass_flow_kgs = flow
        self.volume_flow_m3h = flow / density * 3600.0
        self.normal_volume_flow_Nm3h = flow / normal_density * 3600.0
        self.enthalpy_kJkg = enthalpy / 1000.0
        self.density_kgm3 = density
        self.normal_density_kgNm3 = normal_density
        if isinstance(fluid, dict):
            composition = fluid.get('composition', {})
            total = sum(composition.values())
            water_fraction = composition.get('H2O', 0.0) / total if total > 0 else 0.0
            saturation_pressure = ThermoPropsSI(
                'P', 'T', temperature_K, 'Q', 1, 'Water',
            )
            self.relative_humidity_percent = (
                100.0 * water_fraction * pressure / saturation_pressure
            )
        (self.vapor_quality, self.phase, self.phase_index,
         self.vapor_quality_reason) = fluid_state(fluid, pressure, enthalpy)

        return self._publish()

    def _calculate_solution(self, pressure, enthalpy, flow):
        """Solution d'absorption : seules les grandeurs portées par le port sont mesurables."""
        self.temperature_degC = self.Inlet.T - 273.15
        self.pressure_bar = pressure / 1e5
        self.mass_flow_kgs = flow
        self.enthalpy_kJkg = enthalpy / 1000.0
        self.volume_flow_m3h = self.normal_volume_flow_Nm3h = None
        self.density_kgm3 = self.normal_density_kgNm3 = None
        self.relative_humidity_percent = None
        self.vapor_quality = self.phase_index = None
        self.phase = ''
        self.vapor_quality_reason = "titre vapeur et état non disponibles sur une solution d'absorption"
        return self._publish()

    def _publish(self):
        """Grandeur choisie, retard de l'élément sensible, unité et tableau de résultats."""
        selection = list(self._measurements)
        principal = principal_measurement(selection)
        attribute, default_unit = MEASUREMENTS[principal]
        base_value = getattr(self, attribute)
        if base_value is None:
            if principal == 'Titre vapeur':
                raise ValueError(
                    'Le titre vapeur ne peut pas être la grandeur principale : %s' % self.vapor_quality_reason)
            if self.density_kgm3 is None:
                raise ValueError(
                    "La mesure %s n'est pas disponible sur une solution d'absorption" % principal)
            raise ValueError(
                'La mesure %s nécessite un mélange gazeux humide' % principal
            )
        self.instantaneous_value = base_value
        tau = float(self.time_constant_s or 0.0)
        if tau < 0.0:
            raise ValueError('Constante de temps du capteur négative : %g s' % tau)
        if tau > 0.0:
            # l'element sensible suit la grandeur VUE (retard du 1er ordre)
            setattr(self, attribute, self._lag(tau).update(self.Timestamp, base_value))

        selected_unit = unit_for_measurement(principal, self.display_units, self.display_unit)
        self.value = _convert_display_value(self, principal, selected_unit)
        self.unit = selected_unit
        # les autres grandeurs cochées, chacune dans son unité ; None si indisponible, sans lever
        self.extra_measurements = []
        for name in selection:
            if name == principal:
                continue
            base = getattr(self, MEASUREMENTS[name][0])
            unit = unit_for_measurement(name, self.display_units)
            if name in TEXT_MEASUREMENTS:
                self.extra_measurements.append((name, base or None, unit))
            else:
                self.extra_measurements.append(
                    (name, None if base is None else _convert_display_value(self, name, unit), unit))
        # sorties héritées du choix combiné « Température et pression » : la seconde grandeur
        double = selection == LEGACY_MEASUREMENTS['Température et pression']
        self.second_value = self.extra_measurements[0][1] if double else None
        self.second_unit = self.extra_measurements[0][2] if double else None

        self.df = pd.DataFrame(
            {'Sensor': [
                self.Timestamp, self.measurement_type, self.value, self.unit,
                self.temperature_degC, self.pressure_bar, self.mass_flow_kgs,
                self.volume_flow_m3h, self.normal_volume_flow_Nm3h,
                self.enthalpy_kJkg, self.density_kgm3,
                self.relative_humidity_percent,
                self.time_constant_s, self.instantaneous_value,
                self.vapor_quality, self.phase, self.phase_index, ', '.join(selection),
            ]},
            index=[
                'Timestamp', 'measurement_type', 'value', 'unit',
                'temperature_degC', 'pressure_bar', 'mass_flow_kgs',
                'volume_flow_m3h', 'normal_volume_flow_Nm3h',
                'enthalpy_kJkg', 'density_kgm3',
                'relative_humidity_percent',
                'time_constant_s', 'instantaneous_value',
                'vapor_quality', 'phase', 'phase_index', 'measurements',
            ],
        )
        return self.value
