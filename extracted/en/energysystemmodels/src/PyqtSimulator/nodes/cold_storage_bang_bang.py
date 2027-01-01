# -*- coding: utf-8 -*-
'''Noeud composite chambre froide et regulation frigorifique bang-bang.'''

from types import SimpleNamespace

from NodeEditor.nodeeditor.utils import dumpException

from PyqtSimulator.calc_conf import OP_NODE_COLD_STORAGE_BANG_BANG, register_node
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, fmt
from ThermodynamicCycles.Refrigeration.ColdStorageTank import Object as ColdStorageTank
from ThermodynamicCycles.Refrigeration.RefrigerationBangBang import Object as RefrigerationBangBang


@register_node(OP_NODE_COLD_STORAGE_BANG_BANG)
class CalcNode_ColdStorageBangBang(CalcNode):
    MODEL_DEPENDENCIES = [
        'ThermodynamicCycles/Refrigeration/ColdStorageTank.py',
        'ThermodynamicCycles/Refrigeration/RefrigerationBangBang.py',
    ]
    icon = 'icons/cta_chambre_froide.svg'
    op_code = OP_NODE_COLD_STORAGE_BANG_BANG
    op_title = 'Chambre froide bang-bang'
    content_label_objname = 'calc_node_cold_storage_bang_bang'
    # Emplacement des sockets (editable) : ("side", y%, dx_px, dy_px).
    SOCKET_POS_INPUTS = []
    SOCKET_POS_OUTPUTS = []
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = []
    OUTPUTS = []
    HEIGHT = 500
    WIDTH = 250
    CHOICES = [
        # « Non » : une lecture du thermostat par pas (calcul historique). « Oui » :
        # pas coupe au franchissement du seuil, nombre de demarrages exact.
        ('step_cutting', 'Couper le pas au seuil', ['Non', 'Oui'], 'Non'),
    ]
    FIELDS = [
        ('volume', 'Volume thermique (m3)', 0.06),
        ('rho', 'Masse volumique (kg/m3)', 1060.0),
        ('cp', 'Capacite thermique (J/kgK)', 3060.0),
        ('q_air', 'Apport thermique (W)', 2000.0),
        ('p_cold', 'Puissance frigorifique ON (W)', 3000.0),
        ('opening', 'Temperature demarrage (degC)', -39.0),
        ('closing', 'Temperature arret (degC)', -40.0),
        ('initial', 'Temperature initiale (degC)', -25.0),
        ('step', 'Pas de temps (s)', 30.0),
        ('duration', 'Duree simulee (h)', 6.0),
    ]
    RESULTS = [
        ('temperature', 'Temperature finale (degC)'),
        ('minimum', 'Temperature minimale (degC)'),
        ('maximum', 'Temperature maximale (degC)'),
        ('energy', 'Energie frigorifique (kWh)'),
        ('transitions', 'Transitions ON/OFF'),
        ('state', 'Etat final groupe'),
    ]

    # Libellés métier des signaux lus par l'afficheur multi-signaux (item 2f).
    SIGNAL_LABELS = {
        'T_final_degC': 'Temperature finale (degC)',
        'T_min_degC': 'Temperature minimale (degC)',
        'T_max_degC': 'Temperature maximale (degC)',
        'E_cold_kWh': 'Energie frigorifique (kWh)',
        'n_transitions': 'Transitions ON/OFF',
        'duty_cycle': 'Taux de marche du groupe (-)',
        'P_cold_mean_W': 'Puissance frigorifique moyenne (W)',
    }

    def evalImplementation(self):
        # Le noeud enchaine deux modeles (cuve + regulation) : il publie un
        # bilan de la simulation, remis a None si le calcul echoue.
        self._model = None
        try:
            opening = self.num('opening', -39.0)
            closing = self.num('closing', -40.0)
            if opening <= closing:
                raise ValueError('La temperature de demarrage doit etre superieure a celle d arret')
            tank = ColdStorageTank()
            tank.V = max(1e-9, self.num('volume', 0.06))
            tank.rho = max(1e-9, self.num('rho', 1060.0))
            tank.Cp = max(1e-9, self.num('cp', 3060.0))
            tank.Q_air = self.num('q_air', 2000.0)
            tank.t = max(1e-6, self.num('step', 30.0))
            tank.T = 273.15 + self.num('initial', -25.0)
            tank.Q_f_in = 0.0       # impose ensuite par le regulateur (advance)
            controller = RefrigerationBangBang()
            controller.T_opening = 273.15 + opening
            controller.T_closing = 273.15 + closing
            controller.P_f_opening = max(0.0, self.num('p_cold', 3000.0))
            controller.is_on = tank.T >= controller.T_opening
            controller.step_cutting = self.choice('step_cutting', 'Non') == 'Oui'
            duration = max(0.0, self.num('duration', 6.0)) * 3600.0
            steps = max(1, int(duration / tank.t) + 1)
            temperatures = []
            energy_kwh = 0.0
            transitions = 0
            steps_on = 0.0
            for index in range(steps):
                timestamp = index * tank.t
                controller.Timestamp = timestamp
                tank.Timestamp = timestamp
                controller.advance(tank)
                transitions += controller.n_transitions
                energy_kwh += controller.P_f_opening * controller.on_time / 3.6e6
                if controller.P_f_opening > 0.0:
                    steps_on += controller.on_time / tank.t
                temperatures += [controller.T_step_min - 273.15, controller.T_step_max - 273.15]
            final = tank.T - 273.15
            self._model = SimpleNamespace(
                T_final_degC=final,
                T_min_degC=min(temperatures),
                T_max_degC=max(temperatures),
                E_cold_kWh=energy_kwh,
                n_transitions=transitions,
                duty_cycle=steps_on / steps,
                P_cold_mean_W=energy_kwh * 3.6e6 / (steps * tank.t),
            )
            self.show_result('temperature', fmt(final, '%.2f'))
            self.show_result('minimum', fmt(min(temperatures), '%.2f'))
            self.show_result('maximum', fmt(max(temperatures), '%.2f'))
            self.show_result('energy', fmt(energy_kwh, '%.3f'))
            self.show_result('transitions', str(transitions))
            self.show_result('state', 'ON' if controller.is_on else 'OFF')
            self.value = []
            self.markDirty(False)
            self.markInvalid(False)
            self.grNode.setToolTip('')
            return self.value
        except Exception as exc:
            self.markInvalid()
            self.grNode.setToolTip(str(exc))
            dumpException(exc)
            return None
