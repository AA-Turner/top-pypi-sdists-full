from PyQt5.QtCore import *
from PyqtSimulator.calc_conf import *
from PyqtSimulator.calc_node_base import *
from NodeEditor.nodeeditor.utils import dumpException

#from component.OpenWeatherMap import SQlite_OpenWeatherMap

#from CoolProp.CoolProp import PropsSI

from AHU import FreshAir
#from OpenWeatherMap import OpenWeatherMap_call
from OpenWeatherMap import OpenWeatherMap_call_location
from AHU.air_humide import air_humide

from pyqtgraph import PlotWidget, plot
import pyqtgraph as pg
import numpy as np

import threading

hour=[]
temperature=[]


def _weather_values(payload):
    '''Return temperature in degC and relative humidity in percent.'''
    temperature_C, relative_humidity, _ = _weather_state(payload)
    return temperature_C, relative_humidity


def _weather_state(payload):
    '''Return temperature (degC), RH (%) and pressure (Pa or None).'''
    if hasattr(payload, 'iloc') and hasattr(payload, 'columns'):
        if len(payload.index) == 0:
            raise ValueError('Empty weather response')
        row = payload.iloc[0]
        temp_column = next(
            (column for column in payload.columns if str(column).lower().startswith('t(')),
            None,
        )
        rh_column = next(
            (column for column in payload.columns if str(column).lower().startswith('rh')),
            None,
        )
        if temp_column is None or rh_column is None:
            raise ValueError('Weather response has no temperature/RH columns')
        pressure_column = next(
            (column for column in payload.columns
             if str(column).lower().startswith(('p(', 'pressure'))),
            None,
        )
        pressure_Pa = float(row[pressure_column]) if pressure_column is not None else None
        return float(row[temp_column]), float(row[rh_column]), pressure_Pa
    if isinstance(payload, dict) and 'main' in payload:
        pressure_hPa = payload['main'].get('pressure')
        pressure_Pa = float(pressure_hPa) * 100.0 if pressure_hPa is not None else None
        return (
            float(payload['main']['temp']) - 273.15,
            float(payload['main']['humidity']),
            pressure_Pa,
        )
    if isinstance(payload, (list, tuple)) and len(payload) >= 2:
        pressure_Pa = float(payload[2]) if len(payload) >= 3 else None
        return float(payload[0]), float(payload[1]), pressure_Pa
    raise ValueError('Unsupported weather response format')


class _WeatherSignals(QObject):
    succeeded = pyqtSignal(object)
    failed = pyqtSignal(str)


        
class CalcRandomMeteoContent(QDMNodeContentWidget):
    def initUI(self):
        
        
        
###################################Météo#######################################
        
        self.graphWidget = pg.PlotWidget()
        self.lat_lbl = QLabel("latitude", self)  
        self.lat_edit = QLineEdit("48.861341", self)
        self.lon_lbl = QLabel("longitude (°C)", self)  
        self.lon_edit = QLineEdit("2.337405", self)


