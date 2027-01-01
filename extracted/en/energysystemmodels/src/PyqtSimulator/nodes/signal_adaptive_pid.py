# -*- coding: utf-8 -*-
"""Nœud « PID adaptatif » — frontend de `Signals.AdaptivePIDController`.

Régulateur GÉNÉRIQUE : il ne connaît ni vanne ni chauffage. Il règle une
mesure par une commande, comme le nœud « PID », et recale ses gains sur le
gain du procédé (Kp = Kp0·K0/K, Ki = Ki0·K0/K, Kd = Kd0·K0/K ; ASHRAE
Fundamentals 2021 ch.7, p.7.3 et p.7.20 éq. 12-16). Ce gain est :

* **estimé en ligne** (« En ligne ») à partir des seules commandes et
  mesures, sur un modèle premier ordre + retard pur (TC, TD) — moindres carrés
  récursifs (Wang & Cluett 2000, ch.8 éq. 8.5-8.6) ;
* **reçu par signal** (« Par signal ») d'un équipement qui le calcule par sa
  physique — par exemple la vanne 3 voies publie `gain_T_per_opening` ;
* ou ignoré (« Désactivée ») : le nœud est alors un PID à gains fixes,
  identique au nœud « PID » — utile pour comparer.

Le nœud « PID » d'origine n'est pas modifié.

Horloge : à chaque pas, le nœud publie l'instant simulé sur la scène
(`signal_bus.publish_scene_time`) ; les équipements à dynamique (tuyau avec
retard de transport, capteur avec constante de temps) avancent avec lui. Un
pas se fait dans l'ordre physique d'un régulateur échantillonné : (1) le
procédé avance jusqu'à t avec la commande précédente, (2) le régulateur lit
la mesure à t et calcule, (3) la nouvelle commande est appliquée à t.
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_SIGNAL_ADAPTIVE_PID
from PyqtSimulator.nodes.esm_node_helpers import fmt
from PyqtSimulator.nodes.signal_generators import CalcNode_SignalPID
from PyqtSimulator.nodes.signal_bus import (
    propagate_from_signal_targets, publish_scene_time,
)
from ThermodynamicCycles.Signals.AdaptivePIDController import Object as AdaptivePIDController

#: libellé IHM -> valeur du modèle
ADAPTATION_CHOICES = {
    "En ligne": "online",
    "Par signal": "signal",
    "Désactivée (gains fixes)": "off",
}


@register_node(OP_NODE_SIGNAL_ADAPTIVE_PID)
class CalcNode_SignalAdaptivePID(CalcNode_SignalPID):
    icon = "icons/signal_adaptive_pid.svg"
    op_code = OP_NODE_SIGNAL_ADAPTIVE_PID
    op_title = "PID adaptatif"
    content_label_objname = "calc_node_signal_adaptive_pid"
    HEIGHT = 560
    WIDTH = 260

    MODEL_CLASS = AdaptivePIDController
    # redeclares : le moteur de noeuds ne reconnait un noeud declaratif que
    # si SA classe porte INPUTS et OUTPUTS
    INPUTS = list(CalcNode_SignalPID.INPUTS)     # [mesure, consigne optionnelle]
    OUTPUTS = list(CalcNode_SignalPID.OUTPUTS)   # commande

    CHOICES = CalcNode_SignalPID.CHOICES + [
        ("adaptation", "Adaptation des gains", list(ADAPTATION_CHOICES), "En ligne"),
    ]
    # Kp/Ki/Kd du nœud PID deviennent le RÉGLAGE DE RÉFÉRENCE (Kp0, Ki0, Kd0),
    # valable pour le gain de procédé K0.
    FIELDS = CalcNode_SignalPID.FIELDS + [
        ("k0", "K0 : gain du procédé au réglage (unité mesure / unité sortie)", 1.0),
        ("tc", "TC : constante de temps du procédé (s)", 60.0),
        ("td", "TD : retard pur du procédé (s)", 0.0),
        ("memory", "Mémoire de l'estimateur (s, 0 = 5·(TC+TD))", 0.0),
        ("du_min", "Excitation minimale de la commande", 0.005),
        ("change", "Seuil de changement de régime (unité mesure, 0 = jamais)", 0.0),
        ("rmin", "K/K0 minimal", 0.1),
        ("rmax", "K/K0 maximal", 10.0),
        ("kproc", "Gain du procédé reçu (mode Par signal)", 0.0),
    ]
    FIELD_SIGNAL_ATTR = dict(CalcNode_SignalPID.FIELD_SIGNAL_ATTR, kproc="process_gain")
    FIELD_VISIBILITY = {
        "tc": ("adaptation", "En ligne"),
        "td": ("adaptation", "En ligne"),
        "memory": ("adaptation", "En ligne"),
        "du_min": ("adaptation", "En ligne"),
        "change": ("adaptation", "En ligne"),
        "kproc": ("adaptation", "Par signal"),
    }
    RESULTS = CalcNode_SignalPID.RESULTS + [
        ("khat", "Gain du procédé K̂"),
        ("ratio", "K0/K̂ appliqué aux gains"),
        ("kp_eff", "Kp appliqué"),
        ("ki_eff", "Ki appliqué"),
        ("status", "Adaptation"),
        ("changes", "Changements de régime détectés"),
    ]
    SIGNAL_LABELS = {
        "process_gain": "Gain du procédé K̂",
        "gain_ratio": "K0/K̂",
        "Kp": "Kp appliqué",
        "Ki": "Ki appliqué",
    }

    def initSettings(self):
        self._pending_time = None
        super().initSettings()

    # ------------------------------------------------------------------
    def _advance_time(self, dt):
        if self._pending_time is not None:
            self._sim_time = self._pending_time
            self._pending_time = None
            return self._sim_time
        return super()._advance_time(dt)

    def evalOperation(self, input1, input2):
        # Réglages propres à l'adaptation, posés AVANT le calcul commun du PID
        # (qui ne les touche pas) ; Kp/Ki/Kd saisis deviennent la référence
        # dans `_configure_model`.
        model = self._model if isinstance(self._model, self.MODEL_CLASS) else self.MODEL_CLASS()
        self._model = model
        model.adaptation = ADAPTATION_CHOICES.get(
            self.choice("adaptation", "En ligne"), "online")
        model.K0 = self.num("k0", 1.0)
        model.time_constant_s = self.num("tc", 60.0)
        model.dead_time_s = max(0.0, self.num("td", 0.0))
        memory = self.num("memory", 0.0)
        model.memory_s = memory if memory > 0 else None
        model.du_min = self.num("du_min", 0.005)
        change = self.num("change", 0.0)
        model.change_threshold = change if change > 0 else None
        model.ratio_min = self.num("rmin", 0.1)
        model.ratio_max = self.num("rmax", 10.0)
        if model.adaptation == "signal":
            # écrasé ensuite par le lien de signal entrant, s'il existe
            model.process_gain = self.num("kproc", 0.0) or None
        return super().evalOperation(input1, input2)

    def _configure_model(self, model):
        # le réglage saisi (Kp, Ki, Kd) est la référence ; les gains appliqués
        # en découlent (Kp = Kp0.K0/K̂ ...)
        model.Kp0, model.Ki0, model.Kd0 = model.Kp, model.Ki, model.Kd

    def _show_extra_results(self, model):
        self.show_result("khat", fmt(model.process_gain, "%.6g")
                         if model.process_gain is not None else "-")
        self.show_result("ratio", fmt(model.gain_ratio, "%.4g"))
        self.show_result("kp_eff", fmt(model.Kp, "%.6g"))
        self.show_result("ki_eff", fmt(model.Ki, "%.6g"))
        self.show_result("status", str(model.adaptation_status))
        self.show_result("changes", str(getattr(model, "regime_changes", 0)))

    # ------------------------------------------------------------------
    def step(self):
        """Un pas de régulation échantillonnée (voir l'en-tête du module).

        Appelé par l'horloge temps réel ; appelable directement (tests,
        simulation pas à pas). Rend la commande."""
        dt = max(1e-3, self.num("dt", 1.0))
        t = self._sim_time + dt
        scene = getattr(self, "scene", None)
        publish_scene_time(scene, t)
        # (1) le procédé avance jusqu'à t avec la commande précédente
        propagate_from_signal_targets(self)
        # (2) le régulateur lit la mesure à t
        self._pending_time = t
        self.markDirty()
        self.eval()
        # (3) la nouvelle commande est appliquée à t (pas de temps nul en aval)
        propagate_from_signal_targets(self)
        return self.value

    def _on_clock_tick(self):
        if self.choice("auto_run", "Oui") != "Oui":
            return
        self.step()
