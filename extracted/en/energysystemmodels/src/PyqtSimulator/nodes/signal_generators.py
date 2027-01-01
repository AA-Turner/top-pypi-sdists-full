# -*- coding: utf-8 -*-
"""Générateurs de signaux (sources SCALAIRES).

Ces nœuds produisent une valeur numérique unique (un scalaire) sur leur socket
de sortie, du même type que la sortie des nœuds d'« Opérations Math. »
(`Add`/`Substract`/`Multiply`/`Divide`). Ils s'y connectent donc directement
pour composer des petits calculs (ex. : `Constante × Rampe`, `offset + Sinus`).

Contrairement aux sources thermodynamiques (fluide `[fluid, F, P, h]`), la valeur
transportée ici est un simple nombre. Les signaux dépendant du temps exposent un
champ `t` (instant d'évaluation, en secondes) : le nœud publie la valeur du signal
à cet instant.
"""

from PyQt5.QtCore import QTimer

from PyqtSimulator.calc_conf import (
    register_node,
    OP_NODE_SIGNAL_CONST,
    OP_NODE_SIGNAL_SINE,
    OP_NODE_SIGNAL_RAMP,
    OP_NODE_SIGNAL_STEP,
    OP_NODE_SIGNAL_SQUARE,
    OP_NODE_SIGNAL_PID,
)
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, fmt
from PyqtSimulator.nodes.signal_bus import inject_incoming, recompute_signal_targets
from NodeEditor.nodeeditor.utils import dumpException
from ThermodynamicCycles.Signals.PIDController import Object as PIDController
from ThermodynamicCycles.Signals import generators