###########################################################################                 
        
        self.V_flow_lbl=QLabel("Air humide (m3/h)", self) 
        self.V_flow_edit=QLineEdit("3000", self)
        
        self.T_lbl = QLabel("Température (°C)", self)  
        self.T_edit = QLineEdit("20", self)
        self.T_edit.setReadOnly(True)
        
        self.RH_lbl = QLabel("RH (%)", self)              
        self.RH_edit = QLineEdit("60", self)
        self.RH_edit.setReadOnly(True)

        self.request_interval_lbl = QLabel("Pas requête API (s)", self)
        self.request_interval_edit = QLineEdit("10", self)
        
        self._last_weather_error = None
        self._weather_fetch_in_progress = False
        self._weather_thread = None
        self._weather_signals = _WeatherSignals(self)
        self._weather_signals.succeeded.connect(self._apply_weather_payload)
        self._weather_signals.failed.connect(self._apply_weather_error)
        
        
        
        

        
        self.weather_timer = QTimer(self)
        self.weather_timer.setInterval(10000)
        self.weather_timer.timeout.connect(self.request_weather_update)
        self.weather_timer.start()
        self.request_interval_edit.textChanged.connect(self.update_weather_interval)
        self.lat_edit.editingFinished.connect(self.request_weather_update)
        self.lon_edit.editingFinished.connect(self.request_weather_update)
        # Une source météo doit publier un état réel dès son insertion ; les
        # rafraîchissements suivants sont ensuite cadencés par weather_timer.
        QTimer.singleShot(0, self.request_weather_update)
        
            #hing to run
        


        
        
        
        self.P_lbl = QLabel("Pression (bar)", self)                       
        self.P_edit = QLineEdit("1.01325", self)
        self.P_edit.setReadOnly(True)
        
        
        
        
        self.layout=QVBoxLayout()
        
        self.layout.addWidget(self.lat_lbl)
        self.layout.addWidget(self.lat_edit)
        self.layout.addWidget(self.lon_lbl)
        self.layout.addWidget(self.lon_edit)
        
        # self.layout.addWidget(self.fluid_lbl)
        self.layout.addWidget(self.graphWidget)        
        self.layout.addWidget(self.V_flow_lbl)
        self.layout.addWidget(self.V_flow_edit)        
        self.layout.addWidget(self.T_lbl)
        self.layout.addWidget(self.T_edit)
        
        self.layout.addWidget(self.RH_lbl)
        self.layout.addWidget(self.RH_edit)

        self.layout.addWidget(self.request_interval_lbl)
        self.layout.addWidget(self.request_interval_edit)
        
        self.layout.addWidget(self.P_lbl)
        self.layout.addWidget(self.P_edit)
        
        
        
        
        self.setLayout(self.layout)
        
        self.layout.setAlignment(Qt.AlignRight)
        self.layout.setObjectName(self.node.content_label_objname)

    def request_weather_update(self):
        """Start one API request without blocking the Qt event loop."""
        if self._weather_fetch_in_progress:
            return
        self._weather_fetch_in_progress = True
        latitude = self.lat_edit.text()
        longitude = self.lon_edit.text()

        def fetch_weather():
            try:
                payload = OpenWeatherMap_call_location.API_call_location(
                    latitude, longitude
                )
            except Exception as exc:
                self._weather_signals.failed.emit(str(exc))
            else:
                self._weather_signals.succeeded.emit(payload)

        self._weather_thread = threading.Thread(target=fetch_weather, daemon=True)
        self._weather_thread.start()

    def _apply_weather_payload(self, payload):
        try:
            weather_temperature, relative_humidity, pressure_Pa = _weather_state(payload)
        except Exception as exc:
            self._apply_weather_error(str(exc))
            return

        self._weather_fetch_in_progress = False
        self._last_weather_error = None
        self.T_edit.setText("%f" % weather_temperature)
        self.RH_edit.setText("%f" % relative_humidity)
        if pressure_Pa is not None:
            self.P_edit.setText("%.6f" % (pressure_Pa / 1e5))
        temperature.append(float(self.T_edit.text()))
        hour.append(len(temperature))
        self.graphWidget.clear()
        self.graphWidget.plot(hour, temperature)

    def _apply_weather_error(self, message):
        self._weather_fetch_in_progress = False
        self._last_weather_error = message

    def update_weather_interval(self):
        try:
            seconds = max(0.1, float(self.request_interval_edit.text()))
        except (TypeError, ValueError):
            return
        interval_ms = min(2147483647, max(100, int(round(seconds * 1000.0))))
        self.weather_timer.setInterval(interval_ms)
        

    def serialize(self):
        return {
            'temperature': self.T_edit.text(),
            'pressure': self.P_edit.text(),
            'relative_humidity': self.RH_edit.text(),
            'volume_flow_m3h': self.V_flow_edit.text(),
            'latitude': self.lat_edit.text(),
            'longitude': self.lon_edit.text(),
            'request_interval_s': self.request_interval_edit.text(),
        }

    def deserialize(self, data, hashmap={}):
        try:
            if isinstance(data, dict):
                self.T_edit.setText(str(data.get('temperature', self.T_edit.text())))
                self.P_edit.setText(str(data.get('pressure', self.P_edit.text())))
                self.RH_edit.setText(str(data.get('relative_humidity', self.RH_edit.text())))
                self.V_flow_edit.setText(str(data.get('volume_flow_m3h', self.V_flow_edit.text())))
                self.lat_edit.setText(str(data.get('latitude', self.lat_edit.text())))
                self.lon_edit.setText(str(data.get('longitude', self.lon_edit.text())))
                self.request_interval_edit.setText(
                    str(data.get('request_interval_s', self.request_interval_edit.text()))
                )
            else:
                # Compatibilité avec l'ancien tuple de six dictionnaires.
                self.T_edit.setText(data[0]["value"])
                self.P_edit.setText(data[1]['value2'])
                self.RH_edit.setText(data[2]['value3'])
                self.V_flow_edit.setText(data[3]['value4'])
                self.lat_edit.setText(data[4]['lat'])
                self.lon_edit.setText(data[5]['lon'])
                if len(data) > 6:
                    self.request_interval_edit.setText(data[6].get('request_interval_s', '10'))
            self.update_weather_interval()
            return True
        except Exception as e:
            dumpException(e)
            return False


