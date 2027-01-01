# -*- coding: utf-8 -*-
"""Nœud « Régulateur tout-ou-rien » : ``Signals.OnOffController`` (relais à
hystérésis générique). Mesure reçue par SIGNAL (entrée basse), commande
émise par SIGNAL (``output`` : valeur en marche / à l'arrêt). Mêmes règles
que le PID sous une série chronologique : recalculé quand un signal le met à
jour, horodatage = horloge de la série (compteur de démarrages et temps de
marche), état remis à neuf au début de chaque simulation."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_SIGNAL_ONOFF
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, fmt
from PyqtSimulator.nodes.signal_bus import inject_incoming

from ThermodynamicCycles.Signals.OnOffController import Object as OnOffController

ACTIONS = ["Inverse (marche sous le seuil bas)", "Directe (marche au-dessus du seuil haut)"]


@register_node(OP_NODE_SIGNAL_ONOFF)
class CalcNode_SignalOnOff(CalcNode):
    icon = "icons/signal_onoff.svg"
    op_code = OP_NODE_SIGNAL_ONOFF
    op_title = "Régulateur tout-ou-rien"
    content_label_objname = "calc_node_signal_onoff"

    SOCKET_POS_INPUTS = [("center", 50, 0, 58)]
    SOCKET_POS_OUTPUTS = [("center", 50, 42, 0)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    SIGNAL_PORT = True
    HAS_SIGNAL_SOCKET = False
    INPUTS = [5]
    OUTPUTS = [5]
    HEIGHT = 470
    WIDTH = 240
    CHOICES = [("action", "Sens d'action", ACTIONS, ACTIONS[0])]
    FIELDS = [
        ("on", "Seuil de marche", 8.0),
        ("off", "Seuil d'arrêt", 8.5),
        ("out_on", "Commande en marche", 1.0),
        ("out_off", "Commande à l'arrêt", 0.0),
        ("pv", "Mesure défaut", 8.25),
        # charge / décharge (03/12/2026) : 0 = arrêt/démarrage pur (inchangé)
        ("tidle", "Temporisation à vide avant arrêt (s, 0 = arrêt direct)", 0.0),
        ("fidle", "Puissance à vide / pleine charge (Atlas Copco p. 56 : 0,15-0,30 à vis)", ""),
        ("pfull", "Puissance à pleine charge (kW, énergie ; vide = non chiffrée)", ""),
    ]
    FIELD_SIGNAL_ATTR = {"pv": "measurement"}
    RESULTS = [
        ("u", "Commande"),
        ("etat", "État"),
        ("starts", "Démarrages"),
        ("run", "Temps de marche (min)"),
        ("demarrages_moteur", "Démarrages moteur"),
        ("vide", "Temps à vide (min)"),
        ("pfrac", "Puissance relative (-)"),
        ("energie", "Énergie (kWh)"),
    ]

    def initSettings(self):
        super().initSettings()
        self._model = OnOffController()
        self._series_t = None

    def onSignalInputsUpdated(self):
        try:
            self.markDirty()
            self.eval()
        except Exception:
            pass

    def evalImplementation(self):
        node0, _ = self.getInputWithSocketIndex(0)
        if node0 is None and not (self.inputs and self.inputs[0].edges):
            return super().evalImplementation()      # « Connect all inputs »
        val = self.evalOperation(None, None)
        self.value = val
        self.markDirty(False)
        self.markInvalid(False)
        self.grNode.setToolTip("")
        self.markDescendantsDirty()
        self.evalChildren()
        return val

    def _horodatage(self):
        from PyqtSimulator.nodes.signal_bus import scene_time, scene_time_hold
        scene = getattr(self, "scene", None)
        t = scene_time(scene)
        if t is not None and scene_time_hold(scene) == "backward":
            if self._series_t is None or t < self._series_t:
                self._model = OnOffController()           # nouvelle simulation
            self._series_t = t
            return t
        if self._series_t is not None:
            self._model = OnOffController()
            self._series_t = None
        return None

    def evalOperation(self, input1, input2):
        t = self._horodatage()
        m = self._model if isinstance(self._model, OnOffController) else OnOffController()
        m.Timestamp = t
        m.reverse_action = self.choice("action", ACTIONS[0]) == ACTIONS[0]
        m.on_threshold, m.off_threshold = self.num("on"), self.num("off")
        m.output_on, m.output_off = self.num("out_on", 1.0), self.num("out_off", 0.0)
        m.measurement = self.num("pv")
        tidle = self.num("tidle", 0.0)
        m.idle_time_s = tidle if tidle > 0 else None
        fidle = str(self.get_param_text("fidle", "") or "").strip().replace(",", ".")
        m.idle_power_fraction = float(fidle) if fidle else None
        pfull = str(self.get_param_text("pfull", "") or "").strip().replace(",", ".")
        m.full_load_power_W = float(pfull) * 1e3 if pfull else None
        inject_incoming(self, m)
        u = m.calculate()
        self._model = m
        self.show_result("u", fmt(u, "%.6g"))
        self.show_result("etat", m.state)
        self.show_result("starts", str(m.starts))
        self.show_result("run", fmt(m.run_time_s, "%.2f", 1.0 / 60.0))
        self.show_result("demarrages_moteur", str(m.motor_starts))
        self.show_result("vide", fmt(m.idle_time_total_s, "%.2f", 1.0 / 60.0))
        self.show_result("pfrac", fmt(m.power_fraction, "%.3f"))
        self.show_result("energie", fmt(m.energy_J, "%.4f", 1.0 / 3.6e6)
                         if m.full_load_power_W is not None else "-")
        return float(u)