class _SignalNode(CalcNode):
    """Base commune des générateurs de signaux : source scalaire (0 entrée, 1
    sortie). Les sous-classes n'implémentent que `compute()` -> float."""

    @property
    def _signal_model(self):
        """Grandeur émise sur une liaison de SIGNAL : la valeur du générateur."""
        from types import SimpleNamespace
        try:
            return SimpleNamespace(value=float(self.compute()))
        except Exception:
            return None

    # Emplacement des sockets (editable) : ("side", y%, dx_px, dy_px).
    SOCKET_POS_INPUTS = []
    SOCKET_POS_OUTPUTS = [("center", 50, 37, -22)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = []
    OUTPUTS = [1]                       # socket scalaire (même type que la sortie des opérateurs Math.)
    HEIGHT = 260
    WIDTH = 220
    RESULTS = [("y", "Valeur de sortie")]

    def compute(self):
        """Retourne la valeur scalaire du signal. À implémenter par les sous-classes."""
        raise NotImplementedError

    def evalImplementation(self):
        try:
            y = float(self.compute())
            self.value = y                       # scalaire porté par le socket de sortie
            self.show_result("y", fmt(y, "%.6g"))
            self.markDirty(False)
            self.markInvalid(False)
            self.markDescendantsInvalid(False)
            self.markDescendantsDirty()
            self.grNode.setToolTip("")
            self.evalChildren()
            return self.value
        except Exception as e:
            self.markInvalid()
            self.grNode.setToolTip(str(e))
            dumpException(e)
            return None


def _as_scalar(value, default=None):
    if isinstance(value, bool):
        return default
    if isinstance(value, (int, float)):
        return float(value)
    return default


@register_node(OP_NODE_SIGNAL_CONST)
class CalcNode_SignalConst(_SignalNode):
    icon = "icons/signal_const.svg"
    op_code = OP_NODE_SIGNAL_CONST
    op_title = "Constante"
    content_label_objname = "calc_node_signal_const"

    INPUTS = []
    OUTPUTS = [1]
    FIELDS = [
        ("value", "Valeur (scalaire)", 1.0),
    ]

    def compute(self):
        return self.num("value")


@register_node(OP_NODE_SIGNAL_SINE)
class CalcNode_SignalSine(_SignalNode):
    icon = "icons/signal_sine.svg"
    op_code = OP_NODE_SIGNAL_SINE
    op_title = "Sinus"
    content_label_objname = "calc_node_signal_sine"

    INPUTS = []
    OUTPUTS = [1]
    FIELDS = [
        ("amp", "Amplitude", 1.0),
        ("freq", "Fréquence (Hz)", 1.0),
        ("phase", "Phase (°)", 0.0),
        ("offset", "Décalage (offset)", 0.0),
        ("t", "Temps t (s)", 0.0),
    ]

    def compute(self):
        return generators.sine(self.num("amp"), self.num("freq"), self.num("phase"),
                               self.num("offset"), self.num("t"))


@register_node(OP_NODE_SIGNAL_RAMP)
class CalcNode_SignalRamp(_SignalNode):
    icon = "icons/signal_ramp.svg"
    op_code = OP_NODE_SIGNAL_RAMP
    op_title = "Rampe"
    content_label_objname = "calc_node_signal_ramp"

    INPUTS = []
    OUTPUTS = [1]
    FIELDS = [
        ("slope", "Pente (par s)", 1.0),
        ("y0", "Valeur initiale", 0.0),
        ("t", "Temps t (s)", 0.0),
    ]

    def compute(self):
        return generators.ramp(self.num("y0"), self.num("slope"), self.num("t"))


@register_node(OP_NODE_SIGNAL_STEP)
class CalcNode_SignalStep(_SignalNode):
    icon = "icons/signal_step.svg"
    op_code = OP_NODE_SIGNAL_STEP
    op_title = "Échelon"
    content_label_objname = "calc_node_signal_step"

    INPUTS = []
    OUTPUTS = [1]
    FIELDS = [
        ("before", "Valeur avant", 0.0),
        ("after", "Valeur après", 1.0),
        ("tstep", "Instant de bascule (s)", 1.0),
        ("t", "Temps t (s)", 0.0),
    ]

    def compute(self):
        return generators.step(self.num("before"), self.num("after"),
                               self.num("tstep"), self.num("t"))


@register_node(OP_NODE_SIGNAL_SQUARE)
class CalcNode_SignalSquare(_SignalNode):
    icon = "icons/signal_square.svg"
    op_code = OP_NODE_SIGNAL_SQUARE
    op_title = "Créneau"
    content_label_objname = "calc_node_signal_square"

    INPUTS = []
    OUTPUTS = [1]
    FIELDS = [
        ("high", "Niveau haut", 1.0),
        ("low", "Niveau bas", 0.0),
        ("period", "Période (s)", 1.0),
        ("duty", "Rapport cyclique (0-1)", 0.5),
        ("t", "Temps t (s)", 0.0),
    ]

    def compute(self):
        return generators.square(self.num("high"), self.num("low"), self.num("period"),
                                 self.num("duty"), self.num("t"))


@register_node(OP_NODE_SIGNAL_PID)
class CalcNode_SignalPID(CalcNode):
    icon = "icons/signal_pid.svg"
    op_code = OP_NODE_SIGNAL_PID
    op_title = "PID"
    content_label_objname = "calc_node_signal_pid"

    # Disposition demandee par Zoheir (2026-11-28) : la CONSIGNE entre a
    # gauche, la COMMANDE sort a droite, la MESURE arrive par le BAS. Les deux
    # entrees etaient a gauche (x = -37) et se confondaient a la lecture d'un
    # schema de regulation.
    #   input1 = mesure (measurement)  -> en bas, sous le symbole
    #   input2 = consigne (setpoint)   -> a gauche, a mi-hauteur
    # L'ancre "center" place la socket au centre du symbole ; le decalage (dx,
    # dy) est en pixels, ecrit pour une boite de 72 px.
    SOCKET_POS_INPUTS = [("center", 50, 0, 58), ("center", 50, -42, 0)]
    SOCKET_POS_OUTPUTS = [("center", 50, 42, 0)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    SIGNAL_PORT = True
    HAS_SIGNAL_SOCKET = False
    INPUTS = [5, 5]   # [mesure signal, consigne signal optionnelle]
    OUTPUTS = [5]     # commande signal vers vanne motorisee
    HEIGHT = 380
    WIDTH = 240

    CHOICES = [
        ("auto_run", "PID asynchrone temps réel", ["Oui", "Non"], "Oui"),
        # Défaut « Direct », comme PIDController (reverse_action = False) :
        # une vanne qui règle un débit ou un chauffage en s'ouvrant demande
        # l'action directe. Le défaut « Inverse » (corrigé le 28/09/2026)
        # fermait la vanne quand la mesure manquait.
        ("action", "Sens d'action PID", ["Direct", "Inverse"], "Direct"),
    ]
    FIELDS = [
        ("sp", "Consigne défaut", 60.0),
        ("pv", "Mesure défaut", 50.0),
        ("kp", "Kp", 0.015),
        ("ki", "Ki", 0.003),
        ("kd", "Kd", 0.0),
        ("dt", "Pas PID (s)", 1.0),
        ("umin", "Sortie min", 0.0),
        ("umax", "Sortie max", 1.0),
        ("bias", "Bias", 0.0),
        ("imin", "Intégrale min", -2.0),
        ("imax", "Intégrale max", 2.0),
    ]
    FIELD_SIGNAL_ATTR = {
        "sp": "setpoint",
        "pv": "measurement",
    }
    RESULTS = [
        ("u", "Sortie PID"),
        ("delta", "Delta consigne-mesure"),
        ("p", "Terme P"),
        ("i", "Terme I"),
        ("d", "Terme D"),
    ]

    #: classe du modele backend ; un noeud derive (PID adaptatif) la remplace
    MODEL_CLASS = PIDController

    def initSettings(self):
        super().initSettings()
        self._model = self.MODEL_CLASS()
        self._sim_time = 0.0
        self._clock = QTimer()
        self._clock.timeout.connect(self._on_clock_tick)
        self._configure_clock()
        self._apply_socket_tooltips()

    def _apply_socket_tooltips(self):
        """Libellés explicites des 3 ports signal du PID pour faciliter le câblage."""
        try:
            if len(self.inputs) >= 1 and getattr(self.inputs[0], "grSocket", None) is not None:
                self.inputs[0].grSocket.setToolTip(
                    "MEAS (entrée signal) : mesure du procédé (ex. température capteur)."
                )
            if len(self.inputs) >= 2 and getattr(self.inputs[1], "grSocket", None) is not None:
                self.inputs[1].grSocket.setToolTip(
                    "SP (entrée signal optionnelle) : consigne variable ; sinon consigne fixe 'sp'."
                )
            if len(self.outputs) >= 1 and getattr(self.outputs[0], "grSocket", None) is not None:
                self.outputs[0].grSocket.setToolTip(
                    "OUT (sortie signal) : commande PID 0..1 vers actionneur (ex. alpha vanne)."
                )
        except Exception:
            pass

    def _configure_clock(self):
        if not hasattr(self, "_clock"):
            return
        period_ms = int(round(max(1e-3, self.num("dt", 1.0)) * 1000.0))
        self._clock.setInterval(max(1, period_ms))
        if self.choice("auto_run", "Oui") == "Oui":
            self._clock.start()
        else:
            self._clock.stop()

    def onInputChanged(self, socket=None):
        self._configure_clock()
        super().onInputChanged(socket)

    def _on_clock_tick(self):
        if self.choice("auto_run", "Oui") != "Oui":
            return
        self.markDirty()
        self.eval()
        # Les liens signal n'étant pas des dépendances de graphe classiques,
        # on force la mise à jour des cibles (ex. vanne pilotée par alpha).
        recompute_signal_targets(self)

    def onSignalInputsUpdated(self):
        """Cible d'un signal (consigne d'une serie chronologique...) : le PID se
        RECALCULE (03/12/2026) -- `recompute_signal_targets` ne faisait que le
        marquer sale, et une boucle pilotee par une serie ne se fermait jamais
        (commande figee). Meme comportement que l'afficheur et la vanne 3 voies."""
        try:
            self.markDirty()
            self.eval()
        except Exception:
            pass

    def evalImplementation(self):
        """Mesure reliee par une arete de SIGNAL partant de la socket de signal
        d'un equipement (ex. P_bar d'un ballon, 03/12/2026) : l'amont n'est pas
        une sortie ordinaire, `getInputWithSocketIndex` ne le voit pas et le
        PID se croyait debranche (« Connect all inputs »). La mesure arrive de
        toute facon par `inject_incoming` : le calcul a lieu. Mesure reliee a
        une sortie ordinaire : chemin historique inchange."""
        node0, _ = self.getInputWithSocketIndex(0)
        if node0 is None and self.inputs and self.inputs[0].edges:
            val = self.evalOperation(None, None)
            self.value = val
            self.markDirty(False)
            self.markInvalid(False)
            self.grNode.setToolTip("")
            self.markDescendantsDirty()
            self.evalChildren()
            return val
        return super().evalImplementation()

    def evalOperation(self, input1, input2):
        self._apply_socket_tooltips()
        dt = max(1e-3, self.num("dt", 1.0))
        horodatage = self._advance_time(dt)      # peut remettre le modele a neuf
        model = self._model if isinstance(self._model, self.MODEL_CLASS) else self.MODEL_CLASS()
        model.Timestamp = horodatage

        # Contrat de ce noeud: consigne en parametre (sp), mesure recue par
        # liaison de signal (measurement) ; pv sert de valeur de secours.
        model.setpoint = self.num("sp", 60.0)
        model.measurement = self.num("pv", 50.0)
        model.Kp = self.num("kp", 0.015)
        model.Ki = self.num("ki", 0.003)
        model.Kd = self.num("kd", 0.0)
        model.dt = dt
        model.reverse_action = (self.choice("action", "Direct") == "Inverse")
        # Sortie de commande vanne borneee 0..1 (ouverture relative).
        model.out_min = self.num("umin", 0.0)
        model.out_max = self.num("umax", 1.0)
        model.bias = self.num("bias", 0.0)
        model.i_min = self.num("imin", -2.0)
        model.i_max = self.num("imax", 2.0)
        self._configure_model(model)

        # Permet de piloter setpoint/measurement via socket de signal.
        inject_incoming(self, model)

        u = model.calculate()
        self._model = model
        self.value = float(u)
        self.show_result("u", fmt(model.output, "%.6g"))
        self.show_result("delta", fmt(model.error, "%.6g"))
        self.show_result("p", fmt(model.p_term, "%.6g"))
        self.show_result("i", fmt(model.i_term, "%.6g"))
        self.show_result("d", fmt(model.d_term, "%.6g"))
        self._show_extra_results(model)
        return self.value

    # Points d'extension (sans effet ici : le PID simple reste inchange).
    def _advance_time(self, dt):
        """Instant de l'action.

        Regime permanent : chaque calcul avance l'horloge interne de `dt`
        (inchange). Simulation pilotee par une SERIE CHRONOLOGIQUE (horloge de
        scene publiee en convention « backward » par le noeud 980, 03/12/2026) :
        l'instant est celui de la scene -- PIDController n'integre alors qu'une
        fois par pas, avec le pas REEL de la serie, et une reevaluation au meme
        instant recalcule la sortie sans integrer (dt = 0). Changement
        d'horloge (debut de simulation, retour au regime permanent) : modele
        remis a neuf, chaque simulation repart du meme etat."""
        from PyqtSimulator.nodes.signal_bus import scene_time, scene_time_hold
        scene = getattr(self, "scene", None)
        t = scene_time(scene)
        precedent = getattr(self, "_series_t", None)
        if t is not None and scene_time_hold(scene) == "backward":
            if precedent is None or t < precedent:
                self._model = self.MODEL_CLASS()
            self._series_t = t
            return t
        if precedent is not None:
            self._model = self.MODEL_CLASS()
            self._series_t = None
        self._sim_time += dt
        return self._sim_time

    def _configure_model(self, model):
        """Reglages propres a un noeud derive, avant injection des signaux."""

    def _show_extra_results(self, model):
        """Resultats propres a un noeud derive."""