@register_node(OP_NODE_RANDOM_METEO)
class CalcNode_RandomMeteo(CalcNode):
    icon = "icons/meteo_source.svg"
    op_code = OP_NODE_RANDOM_METEO
    op_title = "Météo"
    content_label_objname = "calc_node_random_meteo"

    # ÉDITION (2026-11-28). Ce nœud a un widget maison (graphique météo,
    # requête API, champs en lecture seule) et ne peut donc PAS devenir
    # « déclaratif » : `_is_declarative_node_class()` exige à la fois
    # INPUTS/OUTPUTS déclarés ET `initInnerClasses is CalcNode.initInnerClasses`.
    # Le double-clic ne faisait donc rien, et le menu Éditer n'avait aucune
    # entrée de nœud. On ouvre donc un dialogue dédié, décrit ci-dessous.
    FIELDS = [
        ("lat", "Latitude (°)", 48.861341),
        ("lon", "Longitude (°)", 2.337405),
        ("vflow", "Débit d'air humide (m³/h)", 3000.0),
        ("interval", "Pas de requête API (s)", 10.0),
    ]
    CHOICES = [
        ("source", "Source de la température",
         ["API météo (latitude/longitude)", "Valeur saisie (hors ligne)"],
         "API météo (latitude/longitude)"),
    ]

    def __init__(self, scene):
        super().__init__(scene, inputs=[], outputs=[3])
        self.eval()

    def initInnerClasses(self):
        self.content = CalcRandomMeteoContent(self)
        self.grNode = CalcGraphicsNode(self)
        self.grNode.height = 450
        self.grNode.width = 200
        self.content.T_edit.textChanged.connect(self.onInputChanged)
        self.content.P_edit.textChanged.connect(self.onInputChanged)
        self.content.V_flow_edit.textChanged.connect(self.onInputChanged)
        self.content.RH_edit.textChanged.connect(self.onInputChanged)
        self.content.lon_edit.textChanged.connect(self.onInputChanged)
        self.content.lat_edit.textChanged.connect(self.onInputChanged)

    # ------------------------------------------------------------------ #
    def onDoubleClicked(self, event):
        """Ouvre l'éditeur de la source météo.

        Surcharge explicite : la version générique ne fait rien pour un nœud
        à widget maison, et c'est précisément ce qui rendait ce nœud
        inéditable.
        """
        self.edit_meteo_source()

    def edit_meteo_source(self):
        """Dialogue d'édition des paramètres météo (latitude, longitude, débit)."""
        from PyQt5.QtWidgets import (QDialog, QDialogButtonBox, QDoubleSpinBox,
                                     QFormLayout, QLabel, QVBoxLayout)

        dlg = QDialog()
        dlg.setWindowTitle("Météo — source d'air ambiant")
        form = QFormLayout()

        lat = QDoubleSpinBox()
        lat.setRange(-90.0, 90.0)
        lat.setDecimals(6)
        lat.setValue(float(self.content.lat_edit.text() or 0.0))
        lon = QDoubleSpinBox()
        lon.setRange(-180.0, 180.0)
        lon.setDecimals(6)
        lon.setValue(float(self.content.lon_edit.text() or 0.0))
        vflow = QDoubleSpinBox()
        vflow.setRange(0.0, 1e6)
        vflow.setDecimals(1)
        vflow.setSuffix(" m³/h")
        vflow.setValue(float(self.content.V_flow_edit.text() or 0.0))
        interval = QDoubleSpinBox()
        interval.setRange(1.0, 3600.0)
        interval.setDecimals(0)
        interval.setSuffix(" s")
        interval.setValue(float(self.content.request_interval_edit.text() or 10.0))

        form.addRow("Latitude (°)", lat)
        form.addRow("Longitude (°)", lon)
        form.addRow("Débit d'air humide", vflow)
        form.addRow("Pas de requête API", interval)

        note = QLabel(
            "La température et l'humidité sont lues sur l'API météo pour ces "
            "coordonnées. Le débit d'air humide est le seul réglage de la "
            "source ; il fixe le débit massique publié en sortie.")
        note.setWordWrap(True)

        boutons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        boutons.accepted.connect(dlg.accept)
        boutons.rejected.connect(dlg.reject)

        lay = QVBoxLayout(dlg)
        lay.addLayout(form)
        lay.addWidget(note)
        lay.addWidget(boutons)

        if dlg.exec_() != QDialog.Accepted:
            return False

        self.content.lat_edit.setText("%.6f" % lat.value())
        self.content.lon_edit.setText("%.6f" % lon.value())
        self.content.V_flow_edit.setText("%g" % vflow.value())
        self.content.request_interval_edit.setText("%g" % interval.value())
        self.onInputChanged()
        return True

    # Libellés métier des signaux lus par l'afficheur multi-signaux (item 2f).
    SIGNAL_LABELS = {
        "T": "Température air neuf (°C)",
        "RH": "Humidité relative (%)",
        "w": "Humidité absolue (g/kg air sec)",
        "h": "Enthalpie (kJ/kg air sec)",
        "F": "Débit massique air humide (kg/s)",
        "F_dry": "Débit massique air sec (kg/s)",
        "F_m3h": "Débit volumique (m³/h)",
        "Pv_sat": "Pression de vapeur saturante (Pa)",
    }


    def evalImplementation(self):
        self._model = None       # pas de modèle périmé publié si le calcul échoue
        u_T = self.content.T_edit.text()
        s_T = float(u_T)
        
        
        
        u_P = self.content.P_edit.text()
        s_P = float(u_P)
        
        s_RH = float(self.content.RH_edit.text())
        
        s_F_kgs = float(self.content.V_flow_edit.text())* air_humide.Air_rho_hum(s_T, s_RH, s_P*10**5)/3600
        
        
        
        
        
        

        
        # fluid=self.content.fluid.currentText()
        
        self.AN=FreshAir.Object()
        
        #lecture des données
        self.AN.F_m3h=float(self.content.V_flow_edit.text())
        self.AN.T=s_T
       # print("self.AN.T",self.AN.T)
        self.AN.RH=s_RH
        self.AN.Inlet.P=s_P*1e5
      #  print("self.AN.RH",self.AN.RH)

        #Calculer les propriétés d'air neuf
        self.AN.calculate()
        self._model = self.AN     # lu par l'afficheur multi-signaux (bus de signaux)
        
      #  print(self.AN.Inlet.propriete())
      #  print(self.AN.Outlet.propriete())
        
        
        self.h=self.AN.h
        
        
        
        self.value = [self.AN.w,self.AN.F,s_P,self.h]
       # print("air humide",self.value)
        
        self.markDirty(False)
        self.markInvalid(False)

        self.markDescendantsInvalid(False)
        self.markDescendantsDirty()

        self.grNode.setToolTip("")

        self.evalChildren()
       # print("données entrée = ",self.value)
        return self.value
   

       
            


        
    def propriete(self,Pro,I1,ValI1,I2,ValI2):
        result=PropsSI(Pro, I1, ValI1, I2, ValI2, self.fluid)
        return result
