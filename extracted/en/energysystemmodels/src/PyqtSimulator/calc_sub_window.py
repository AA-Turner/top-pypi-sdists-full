from PyQt5.QtGui import *
from PyQt5.QtCore import *
from PyqtSimulator.calc_conf import *
from NodeEditor.nodeeditor.node_scene import Scene
from NodeEditor.nodeeditor.node_editor_widget import NodeEditorWidget
from PyqtSimulator.calc_node_base import *
from NodeEditor.nodeeditor.node_edge import EDGE_TYPE_DIRECT, EDGE_TYPE_BEZIER, EDGE_TYPE_ORTHOGONAL
from NodeEditor.nodeeditor.node_graphics_view import MODE_EDGE_DRAG#, MODE_EDGES_REROUTING
from NodeEditor.nodeeditor.utils import dumpException
import os
import re
import threading
import logging
from pathlib import Path
import time

from PyqtSimulator.nodes.electrical_port import PortElectrique
from PyqtSimulator.scene_analysis import is_recycle_tear
from energysystemmodels.adapters.legacy_pyqt import legacy_scene_to_model
from energysystemmodels.kernels.hydraulic import default_hydraulic_registry
from energysystemmodels.results import SolveRequest
from energysystemmodels.runtime import ProcessBackend
from energysystemmodels.solver import HydraulicSteadyStateSolver, KernelSequentialSolver
from energysystemmodels.adapters.nodal_network import NodalNetworkSolver

#: Solveurs du backend isole selectionnables (variable d'environnement
#: ESM_BACKEND_SOLVER ou `setBackendSolver()`):
#:   'steady'     HydraulicSteadyStateSolver (historique : 1 source / 1 puits, ou
#:                1 pompe + 1 te + 2 tuyaux)
#:   'nodal'      NodalNetworkSolver (2026-09 : reseau maille quelconque, tes en
#:                cascade, plusieurs sources/puits, boucles)
#:   'sequential' KernelSequentialSolver (graphe acyclique, debits imposes)
BACKEND_SOLVERS = ("steady", "nodal", "sequential")

DEBUG = False
DEBUG_CONTEXT = False


RUNTIME_LOG = Path(
    os.environ.get(
        "ESM_RUNTIME_LOG",
        str(Path.cwd() / "pyqtsimulator_runtime.log"),
    )
)
runtime_logger = logging.getLogger("energysystemmodels.pyqtsimulator")
if not runtime_logger.handlers:
    runtime_logger.setLevel(logging.INFO)
    try:
        handler = logging.FileHandler(str(RUNTIME_LOG), encoding="utf-8")
        handler.setFormatter(logging.Formatter(
            "%(asctime)s %(levelname)s %(message)s"
        ))
        runtime_logger.addHandler(handler)
    except OSError:
        pass


def meshes_count(model):
    """Nombre de mailles independantes du graphe fluide (aretes - sommets +
    composantes connexes, graphe non oriente). Capteurs exclus ; les liaisons
    de signal sont deja ecartees par `legacy_scene_to_model`."""
    kept = {c.id for c in model.components if not c.type.startswith("instrument")}
    edges = {(k.source.component_id, k.target.component_id) for k in model.connections
             if k.source.component_id in kept and k.target.component_id in kept}
    verts = {v for e in edges for v in e}
    parent = {v: v for v in verts}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for a, b in edges:
        parent[find(a)] = find(b)
    return len(edges) - len(verts) + len({find(v) for v in verts})


class SceneAvecFichiers(Scene):
    """Scène dont le .json contient aussi les fichiers de mesures (voir ``fichiers_joints``)."""

    def donnees_a_enregistrer(self):
        from PyqtSimulator import fichiers_joints
        data = super().donnees_a_enregistrer()
        joints = fichiers_joints.a_joindre(self)
        if joints:
            data[fichiers_joints.CLE] = joints
        return data

    def avant_chargement(self, data):
        from PyqtSimulator import fichiers_joints
        fichiers_joints.lire(self, data)


class CalculatorSubWindow(NodeEditorWidget):
    Scene_class = SceneAvecFichiers
    calculationStarted = pyqtSignal(int)
    # `object` et non `bool` : la convergence a TROIS etats -- mesuree vraie,
    # mesuree fausse, et `None` quand rien n'a ete mesure (invariant n.3).
    calculationFinished = pyqtSignal(int, object)
    calculationStateChanged = pyqtSignal(object)
    # Resultat d'un calcul nodal fait dans un fil de fond (16/11/2026) :
    # (generation, resultat, message, debut, motif), livre au fil de l'IHM.
    nodalResultReady = pyqtSignal(object)

    def __init__(self):
        super().__init__()
        # self.setAttribute(Qt.WA_DeleteOnClose)

        self.setTitle()

        self.initNewNodeActions()

        self.scene.addHasBeenModifiedListener(self.setTitle)
        self.scene.history.addHistoryRestoredListener(self.onHistoryRestored)
        self.scene.addDragEnterListener(self.onDragEnter)
        self.scene.addDropListener(self.onDrop)
        self.scene.setNodeClassSelector(self.getNodeClassFromData)

        self._close_event_listeners = []
        self._calc_generation = 0
        self._calc_running = False
        self._calc_cancel_requested = False
        self._calc_order = []
        self._calc_index = 0
        self._calc_pass = 0
        self._calc_max_passes = 12
        #: passes maximales du moteur historique pour constater le point fixe
        #: (1 = comportement d'avant le 2026-11-09 : passe unique).
        self.legacy_max_passes = 6
        self._calc_previous_signature = None
        self._backend = None
        self._backend_future = None
        self._backend_previous_state = {}
        self._recycle_report = None       # boucles fermees : cf. _solveRecycles
        self._backend_threshold = int(
            os.environ.get("ESM_PROCESS_BACKEND_THRESHOLD", "100")
        )
        self.backend_solver_kind = self._normalizeSolverKind(
            os.environ.get("ESM_BACKEND_SOLVER", "steady")
        )
        self._calc_started_at = None
        self._async_enabled = True
        self._calc_timer = QTimer(self)
        self._calc_timer.setSingleShot(True)
        self._calc_timer.timeout.connect(self._beginAsyncRecalc)
        # resultat du fil de fond : toujours traite dans le fil de l'IHM
        self.nodalResultReady.connect(self._onNodalResultReady, Qt.QueuedConnection)
        # Restore legacy behavior: node edits trigger direct callback recalculation
        # instead of the async solver pipeline.
        self.scene._request_async_recalc = self._recalcAfterEdit

        #: onglets « Scène » / « Tracé » (`installerOnglets`) ; None sans fenêtre principale
        self.onglets = None

    def installerOnglets(self):
        """Ajoute la barre « Scène » / « Tracé » sous le schéma."""
        if self.onglets is None:
            from PyqtSimulator.onglet_trace import OngletsScene
            self.onglets = OngletsScene(self)
        return self.onglets

    def getNodeClassFromData(self, data):
        if 'op_code' not in data: return Node
        return get_class_from_opcode(data['op_code'])

    def doEvalOutputs(self):
        # A scene is deserialized node-by-node before its edges are restored.
        # Nodes may therefore still hold values computed from their constructor
        # defaults (or from an incomplete graph).  Invalidate the full graph once
        # all edges exist, then evaluate the real terminal paths.
        for node in self.scene.nodes:
            node.markDirty()
            node.markInvalid(False)

        # Cibles de signal dont le courant de sortie a change APRES que leur aval
        # l'a lu (voir la passe des liens de signal, plus bas, et `recalcAll`).
        self._signal_targets_changed = []

        # Boucles fermees (noeuds « Bouclage ») : iterees jusqu'au point fixe
        # AVANT la passe terminale. Sans noeud Bouclage, rien ne change.
        self._preEvalSignalSourcesOfLoops()
        self._solveRecycles()

        # Noeuds AUTONOMES (aucune socket de procede : groupe froid 450, aeration
        # 985, dispatch 986, paroi 981...) : ils ne sont sur aucun chemin remonte
        # depuis une sortie et ne sont pas des extremites libres. Sans cette passe,
        # « Simuler » laissait leurs resultats du calcul precedent : le livre lisait
        # COP 6,35 (cas par defaut 5/40 C) apres --set 2/50 C, pour 4,31 (item 2i,
        # 2026-11-23). Evalues EN PREMIER : ils peuvent fournir des signaux a la
        # chaine de procede. Les observateurs restent evalues en dernier.
        for node in self.scene.nodes:
            if getattr(node, "OBSERVER_EVAL", False):
                continue
            sockets = list(getattr(node, "inputs", []) or []) + list(
                getattr(node, "outputs", []) or [])
            if any(getattr(s, "socket_type", None) not in (5, 7) for s in sockets):
                continue                         # noeud de procede : chemin habituel
            if not hasattr(node, "evalImplementation") or getattr(node, "TERMINAL_EVAL", False):
                continue                         # terminaux (thermiques) : passe dediee
            node.markInvalid(False)
            node.eval()

        # eval all output nodes
        for node in self.scene.nodes:
            if node.__class__.__name__ == "CalcNode_Output":
                node.eval()

        # Capteurs terminaux: ils ne sont pas toujours dans la chaine d'eval
        # menant a un nœud Sortie. On les force pour rafraichir leur affichage.
        for node in self.scene.nodes:
            if node.__class__.__name__ in ("CalcNode_Sensor", "CalcNode_AirSensor"):
                node.markDirty()
                node.markInvalid(False)
                node.eval()

        # Noeuds terminaux qui ne sont ni Sortie ni capteur (emetteur, 2026-11-09).
        for node in self.scene.nodes:
            if getattr(node, "TERMINAL_EVAL", False):
                node.markDirty()
                node.markInvalid(False)
                node.eval()

        # Extremites LIBRES (2026-11-10) : une chaine ouverte sans noeud Sortie
        # n'etait jamais remontee -- Source -> Compresseur -> Chambre ->
        # Turbine ne calculait rien et s'affichait « converged ». Un composant
        # dont aucune sortie n'est reliee est un point de depart comme un
        # autre. Seulement s'il n'a pas deja ete calcule, et jamais quand une
        # boucle reste sans Bouclage (la remontee n'y terminerait pas).
        for node in self._freeEndsToEvaluate():
            if node.isDirty():
                node.markInvalid(False)
                node.eval()

        # Sources ISOLEES (VB163, 23/12/2026) : ni entree de fluide, ni sortie
        # reliee. Rien ne les remonte et `free_ends` les ecarte : « Simuler »
        # laissait les resultats du calcul precedent.
        from PyqtSimulator.scene_analysis import isolated_sources
        for node in isolated_sources(self.scene, OP_NODE_RECYCLE):
            if node.isDirty():
                node.markInvalid(False)
                node.eval()

        # Stabilisation: certaines propagations aval->amont re-marquent les
        # terminaux dirty pendant la meme passe (ordre des callbacks). On
        # draine quelques passes terminales pour laisser un etat coherent.
        for _ in range(3):
            dirty_outputs = [
                node for node in self.scene.nodes
                if node.__class__.__name__ == "CalcNode_Output" and node.isDirty()
            ]
            if not dirty_outputs:
                break
            for node in dirty_outputs:
                node.markInvalid(False)
                node.eval()

        # Noeuds OBSERVATEURS (analyse exergetique, 2026-11-10) : ils n'ont pas
        # de port, ils LISENT la scene calculee. Evalues en dernier, une fois
        # que tous les courants ont leur valeur.
        for node in self.scene.nodes:
            if getattr(node, "OBSERVER_EVAL", False):
                node.markDirty()
                node.markInvalid(False)
                node.eval()

        for node in self.scene.nodes:
            if node.__class__.__name__ in ("CalcNode_Sensor", "CalcNode_AirSensor") and node.isDirty():
                node.markInvalid(False)
                node.eval()

        def _resolve_node_ref(ref):
            if ref is None:
                return None
            if hasattr(ref, "eval"):
                return ref
            try:
                ref_id = int(ref)
            except Exception:
                return None
            for n in self.scene.nodes:
                if getattr(n, "id", None) == ref_id:
                    return n
            return None

        # Les liaisons SIGNAL ne font pas partie du graphe de flux classique.
        # Sans ce passage, un nœud uniquement utilisé comme source de signal
        # (ex. Heater_Cooler -> Afficheur) peut rester non évalué.
        links = list(getattr(self.scene, "_signal_links", []) or [])
        for link in links:
            src = _resolve_node_ref(link.get("src"))
            if src is None:
                continue
            link["src"] = src
            try:
                src.markInvalid(False)
            except Exception:
                pass
            try:
                src.eval()
            except Exception:
                pass
        # Rafraîchir ensuite les cibles de signal (afficheurs/récepteurs).
        # Une cible qui porte un courant (émetteur 997, vanne commandée...) a pu
        # être calculée par la remontée AVANT sa source de signal (bâtiment 995,
        # évalué avec les terminaux) : recalculée ici, elle change, mais son aval
        # garde le courant d'avant (25/12/2026). On relève ces cibles ;
        # `recalcAll` refait alors la passe, comme un second « Simuler ».
        avant_signal = {}
        for link in links:
            tgt = _resolve_node_ref(link.get("tgt"))
            if tgt is not None and id(tgt) not in avant_signal:
                avant_signal[id(tgt)] = (tgt, self._stableValue(getattr(tgt, "value", None)))
        for link in links:
            tgt = _resolve_node_ref(link.get("tgt"))
            if tgt is None:
                continue
            link["tgt"] = tgt
            try:
                tgt.markInvalid(False)
            except Exception:
                pass
            try:
                if hasattr(tgt, "onSignalInputsUpdated"):
                    tgt.onSignalInputsUpdated()
                else:
                    tgt.eval()
            except Exception:
                pass

        for tgt, valeur_avant in avant_signal.values():
            try:
                # Une cible à rappel de signal (vanne d'un régulateur) change à CHAQUE
                # passe par construction (une passe = un pas du régulateur) : la
                # refaire ferait avancer le régulateur d'un pas de plus.
                if (not hasattr(tgt, "onSignalInputsUpdated") and tgt.getChildrenNodes()
                        and self._stableValue(getattr(tgt, "value", None)) != valeur_avant):
                    self._signal_targets_changed.append(tgt)
            except Exception:
                pass

        # Passe finale: revalider explicitement les sorties apres les capteurs,
        # puis nettoyer leur etat dirty si une valeur exploitable est presente.
        for node in self.scene.nodes:
            if node.__class__.__name__ == "CalcNode_Output":
                if node.isDirty() or node.isInvalid():
                    node.markInvalid(False)
                    node.eval()
                if getattr(node, "value", None) is not None and not node.isInvalid():
                    node.markDirty(False)

        # Le bouton Simuler est un recalcul GLOBAL: les terminaux valides ne
        # doivent pas rester en etat "a recalculer" a la fin de la passe.
        for node in self.scene.nodes:
            if node.__class__.__name__ in ("CalcNode_Output", "CalcNode_Sensor", "CalcNode_AirSensor"):
                if not node.isInvalid():
                    node.markDirty(False)

    def _preEvalSignalSourcesOfLoops(self):
        """Avant d'itérer les boucles fermées : calcule les SOURCES de signal que la
        remontée ne calcule pas (nœuds autonomes ou terminaux : bâtiment 995...).

        `_solveRecycles` ne tire que l'amont des nœuds « Bouclage ». Un émetteur de
        la boucle qui reçoit `besoin_W` d'un bâtiment lisait donc le modèle du
        bâtiment d'AVANT ce calcul (celui de la construction du nœud à
        l'ouverture : champs par défaut) pendant toute l'itération (25/12/2026).
        Sans nœud Bouclage : aucun effet. Les nœuds à état temporel (régulateur,
        stockage) sont laissés à leur passe habituelle : les calculer une fois de
        plus les ferait avancer d'un pas."""
        if not any(is_recycle_tear(n) for n in self.scene.nodes):
            return
        from PyqtSimulator.nodes.signal_bus import _links, _resolve_node_ref
        vus = set()
        for link in _links(self.scene):
            src = _resolve_node_ref(self.scene, link.get("src"))
            if src is None or id(src) in vus:
                continue
            vus.add(id(src))
            if (is_recycle_tear(src) or getattr(src, "OBSERVER_EVAL", False)
                    or hasattr(src, "reset_time_state")
                    or hasattr(src, "onSignalInputsUpdated")
                    or not hasattr(src, "evalImplementation")):
                continue
            sockets = list(getattr(src, "inputs", []) or []) + list(
                getattr(src, "outputs", []) or [])
            autonome = not any(getattr(s, "socket_type", None) not in (5, 7) for s in sockets)
            if not (autonome or getattr(src, "TERMINAL_EVAL", False)):
                continue                         # nœud de procédé : calculé par la remontée
            try:
                src.markDirty()
                src.markInvalid(False)
                src.eval()
            except Exception:
                pass

    #: nombre de tours consécutifs de même écart (retour - estimation) à partir
    #: duquel une boucle non convergée est dite « en dérive constante »
    DRIFT_TURNS = 3

    @staticmethod
    def _recycleDriftMessage(tear, ecarts):
        """Phrase de diagnostic d'une boucle NON convergée dont une grandeur gagne
        la même quantité à chaque tour (retour = estimation + constante : aucun
        point fixe), ou "". `ecarts` : {indice: [retour - estimation, ...]}."""
        phrases = []
        # la pression d'abord : quand elle dérive, les propriétés du fluide bougent à chaque
        # tour et l'enthalpie suit de loin -- seule la cause est dite
        for k, serie in sorted(ecarts.items(), key=lambda kv: (kv[0] != 2, kv[0])):
            if phrases and k != 2 and 2 in ecarts and "pression" in phrases[0]:
                break
            fin = serie[-CalculatorSubWindow.DRIFT_TURNS:]
            if len(fin) < CalculatorSubWindow.DRIFT_TURNS:
                continue
            try:
                d = float(fin[-1])
                # 1e-3 : l'élévation d'une pompe (rho g H) bouge un peu avec la pression du tour
                constant = d != 0.0 and all(abs(float(v) - d) <= 1e-3 * abs(d) for v in fin)
            except (TypeError, ValueError):
                continue
            if not constant:
                continue
            if k == 2:
                phrases.append(
                    "la pression %s de %.4g bar à chaque tour (élévation des pompes ≠ pertes "
                    "de charge du circuit) : rien n'impose la pression dans la boucle. Choisir "
                    "« Pression : imposée ici » dans le nœud Bouclage (vase d'expansion), ou "
                    "un mélangeur à « P sortie imposée »"
                    % ("monte" if d > 0 else "baisse", abs(d)))
            elif k == 3:
                try:
                    kw = " (%.4g kW à %.4g kg/s)" % (abs(d) * float(tear.estimate()[1]),
                                                     float(tear.estimate()[1]))
                except Exception:
                    kw = ""
                phrases.append(
                    "l'enthalpie %s de %.4g kJ/kg à chaque tour%s : la chaleur fournie à la "
                    "boucle diffère de la chaleur cédée, et aucun équipement ne s'adapte "
                    "(deux puissances imposées). Donner une consigne de température à la "
                    "production, ou laisser l'émetteur à sa pleine capacité"
                    % ("monte" if d > 0 else "baisse", abs(d), kw))
            elif k == 1:
                phrases.append("le débit %s de %.4g kg/s à chaque tour"
                               % ("monte" if d > 0 else "baisse", abs(d)))
        if not phrases:
            return ""
        return " Dérive constante, sans point fixe : " + " ; ".join(phrases) + "."

    def _solveRecycles(self):
        """Itere les boucles fermees jusqu'au point fixe.

        Chaque noeud « Bouclage » delivre une estimation x = [fluide, F, P, h]
        sans remonter son entree ; une passe de tirage depuis son entree rend
        l'etat g(x) qui revient apres un tour. On met a jour x par
        l'acceleration de Wegstein du `FlowsheetSolver` existant (repli
        substitution directe), jusqu'a max |g - x| / |g| <= tolerance sur F, P
        et h. Le resultat est publie dans `self._recycle_report` -- residu
        MESURE, jamais un statut pose d'office (invariant n.3).
        Sans noeud Bouclage dans la scene : aucun effet, rapport `None`.
        """
        self._recycle_report = None
        tears = [n for n in self.scene.nodes if is_recycle_tear(n)]
        if not tears:
            return None
        from ThermodynamicCycles.Flowsheet.FlowsheetSolver import FlowsheetSolver
        accel = FlowsheetSolver(acceleration="wegstein")
        tol = min(t.num("tol", 1e-6) for t in tears)
        max_iter = max(1, max(int(round(t.num("maxit", 200))) for t in tears))
        guard = getattr(self.scene, "_iterative_children_evaluation", False)
        # Tirage seul : la propagation par poussee rejouerait la boucle a
        # chaque noeud sans rien apporter au point fixe.
        self.scene._iterative_children_evaluation = True
        residual, iteration, failure = None, 0, None
        import math
        from ThermodynamicCycles.Connect import reset_network
        # Un calcul précédent en ÉCHEC (amont non calculé, état non fini) laissait
        # son estimation au nœud : tous les « Simuler » suivants repartaient de cet
        # état impossible et échouaient au premier tour, même la scène corrigée
        # (25/12/2026). On repart alors des champs. Une limite d'itérations
        # atteinte sans échec garde la reprise à chaud, comme avant.
        for t in tears:
            if getattr(t, "_restart_from_fields", False):
                t._guess = None
                t._restart_from_fields = False
        ecarts = {t: {} for t in tears}          # retour - estimation, par grandeur et par tour
        try:
            for iteration in range(1, max_iter + 1):
                # Registre hydraulique GLOBAL : sans remise a zero, chaque tour
                # y empilerait les ports du tour precedent (piege « Etat
                # global » de CLAUDE.md).
                reset_network()
                for node in self.scene.nodes:
                    node.markDirty()
                    node.markInvalid(False)
                returned = {}
                for t in tears:
                    upstream, index = t.getInputWithSocketIndex(0)
                    if upstream is None:
                        failure = "Bouclage « %s » : entrée non connectée." % t.title
                        break
                    value = upstream.eval(index)
                    if not value or any(
                            len(value) <= k or value[k] is None
                            for k in t.TEAR_INDICES if k != 2):
                        failure = ("Bouclage « %s » : l'amont n'a pas été calculé (%s)."
                                   % (t.title, upstream.grNode.toolTip() or upstream.title))
                        break
                    returned[t] = list(value)
                if failure:
                    break
                residual = 0.0
                for t, g in returned.items():
                    x = t.estimate()
                    for k in t.TEAR_INDICES:
                        try:
                            ecarts[t].setdefault(k, []).append(g[k] - x[k])
                        except TypeError:
                            pass
                    for k in t.iterated_indices():
                        residual = max(residual, abs(g[k] - x[k]) / max(abs(g[k]), 1e-12))
                    t.record_pressure_gap(g, x)
                if residual <= tol:
                    break
                for t, g in returned.items():
                    x = t.estimate()
                    nouveau = list(g)
                    for k in t.iterated_indices():
                        nouveau[k] = accel._wegstein((id(t), k), x[k], g[k])
                    for k in t.TEAR_INDICES:
                        if k not in t.iterated_indices():
                            nouveau[k] = x[k]        # grandeur imposée par le nœud
                    t.set_estimate(nouveau)
        finally:
            self.scene._iterative_children_evaluation = guard

        ok = bool(failure is None and residual is not None and residual <= tol)   # jamais un booléen numpy
        derive = ""
        if not ok:
            derive = "".join(self._recycleDriftMessage(t, ecarts[t]) for t in tears)
        for t in tears:
            t.show_result("residu", "-" if residual is None else "%.2e" % residual)
            t.record_convergence(residual, iteration)   # publié au bus de signaux
            t.show_result("iter", "%d" % iteration)
            t.show_result("statut", ("convergé" if ok else "NON convergé") + t.pressure_gap_text())
            t.grNode.setToolTip(((failure or "") + derive).strip())
            try:
                fini = all(math.isfinite(float(t.estimate()[k])) for k in t.TEAR_INDICES)
            except (TypeError, ValueError, IndexError):
                fini = False
            t._restart_from_fields = bool(failure) or not fini
        self._recycle_report = {
            "converged": ok,
            "residual": residual,
            "iterations": iteration,
            "tolerance": tol,
            "message": (failure or (
                "Boucles fermées : point fixe atteint en %d itération(s), résidu %.2e."
                % (iteration, residual) if ok else
                "Boucles fermées NON convergées après %d itération(s), résidu %s."
                % (iteration, "-" if residual is None else "%.2e" % residual))) + derive,
        }
        return self._recycle_report

    def _clear_valid_dirty_flags(self):
        for node in self.scene.nodes:
            try:
                if not node.isInvalid():
                    node.markDirty(False)
            except Exception:
                pass

    #: message affiche quand « Simuler » confie un reseau maille au nodal
    MESHED_TO_NODAL = ("Réseau hydraulique maillé : le moteur historique (passe unique) "
                       "ne sait pas répartir les débits dans une maille et ne termine "
                       "pas toujours ; calcul confié au solveur nodal.")

    def chooseEngine(self):
        """Moteur qui convient a la scene : ``"nodal"`` si le solveur nodal la
        traduit ENTIEREMENT (reseau hydraulique / aeraulique), sinon
        ``"legacy_callback"`` (cycles, CTA, procedes...).

        Regle unique (2026-11-09) pour l'ouverture d'une scene ET le bouton
        « Simuler » : auparavant l'ouverture confiait au nodal toute scene
        traduisible, mais F5 ne le faisait que pour un reseau MAILLE -- un
        reseau arborescent changeait de moteur, donc de resultats, au premier
        recalcul.
        """
        return "nodal" if self._nodalCoversScene() else "legacy_callback"

    def simulate(self):
        """« Simuler » : UN bouton, le moteur est choisi par la scene.

        Comme les simulateurs commerciaux (Aspen Plus, HYSYS, EPANET) :
        l'utilisateur ne choisit pas le moteur. Regle (2026-11-09) :
          1. scene entierement traduite par le solveur nodal -> nodal ;
          2. sinon, la scene est decoupee en SOUS-GRAPHES independants
             (liaisons de tout type et liens de signal) ; chaque sous-graphe
             que le nodal traduit lui est confie, le reste au moteur
             historique, avec un statut COMBINE ;
          3. aucun sous-graphe nodal -> moteur historique seul.
        Les cas 1 et 3 sont exactement ceux d'avant : seule une scene MIXTE
        (un reseau hydraulique a cote d'un cycle, sans lien entre eux) change
        de chemin -- elle passait entiere par le moteur historique, qui ne
        resout pas les reseaux (piege « Reseaux mailles » de CLAUDE.md).
        """
        if self.chooseEngine() == "nodal":
            self.scene._nodal_refusal_by_node = {}
            return self.recalcNodal()
        plan = self._enginePlan()
        if plan is None:
            self._recordNodalRefusal([list(self.scene.nodes)])
            return self.recalcAll()
        self._recordNodalRefusal(plan[1])
        return self._simulateMixed(*plan)

    def _recordNodalRefusal(self, legacy_groups):
        """Retient, pour chaque noeud confie au moteur historique, la raison
        pour laquelle le solveur nodal n'a pas pris sa partie de scene.

        Un noeud « solveur nodal seulement » (charge thermique, vannes de
        consigne...) l'affiche dans son message d'erreur : auparavant il
        renvoyait a « Forcer le solveur nodal », et l'utilisateur ne voyait
        pas pourquoi sa scene ne convergeait pas (2026-11-23).
        """
        raisons = {}
        for groupe in legacy_groups:
            snapshot = None if len(legacy_groups) == 1 and len(groupe) == len(
                self.scene.nodes) else self._snapshotFor(groupe)
            raison = self.nodalRefusalReason(snapshot)
            for node in groupe:
                raisons[node.id] = raison
        self.scene._nodal_refusal_by_node = raisons

    # ------------------------------------------------------------------ #
    # Publication des etats : directe, ou COLLECTEE pour un calcul mixte
    # (un seul statut final, combine, au lieu de deux qui se contredisent).
    # ------------------------------------------------------------------ #
    def _publishRunning(self, node_count, engine):
        if getattr(self, "_collect", None) is not None:
            return
        self.calculationStarted.emit(node_count)
        self.calculationStateChanged.emit({
            "state": "running",
            "generation": self._calc_generation,
            "engine": engine,
            "nodes": node_count,
        })

    def _publishFinished(self, iterations, converged, details):
        collecte = getattr(self, "_collect", None)
        if collecte is not None:
            collecte.append(dict(details))
            return
        self.calculationFinished.emit(iterations, converged)
        self.calculationStateChanged.emit(details)

    # ------------------------------------------------------------------ #
    # Decoupage en sous-graphes (etape 3)
    # ------------------------------------------------------------------ #
    def _sceneComponents(self):
        """Sous-graphes independants : noeuds relies par une liaison de
        n'importe quel type ou par un lien de signal. Ordre de la scene."""
        nodes = list(self.scene.nodes)
        parent = {n.id: n.id for n in nodes}

        def racine(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        def unir(a, b):
            if a in parent and b in parent:
                parent[racine(a)] = racine(b)

        for edge in list(getattr(self.scene, "edges", []) or []):
            a = getattr(getattr(edge, "start_socket", None), "node", None)
            b = getattr(getattr(edge, "end_socket", None), "node", None)
            if a is not None and b is not None:
                unir(a.id, b.id)
        for link in list(getattr(self.scene, "_signal_links", []) or []):
            ids = []
            for ref in (link.get("src"), link.get("tgt")):
                ids.append(getattr(ref, "id", ref))
            if None not in ids:
                unir(*ids)
        groupes = {}
        for n in nodes:
            groupes.setdefault(racine(n.id), []).append(n)
        return list(groupes.values())

    def _sceneData(self, snapshot=None):
        """Scène sérialisée confiée au solveur nodal (`snapshot`, ou toute la
        scène), où les signaux reçus par les nœuds nodaux ont remplacé leurs
        paramètres (`signal_bus.apply_nodal_signal_inputs`). La scène et ses
        champs ne sont pas modifiés."""
        from PyqtSimulator.nodes.signal_bus import apply_nodal_signal_inputs
        data = snapshot if snapshot is not None else self.scene.serialize()
        return apply_nodal_signal_inputs(self.scene, data)

    def _snapshotFor(self, nodes):
        """Serialisation de la scene RESTREINTE a `nodes` (liaisons et liens
        de signal internes seulement)."""
        snap = self.scene.serialize()
        ids = {n.id for n in nodes}
        snap["nodes"] = [d for d in snap["nodes"] if d["id"] in ids]
        sockets = {s["id"] for d in snap["nodes"]
                   for s in list(d.get("inputs", [])) + list(d.get("outputs", []))}
        snap["edges"] = [e for e in snap["edges"]
                         if e["start"] in sockets and e["end"] in sockets]
        snap["signal_links"] = [l for l in snap.get("signal_links", []) or []
                                if l["src"] in ids and l["tgt"] in ids]
        return snap

    def _enginePlan(self):
        """(sous-graphes nodaux, sous-graphes historiques) pour une scene
        MIXTE ; None si un seul moteur convient a toute la scene."""
        composantes = self._sceneComponents()
        if len(composantes) < 2:
            return None
        nodaux, historiques = [], []
        for comp in composantes:
            (nodaux if self._nodalCoversSnapshot(self._snapshotFor(comp))
             else historiques).append(comp)
        if not nodaux:
            return None
        return nodaux, historiques

    def _simulateMixed(self, nodal_groups, legacy_groups):
        """Calcule chaque partie par son moteur et publie UN statut combine."""
        nodaux = [n for g in nodal_groups for n in g]
        historiques = [n for g in legacy_groups for n in g]
        self._clearTimeHistory()
        started = time.perf_counter()
        node_count = len(self.scene.nodes)
        self._calc_generation += 1
        self.calculationStarted.emit(node_count)
        self.calculationStateChanged.emit({
            "state": "running", "generation": self._calc_generation,
            "engine": "mixed", "nodes": node_count,
        })
        runtime_logger.info(
            "calculation_started generation=%d engine=mixed nodes=%d "
            "nodal_nodes=%d legacy_nodes=%d", self._calc_generation, node_count,
            len(nodaux), len(historiques))
        tous = self.scene.nodes
        parties = []
        self._collect = parties
        try:
            self.scene.nodes = nodaux
            try:
                self.recalcNodal(snapshot=self._snapshotFor(nodaux))
            finally:
                self.scene.nodes = tous
            if historiques:
                self.scene.nodes = historiques
                try:
                    self.recalcAll(allow_nodal=False)
                finally:
                    self.scene.nodes = tous
        finally:
            self._collect = None
        details = self._combineParts(parties)
        details["duration_s"] = time.perf_counter() - started
        details["generation"] = self._calc_generation
        runtime_logger.info(
            "calculation_finished generation=%d engine=mixed status=%s converged=%s",
            self._calc_generation, details["status"], details["converged"])
        self.calculationFinished.emit(details["iterations"], details["converged"])
        self.calculationStateChanged.emit(details)
        return details

    #: gravite croissante des statuts, pour le statut combine
    STATUS_SEVERITY = ("converged", "unknown", "not_converged", "failed")

    def _combineParts(self, parties):
        """Statut d'un calcul mixte : le PLUS DEFAVORABLE des parties.
        `converged` n'est vrai que si TOUTES les parties l'ont mesure."""
        rang = {s: i for i, s in enumerate(self.STATUS_SEVERITY)}
        statut = max((p.get("status") or "unknown" for p in parties),
                     key=lambda s: rang.get(s, 1), default="unknown")
        convs = [p.get("converged") for p in parties]
        # Deduit des statuts MESURES des parties, jamais pose (invariant n.3) :
        # un echec l'emporte ; vrai seulement si TOUTES ont mesure le leur.
        if any(c is False for c in convs):
            converged = False
        else:
            converged = (bool(convs) and all(c is True for c in convs)) or None
        physiques = [p.get("physical_ok") for p in parties]
        physical_ok = (False if any(x is False for x in physiques) else
                       True if physiques and all(x is True for x in physiques) else None)
        libelles = {"nodal": "Réseau(x) hydraulique(s) — solveur nodal",
                    "legacy_callback": "Reste de la scène — moteur historique"}
        message = "\n".join(
            "%s : %s%s" % (libelles.get(p.get("engine"), p.get("engine")),
                           p.get("status"),
                           ("\n" + p["message"]) if p.get("message") else "")
            for p in parties)
        return {
            "state": "finished",
            "engine": "mixed",
            "status": statut,
            "criterion": "per_subgraph",
            "iterations": max([int(p.get("iterations") or 0) for p in parties] or [0]),
            "converged": converged,
            "physical_ok": physical_ok,
            "residual": None,
            "boundary_pressure_residual": None,
            "message": message,
            "parts": tuple(parties),
            "analysis": tuple(m for p in parties for m in p.get("analysis", ())),
        }

    def simulateIterative(self):
        """Calcul ITERATIF jusqu'au point fixe, en tranches non bloquantes.

        Entree de `requestAsyncRecalc` (decision du 09/11/2026 : bouton a
        part, « Simuler » inchange). Contrairement a `recalcAll`, qui fait
        UNE passe et ne peut annoncer qu'un point fixe constate, ce chemin
        repasse la scene jusqu'a ce que sa signature (valeurs et validite de
        chaque noeud) ne bouge plus, au plus `_calc_max_passes` fois, et
        annonce un statut MESURE : `converged` ou `not_converged`. Une scene
        eligible au backend isole (>= `ESM_PROCESS_BACKEND_THRESHOLD` noeuds
        tous supportes) y est confiee, avec repli trace sur ce chemin.

        Rend False si un calcul tourne deja ou si le recalcul differe est
        suspendu (chargement de fichier) ; True si le calcul est programme.
        """
        if self._calc_running or not self._async_enabled:
            return False
        self._clearTimeHistory()
        self.requestAsyncRecalc(delay_ms=0)
        return True

    # ------------------------------------------------------------------
    # Arrangement automatique et cadrage (2026-11-10)
    # ------------------------------------------------------------------
    #: Marge laissee autour du schema quand il est cadre a l'ecran (px scene).
    FIT_MARGIN = 60.0

    def arrangeScene(self):
        """Range les noeuds selon leurs branchements, puis cadre le schema.

        Trace en couches, de gauche a droite (`PyqtSimulator.scene_layout`).
        L'operation ne touche qu'aux positions : aucune valeur n'est
        recalculee. Elle s'annule par Ctrl+Z. Rend le nombre de noeuds
        deplaces."""
        from PyqtSimulator.scene_layout import arrange_scene
        deplaces = arrange_scene(self.scene)
        if deplaces:
            self.scene.history.storeHistory("Arrangement automatique",
                                            setModified=True)
        self.fitSceneInView()
        return deplaces

    def fitSceneInView(self):
        """Cadre tout le schema dans la vue, sans jamais l'agrandir au-dela
        de l'echelle 1 (un petit schema n'a pas a remplir l'ecran). Le pas de
        zoom de la vue est resynchronise, pour que la molette reparte de la."""
        import math
        from PyQt5.QtCore import QRectF, Qt
        from PyqtSimulator.scene_layout import scene_visual_bounds
        bornes = scene_visual_bounds(self.scene)
        if bornes is None:
            return None
        g, h, d, b = bornes
        m = self.FIT_MARGIN
        rect = QRectF(g - m, h - m, (d - g) + 2 * m, (b - h) + 2 * m)
        vue = self.view
        vue.fitInView(rect, Qt.KeepAspectRatio)
        echelle = vue.transform().m11()
        if echelle > 1.0:
            vue.resetTransform()
            vue.centerOn(rect.center())
            echelle = 1.0
        pas = 10 + int(round(math.log(echelle) / math.log(vue.zoomInFactor)))
        vue.zoom = max(vue.zoomRange[0], min(vue.zoomRange[1], pas))
        return rect

    def recalcAll(self, allow_nodal=True):
        """Recalculate with the historical callback path used before solver changes.

        Exception (usine maillee, 2026-09-24) : un reseau hydraulique MAILLE
        que le solveur nodal traduit entierement lui est confie. Le moteur
        historique ne repartit pas les debits dans une maille (piege connu de
        CLAUDE.md) et, sur « Usine - reseau industriel maille », ne terminait
        pas (plus de 300 s, chaque noeud re-evalue par chaque chemin). Les
        autres scenes -- cycles, reseaux arborescents -- gardent ce moteur."""
        if allow_nodal and self._meshedHydraulicCoveredByNodal():
            return self.recalcNodal(reason=self.MESHED_TO_NODAL)
        self._clearTimeHistory()
        self._calc_generation += 1
        self._calc_cancel_requested = False
        self._calc_running = True
        self._calc_started_at = time.perf_counter()
        node_count = len(self.scene.nodes)
        self._calc_pass = 1
        self._publishRunning(node_count, "legacy_callback")
        runtime_logger.info(
            "calculation_started generation=%d engine=legacy_callback nodes=%d",
            self._calc_generation,
            node_count,
        )
        # Invariant n.3 de CLAUDE.md : aucun statut de convergence qui n'a pas
        # ete mesure. Cette passe est UNIQUE -- elle ne peut donc rien prouver
        # par elle-meme. Ce qu'on peut tout de meme mesurer sans la refaire :
        #   * la signature de scene avant/apres (valeurs + validite de chaque
        #     nœud) : inchangee, le point fixe est CONSTATE ;
        #   * le nombre de nœuds restes invalides : non nul, l'echec est AVERE.
        # Tout le reste est `unknown`, avec un residu `None`.
        signature_avant = self._sceneSignature()
        self.scene._boucle_vue = False
        try:
            self.doEvalOutputs()
            self._clear_valid_dirty_flags()
            status, converged, criterion, message = self._measuredPassStatus(
                signature_avant
            )
            # Point fixe MESURE (2026-11-09, « un seul bouton Simuler ») : une
            # passe unique ne prouve rien quand la scene a bouge. On la REFAIT
            # -- exactement ce que donnerait un nouvel appui sur F5 -- tant
            # que la signature change, au plus `legacy_max_passes` fois.
            # Mesure sur les 22 exemples du moteur historique : la 2e passe
            # reproduit la 1re a l'identique, le statut devient `converged`
            # sans qu'aucune valeur ne bouge. Pas de point fixe dans le
            # budget : `not_converged`, dit, jamais `converged`.
            # ⚠️ PAS sur un reseau hydraulique/aeraulique : la propagation de
            # pression par callbacks n'y est PAS idempotente -- une 2e passe
            # fait deriver la perte de charge (mesure : element passif op 520,
            # passe 1 = solveur nodal, passes suivantes s'en eloignent ;
            # `test_campagne_hydraulique_ihm`). Passe unique, comme avant.
            budget = (1 if self._sceneHasPressurePropagation()
                      else self.legacy_max_passes)
            # Exception à la passe unique (25/12/2026) : une cible de signal qui
            # porte un courant a changé APRÈS que son aval l'a lu (sa source de
            # signal n'est calculée qu'après la remontée). L'aval affichait le
            # courant d'avant, et il fallait un second « Simuler ». On le fait
            # ici, une fois. Aucune cible changée : passe unique, comme avant.
            repasse = budget == 1 and bool(getattr(self, "_signal_targets_changed", None))
            if repasse:
                signature_avant = self._sceneSignature()
                self._calc_pass += 1
                self.doEvalOutputs()
                self._clear_valid_dirty_flags()
                status, converged, criterion, message = self._measuredPassStatus(
                    signature_avant
                )
            while status == "unknown" and self._calc_pass < budget:
                signature_avant = self._sceneSignature()
                self._calc_pass += 1
                self.doEvalOutputs()
                self._clear_valid_dirty_flags()
                status, converged, criterion, message = self._measuredPassStatus(
                    signature_avant
                )
            if status == "unknown" and self._calc_pass > 1 and not repasse:
                status, converged, criterion = (
                    "not_converged", False, "scene_signature_fixed_point")
                message = ("Pas de point fixe après %d passes : les valeurs "
                           "changent encore d'une passe à l'autre."
                           % self._calc_pass)
                if any(hasattr(n, "reset_time_state") for n in self.scene.nodes):
                    # ex. PID + ballon : la mesure d'une passe commande la
                    # suivante, un calcul figé oscille (10/12/2026)
                    message += (" La scène contient un stockage ou un régulateur "
                                "qui évolue dans le temps : ")
                    if any(getattr(n, "op_code", None) == 980
                           for n in self.scene.nodes):
                        message += ("ouvrir le nœud Séries chronologiques et "
                                    "lancer « Simuler la scène sur toute la "
                                    "série ».")
                    else:
                        message += "lancer « Simulation temporelle »."
            elif status == "unknown" and budget == 1:
                message += (" Réseau hydraulique calculé par le moteur historique : "
                            "passe unique, car le repasser fait dériver les "
                            "pressions ; le solveur nodal mesure, lui, sa "
                            "convergence.")
                if repasse:
                    message += (" Passe refaite une fois : un signal a été reçu après "
                                "le calcul du nœud qui le lit.")
            # Certains callbacks/rafraichissements Qt surviennent juste apres la
            # passe de calcul et peuvent re-marquer des nœuds dirty. On applique
            # un dernier nettoyage sur le prochain tour de boucle d'evenements.
            QTimer.singleShot(0, self._clear_valid_dirty_flags)
        finally:
            self.scene._iterative_children_evaluation = False
            self._calc_running = False

        # Analyse de topologie (etape 2) : expliquer, jamais bloquer. Une
        # scene sans point de depart n'a RIEN calcule -- l'annoncer, au lieu
        # d'un « non mesure » ou d'un point fixe trivialement constate.
        analyse = self._analyzeScene("legacy_callback")
        if (analyse["flow_nodes"] and not analyse["terminal_nodes"]
                and not analyse.get("free_ends")
                and all(getattr(n, "value", None) is None for n in analyse["flow_nodes"])):
            status, converged, criterion = "failed", False, "no_starting_point"
            message = "Rien n'a été calculé."
        elif getattr(self.scene, "_boucle_vue", False):
            status, converged, criterion = "failed", False, "loop_without_recycle"
            message = "Calcul arrêté : une boucle fermée n'a pas de point de départ."
        else:
            # Un nœud sans son entrée obligatoire reste vide : la passe est stable,
            # mais la scène n'est pas calculée (invariant 3, 23/12/2026).
            vides = {n.title for n, _ in analyse["unconnected_inputs"]
                     if getattr(n, "value", None) is None}
            if vides and status != "failed":
                status, converged, criterion = "failed", False, "unconnected_inputs"
                message = "Nœud(s) non calculé(s) : %s." % ", ".join(sorted(vides))
        message = self._withAnalysis(message, analyse)

        duration = (
            time.perf_counter() - self._calc_started_at
            if self._calc_started_at is not None else 0.0
        )
        runtime_logger.info(
            "calculation_finished generation=%d engine=legacy_callback "
            "iterations=%d status=%s converged=%s criterion=%s duration_s=%.3f",
            self._calc_generation,
            self._calc_pass,
            status,
            converged,
            criterion,
            duration,
        )
        self._publishFinished(self._calc_pass, converged, {
            "state": "finished",
            "generation": self._calc_generation,
            "engine": "legacy_callback",
            "status": status,
            "criterion": criterion,
            "iterations": self._calc_pass,
            "duration_s": duration,
            "converged": converged,
            # Le moteur historique n'etablit AUCUN diagnostic physique : ni
            # bilan de masse, ni comptage de pressions negatives, ni residu de
            # pression aux frontieres. Recopier `converged` ici revenait a
            # affirmer une coherence que rien n'a verifiee.
            "physical_ok": None,
            # residu mesure seulement quand des boucles fermees ont ete iterees
            "residual": (self._recycle_report or {}).get("residual"),
            "boundary_pressure_residual": None,
            "message": message,
            "analysis": tuple(analyse["messages"]),
        })
        return node_count

    def _freeEndsToEvaluate(self):
        """Extremites libres de la scene (voir `scene_analysis.free_ends`),
        ou rien si une boucle fermee reste sans noeud Bouclage."""
        from PyqtSimulator.scene_analysis import analyze_scene
        try:
            analyse = analyze_scene(self.scene, OP_NODE_RECYCLE, "legacy_callback")
        except Exception as exc:              # l'analyse n'empeche jamais le calcul
            runtime_logger.warning("scene_analysis_failed error=%r", exc)
            return []
        if analyse["loops_without_recycle"]:
            return []
        return list(analyse.get("free_ends", ()))

    def _sceneHasPressurePropagation(self):
        """Vrai si un noeud de la scene est hydraulique ou aeraulique (type
        de l'adaptateur `legacy_pyqt`) : la propagation de pression par
        callbacks y vit, et elle n'est pas idempotente."""
        from energysystemmodels.adapters.legacy_pyqt import LEGACY_OPCODE_TYPES
        for node in self.scene.nodes:
            typ = LEGACY_OPCODE_TYPES.get(getattr(node, "op_code", None), "")
            if typ.startswith(("hydraulic.", "aeraulic.")):
                # Une pompe en « Débit imposé » ne lit aucune pression aval et
                # ne publie aucun débit amont : c'est la pompe d'un CYCLE
                # (Rankine, SEGS), pas un élément de réseau. Elle seule ne
                # justifie pas la passe unique -- ces deux exemples restaient
                # « non mesuré » (2026-11-10). Mesuré : la 2e passe y reproduit
                # la 1re à l'identique.
                if (getattr(node, "op_code", None) == OP_NODE_PUMP
                        and node.choice("mode", "") == "Débit imposé"):
                    continue
                return True
        return False

    def _analyzeScene(self, engine):
        """Constats de topologie de la scene (voir `scene_analysis`)."""
        from PyqtSimulator.scene_analysis import analyze_scene
        try:
            analyse = analyze_scene(self.scene, OP_NODE_RECYCLE, engine)
        except Exception as exc:              # l'analyse n'empeche jamais le calcul
            runtime_logger.warning("scene_analysis_failed error=%r", exc)
            analyse = {"messages": [], "flow_nodes": [], "terminal_nodes": [None]}
        self._scene_analysis = analyse
        # Etat PAR NOEUD (etape 4) : un noeud invalide faute d'entree reliee
        # dit laquelle, au lieu du generique « Connect all inputs ».
        for node, index in analyse.get("unconnected_inputs", ()):
            try:
                if node.isInvalid():
                    node.grNode.setToolTip(
                        "Entrée de fluide n°%d non reliée : relier un courant amont."
                        % (index + 1))
            except Exception:
                pass
        return analyse

    @staticmethod
    def _withAnalysis(message, analyse):
        constats = list(analyse.get("messages") or [])
        if not constats:
            return message
        texte = "Analyse de la scène :\n" + "\n".join("• " + c for c in constats)
        return ("%s\n%s" % (message, texte)).strip() if message else texte

    def recalcNodal(self, reason=None, snapshot=None, background=False):
        """Resout la scene par le SOLVEUR NODAL (Newton sur les pressions
        nodales) et applique le resultat aux noeuds graphiques.

        Second bouton de la barre d'outils, a cote de « Simuler » (moteur
        historique, inchange). Crash-test reseau d'usine 2026-09-24 : sur une
        scene maillee de 65 noeuds, `recalcAll` tournait plus de 12 min sans
        finir, le solveur nodal la resout en quelques secondes. Aucun seuil
        de taille ici : c'est l'utilisateur qui choisit ce moteur.

        Synchrone. Une scene que le solveur nodal ne sait pas traduire (noeud
        non hydraulique, puits sans pression...) finit en `failed` avec le
        message du traducteur -- aucun resultat partiel n'est applique.
        """
        from energysystemmodels.results import SolveStatus

        self._clearTimeHistory()
        self._calc_generation += 1
        started = time.perf_counter()
        node_count = len(self.scene.nodes)
        self._calc_running = True
        self._publishRunning(node_count, "nodal")
        runtime_logger.info(
            "calculation_started generation=%d engine=nodal nodes=%d",
            self._calc_generation, node_count,
        )
        try:
            data = self._sceneData(snapshot)     # lecture de la scene : fil de l'IHM
        except Exception as exc:
            self._calc_running = False
            return self._finishNodal(None, "Solveur nodal : %s" % exc, started, reason)
        if background:
            # Calcul dans un fil de fond : l'interface reste utilisable et la
            # barre de progression s'anime. Le resultat revient par
            # `nodalResultReady` ; il est ignore si le calcul a ete arrete ou
            # relance entre-temps (generation depassee).
            generation = self._calc_generation

            def travail():
                resultat, msg = self._solveNodalData(data)
                try:
                    self.nodalResultReady.emit((generation, resultat, msg, started, reason))
                except RuntimeError:              # fenetre fermee entre-temps
                    pass
            threading.Thread(target=travail, name="esm-nodal-%d" % generation,
                             daemon=True).start()
            return None
        result, message = self._solveNodalData(data)
        self._calc_running = False
        return self._finishNodal(result, message, started, reason)

    @staticmethod
    def _solveNodalData(data):
        """Traduction + resolution nodale d'un instantane de scene. Sans Qt :
        appelable depuis un fil de fond. Rend (resultat ou None, message)."""
        try:
            model = legacy_scene_to_model(data).model
            return NodalNetworkSolver().solve(SolveRequest.create(model)), ""
        except Exception as exc:          # traduction impossible : dit, pas masque
            return None, "Solveur nodal : %s" % exc

    def _onNodalResultReady(self, payload):
        generation, result, message, started, reason = payload
        if generation != self._calc_generation:
            runtime_logger.info("nodal_result_discarded generation=%d", generation)
            return                             # arrete ou relance entre-temps
        self._calc_running = False
        self._finishNodal(result, message, started, reason)

    def simulateInBackground(self):
        """« Simuler » depuis la fenetre (16/11/2026) : une scene confiee au
        solveur nodal est calculee dans un fil de fond -- l'interface reste
        cliquable, la barre de progression s'anime. Les autres moteurs
        (historique, scene mixte) evaluent les noeuds graphiques eux-memes et
        restent dans le fil de l'IHM. `simulate()` reste synchrone (scripts,
        tests)."""
        if self.chooseEngine() == "nodal":
            return self.recalcNodal(background=True)
        return self.simulate()

    def _finishNodal(self, result, message, started, reason):
        from energysystemmodels.results import SolveStatus
        message = message or ""
        duration = time.perf_counter() - started
        if result is None:
            status, converged, physical_ok, residual = "failed", False, None, None
            iterations, warnings = 0, ()
        else:
            diagnostics = dict(dict(result.state).get("diagnostics", {}))
            # Statut MESURE (invariant n.3) : celui que rend le solveur.
            converged = result.status is SolveStatus.CONVERGED
            status = "converged" if converged else "failed"
            physical_ok = self._physicalConsistency(diagnostics)
            residual = result.residual_norm
            iterations = int(result.iterations or 0)
            warnings = tuple(diagnostics.get("warnings", ()))
            message = result.message or ""
            if warnings:
                message += "\n" + "\n".join("⚠ " + w for w in warnings)
            if converged:
                self._applyBackendResult(result)
                # Noeuds d'ETUDE du reseau resolu (TAValveOptim) : sans port,
                # ils lisent la scene ; evalues une fois le resultat applique.
                for node in list(self.scene.nodes):
                    if getattr(node, "NODAL_OBSERVER_EVAL", False):
                        node.markDirty()
                        node.markInvalid(False)
                        node.eval()
                self._refreshSignalDisplays()
        if not converged:
            self._markNodalFailure(message)
        analyse = self._analyzeScene("nodal")
        message = self._withAnalysis(message, analyse)
        runtime_logger.info(
            "calculation_finished generation=%d engine=nodal status=%s "
            "converged=%s physical_ok=%s duration_s=%.3f",
            self._calc_generation, status, converged, physical_ok, duration,
        )
        self._publishFinished(iterations, converged, {
            "state": "finished",
            "generation": self._calc_generation,
            "engine": "nodal",
            "status": status,
            "iterations": iterations,
            "duration_s": duration,
            "converged": converged,
            "physical_ok": physical_ok,
            "residual": residual,
            "boundary_pressure_residual": None,
            "warnings": warnings,
            "message": ("%s\n%s" % (reason, message)).strip() if reason else message,
            "analysis": tuple(analyse["messages"]),
        })
        return result

    def _refreshSignalDisplays(self):
        """Réévalue les AFFICHEURS de signal (op 920 et 921) une fois le résultat nodal appliqué.

        Le moteur historique rafraîchit les cibles des liens de signal à la fin de `recalcAll` ; le
        solveur nodal ne le faisait pas : dans un réseau hydraulique, l'afficheur restait à « — »
        (constat du 24/12/2026 sur « Pompe et vanne d'équilibrage »). Seuls les afficheurs sont
        réévalués : ils sont terminaux et ne changent aucune valeur d'équipement."""
        from PyqtSimulator.nodes.signal_display import CalcNode_SignalDisplay
        from PyqtSimulator.nodes.signal_bus import _links, _resolve_node_ref
        for link in _links(self.scene):                 # liens rouverts : identifiants -> nœuds
            for bout in ("src", "tgt"):
                node = _resolve_node_ref(self.scene, link.get(bout))
                if node is not None:
                    link[bout] = node
        for node in list(self.scene.nodes):
            if isinstance(node, CalcNode_SignalDisplay):
                try:
                    node.markDirty()
                    node.markInvalid(False)
                    node.eval()
                except Exception:
                    pass

    def _markNodalFailure(self, message):
        """Echec du solveur nodal : aucun resultat n'est applique, donc AUCUN
        noeud de flux ne doit sembler calcule (2026-11-09).

        Avant, chaque noeud gardait sa valeur anterieure -- souvent celle de
        son constructeur (source a 1 000 kg/h et 15 °C) -- que le tableau des
        courants affichait comme un resultat, tandis que l'infobulle des
        noeuds aval disait « Connect all inputs » sur une scene connectee.
        """
        detail = " ".join((message or "").split())[:300]
        tip = "Solveur nodal non convergé : aucun résultat appliqué.\n%s" % detail
        for node in self.scene.nodes:
            sockets = list(getattr(node, "inputs", []) or []) + list(
                getattr(node, "outputs", []) or [])
            if not any(getattr(s, "socket_type", None) not in (5, 7) for s in sockets):
                continue                       # note de texte, noeud de signal ou de chaleur
            try:
                node.markInvalid(True)
                node.grNode.setToolTip(tip.strip())
                if getattr(node, "NODAL_SIGNAL_OUTPUTS", False):
                    # grandeurs emises : plus de mesure -> None, pas l'ancienne
                    node._nodal_signal_values = None
            except Exception:
                pass

    def _measuredPassStatus(self, signature_avant):
        """Statut d'une passe UNIQUE, deduit de ce qui a ete reellement mesure.

        Rend `(status, converged, criterion, message)` ou `converged` vaut
        `None` quand rien ne permet de conclure -- jamais `True` par defaut.
        """
        invalides = [
            node for node in self.scene.nodes
            if self._nodeIsInvalid(node)
        ]
        if invalides:
            message = ("%d nœud(s) rest%s invalide(s) apres la passe."
                       % (len(invalides), "e" if len(invalides) == 1 else "ent"))
            raisons = getattr(self.scene, "_nodal_refusal_by_node", {}) or {}
            refus = sorted({raisons[n.id] for n in invalides
                            if getattr(n, "NODAL_ONLY", False) and raisons.get(n.id)})
            if refus:
                message += ("\nNœud(s) calculé(s) par le solveur nodal seulement, "
                            "qui refuse la scène : " + " ; ".join(refus))
            # La raison de chaque nœud n'était lisible qu'au survol (VB52).
            causes = []
            for n in invalides:
                try:
                    raison = str(n.grNode.toolTip() or "").strip().split("\n")[0]
                except Exception:
                    raison = ""
                if raison and raison not in causes:
                    titre = str(getattr(n, "op_title", "") or "")
                    causes.append(raison if raison.startswith(titre)
                                  else "%s : %s" % (titre, raison))
            causes = list(dict.fromkeys(causes))
            if causes:
                message += "".join("\n• " + c for c in causes[:3])
                if len(causes) > 3:
                    message += "\n• … et %d autre(s)" % (len(causes) - 3)
            return ("failed", False, "invalid_nodes", message)
        recyclage = getattr(self, "_recycle_report", None)
        if recyclage is not None:
            # Boucles fermees : le statut est celui du residu de coupure MESURE.
            return (
                "converged" if recyclage["converged"] else "failed",
                recyclage["converged"],
                "recycle_tear_residual",
                recyclage["message"],
            )
        if self._sceneSignature() == signature_avant:
            return (
                "converged",
                True,
                "scene_signature_fixed_point",
                "Point fixe constate : la passe reproduit les memes valeurs.",
            )
        return (
            "unknown",
            None,
            None,
            "Convergence non mesuree : passe unique, aucun critere de point "
            "fixe n'a pu etre evalue.",
        )

    @staticmethod
    def _physicalConsistency(diagnostics):
        """Coherence physique du resultat : `True`, `False`, ou `None`.

        `None` quand le solveur n'a produit AUCUN diagnostic : la coherence
        n'a alors pas ete verifiee, et l'affirmer serait un statut non mesure
        (invariant n.3 de CLAUDE.md). Les trois solveurs de `BACKEND_SOLVERS`
        en produisent un aujourd'hui -- `test/PyqtSimulator/
        test_statut_convergence_mesure.py` le mesure -- mais le defaut ne doit
        pas etre optimiste pour autant.
        """
        if not isinstance(diagnostics, dict):
            return None
        valeur = diagnostics.get("physically_consistent")
        return None if valeur is None else bool(valeur)

    @staticmethod
    def _nodeIsInvalid(node):
        try:
            return bool(node.isInvalid())
        except Exception:
            return False

    def cancelCalculation(self):
        """Cancel the active generation and discard every partial result."""
        if not self._calc_running and not self._calc_timer.isActive():
            return False
        self._calc_generation += 1
        self._calc_cancel_requested = True
        self._calc_timer.stop()
        future = self._backend_future
        self._backend_future = None
        if future is not None:
            receiver = getattr(future, "progress_receiver", None)
            if receiver is not None:
                try:
                    receiver.close()
                except OSError:
                    pass
            future.cancel()
        if self._backend is not None:
            # Future.cancel() cannot stop an already-running process. Terminate
            # the isolated worker and create a fresh backend on the next run.
            self._backend.terminate()
            self._backend = None
        self.scene._iterative_children_evaluation = False
        self._calc_running = False
        self._calc_order = []
        self._calc_index = 0
        duration = (
            time.perf_counter() - self._calc_started_at
            if self._calc_started_at is not None else 0.0
        )
        runtime_logger.info(
            "calculation_cancelled generation=%d duration_s=%.3f",
            self._calc_generation - 1,
            duration,
        )
        self.calculationStateChanged.emit({
            "state": "cancelled",
            "generation": self._calc_generation - 1,
            "duration_s": duration,
            "message": "Calcul arrêté par l'utilisateur",
        })
        return True

    def requestAsyncRecalc(self, delay_ms=120):
        """Debounce successive edits and schedule only the newest graph state."""
        if not self._async_enabled:
            return
        self._calc_cancel_requested = False
        self._calc_generation += 1
        for node in list(self.scene.nodes):
            try:
                node.markDirty()
                node.markInvalid(False)
            except Exception:
                pass
        if self._calc_running:
            # The active slice notices the generation change, stops itself and
            # immediately starts the newest requested generation.
            return
        self._calc_timer.start(max(0, int(delay_ms)))

    def _topologicalEvalOrder(self):
        nodes = list(self.scene.nodes)
        children = {node: [] for node in nodes}
        indegree = {node: 0 for node in nodes}
        for node in nodes:
            seen = set()
            for child in node.getChildrenNodes():
                if child not in indegree or child in seen:
                    continue
                seen.add(child)
                children[node].append(child)
                indegree[child] += 1
        ready = [node for node in nodes if indegree[node] == 0]
        order = []
        while ready:
            node = ready.pop(0)
            order.append(node)
            for child in children[node]:
                indegree[child] -= 1
                if indegree[child] == 0:
                    ready.append(child)
        # Cyclic/control graphs keep their stable scene order as a safe fallback.
        order.extend(node for node in nodes if node not in order)
        return order

    def _beginAsyncRecalc(self):
        self._calc_cancel_requested = False
        generation = self._calc_generation
        self._calc_started_at = time.perf_counter()
        if self._submitBackendCalculation(generation):
            return
        self._calc_running = True
        self._calc_order = self._topologicalEvalOrder()
        self._calc_index = 0
        self._calc_pass = 1
        self._calc_previous_signature = None
        self.scene._iterative_children_evaluation = True
        self.calculationStarted.emit(len(self._calc_order))
        self.calculationStateChanged.emit({
            "state": "running",
            "generation": generation,
            "engine": "legacy_sliced",
            "nodes": len(self._calc_order),
        })
        runtime_logger.info(
            "calculation_started generation=%d engine=legacy_sliced nodes=%d",
            generation,
            len(self._calc_order),
        )
        QTimer.singleShot(0, lambda: self._processAsyncSlice(generation))

    @staticmethod
    def _normalizeSolverKind(kind):
        kind = str(kind or "steady").strip().lower()
        return kind if kind in BACKEND_SOLVERS else "steady"

    def setBackendSolver(self, kind):
        """Change le solveur du backend isole (voir BACKEND_SOLVERS) ; le
        backend en cours est libere pour etre recree avec le nouveau solveur."""
        kind = self._normalizeSolverKind(kind)
        if kind != self.backend_solver_kind:
            self.backend_solver_kind = kind
            if self._backend is not None:
                try:
                    self._backend.shutdown(wait=False)
                except Exception:
                    pass
            self._backend = None
            self._backend_previous_state = {}
        return self.backend_solver_kind

    def _makeBackendSolver(self):
        kind = self.backend_solver_kind
        if kind == "nodal":
            return NodalNetworkSolver()
        if kind == "sequential":
            return KernelSequentialSolver(default_hydraulic_registry())
        return HydraulicSteadyStateSolver(default_hydraulic_registry())

    @staticmethod
    def _nodalSupportedOpCodes():
        """Op_codes que le solveur NODAL sait traduire, deduits de ses propres
        tables (crash-test 2026-09-24 : la liste figee ci-dessous ignorait le
        regulateur de dp, le serpentin, les singularites et la robinetterie
        que le solveur nodal traduit pourtant)."""
        from energysystemmodels.adapters.legacy_pyqt import LEGACY_OPCODE_TYPES
        from energysystemmodels.adapters import nodal_network as nn
        known = set(nn.TWO_PORT_TYPES) | set(nn.NODE_TYPES) | set(nn.STANDALONE_TYPES)
        return {op for op, t in LEGACY_OPCODE_TYPES.items()
                if t in known or t.startswith("instrument.")}

    def _backendEligibility(self):
        supported = {10, 30, 260, 520, 530, 540, 550, 560, 570, 580, 590, 670,
                     943, 944}
        if self.backend_solver_kind == "nodal":
            supported = self._nodalSupportedOpCodes()
        nodes = list(self.scene.nodes)
        if len(nodes) < self._backend_threshold:
            return False, {
                "reason": "scene_too_small",
                "node_count": len(nodes),
                "threshold": self._backend_threshold,
                "supported_op_codes": tuple(sorted(supported)),
            }
        unsupported = [
            {
                "id": getattr(node, "id", None),
                "op_code": getattr(node, "op_code", None),
                "title": getattr(node, "op_title", None),
            }
            for node in nodes
            if getattr(node, "op_code", None) not in supported
        ]
        if unsupported:
            return False, {
                "reason": "unsupported_nodes",
                "node_count": len(nodes),
                "threshold": self._backend_threshold,
                "unsupported_nodes": unsupported,
                "supported_op_codes": tuple(sorted(supported)),
            }
        return True, {
            "reason": "eligible",
            "node_count": len(nodes),
            "threshold": self._backend_threshold,
            "supported_op_codes": tuple(sorted(supported)),
        }

    def _submitBackendCalculation(self, generation):
        """Submit large supported graphs without doing numerical work in Qt."""
        eligible, eligibility = self._backendEligibility()
        if not eligible:
            runtime_logger.info(
                "backend_skipped generation=%d reason=%s node_count=%d threshold=%d unsupported_nodes=%r",
                generation,
                eligibility.get("reason"),
                eligibility.get("node_count"),
                eligibility.get("threshold"),
                eligibility.get("unsupported_nodes"),
            )
            return False
        try:
            snapshot = self.scene.serialize()
            legacy_scene = legacy_scene_to_model(snapshot)
            model = legacy_scene.model
            if self._backend is None:
                solver = self._makeBackendSolver()
                self._backend = ProcessBackend(solver, max_workers=1)
            self._calc_running = True
            self.calculationStarted.emit(len(model.components))
            for node in list(self.scene.nodes):
                if (
                    getattr(node, "op_code", None) == 670
                    and hasattr(node, "show_result")
                ):
                    node.show_result("display", "…")
            self.calculationStateChanged.emit({
                "state": "running",
                "generation": generation,
                "engine": "process_backend",
                "nodes": len(model.components),
            })
            runtime_logger.info(
                "backend_submit generation=%d node_count=%d threshold=%d solver=%s",
                generation,
                len(model.components),
                self._backend_threshold,
                self.backend_solver_kind,
            )
            request = SolveRequest.create(
                model,
                generation=generation,
                options={
                    "max_iterations": self._calc_max_passes,
                    "tolerance": 1e-7,
                    "relaxation": 0.7,
                    "order_constraints": [
                        {
                            "before": item.before_component,
                            "after": item.after_component,
                            "reason": item.reason,
                        }
                        for item in legacy_scene.order_constraints
                    ],
                },
                previous_state=self._backend_previous_state,
            )
            self._backend_future = self._backend.submit_with_progress(request)
            runtime_logger.info(
                "calculation_started generation=%d engine=process_backend nodes=%d",
                generation,
                len(model.components),
            )
            QTimer.singleShot(10, lambda: self._pollBackendCalculation(generation))
            return True
        except Exception:
            dumpException()
            self._calc_running = False
            return False

    def _pollBackendCalculation(self, generation):
        future = self._backend_future
        if future is None:
            return
        self._drainBackendProgress(generation, future)
        if generation != self._calc_generation:
            future.cancel()
            self._backend_future = None
            self._calc_running = False
            self._calc_timer.start(0)
            return
        if not future.done():
            QTimer.singleShot(15, lambda: self._pollBackendCalculation(generation))
            return
        self._drainBackendProgress(generation, future)
        self._backend_future = None
        try:
            result = future.result()
            if result.generation != self._calc_generation:
                self._calc_running = False
                self._calc_timer.start(0)
                return
            if not result.converged:
                self.calculationStateChanged.emit({
                    "state": "fallback",
                    "generation": generation,
                    "engine": "legacy_sliced",
                    "message": result.message,
                })
                runtime_logger.warning(
                    "backend_not_converged generation=%d status=%s "
                    "iterations=%d residual=%r message=%r",
                    generation,
                    result.status.value,
                    result.iterations,
                    result.residual_norm,
                    result.message,
                )
                # Keep the isolated backend as the preferred path, but retain
                # the legacy sliced iteration for models that still need a
                # GUI-side initial guess or an unsupported convergence method.
                self._backend_previous_state = dict(result.state)
                self._calc_running = False
                self._processLegacyFallback(generation)
                return
            self._applyBackendResult(result)
            self._backend_previous_state = dict(result.state)
            self._calc_running = False
            diagnostics = dict(result.state).get("diagnostics", {})
            physical_ok = self._physicalConsistency(diagnostics)
            duration = (
                time.perf_counter() - self._calc_started_at
                if self._calc_started_at is not None else 0.0
            )
            runtime_logger.info(
                "calculation_finished generation=%d engine=process_backend "
                "status=%s iterations=%d duration_s=%.3f residual=%r "
                "physical_ok=%s boundary_pressure_residual_pa=%r",
                generation,
                result.status.value,
                result.iterations,
                duration,
                result.residual_norm,
                physical_ok,
                diagnostics.get("boundary_pressure_residual_max"),
            )
            self.calculationFinished.emit(
                result.iterations, result.converged and physical_ok
            )
            self.calculationStateChanged.emit({
                "state": "finished",
                "generation": generation,
                "engine": "process_backend",
                "status": result.status.value,
                "iterations": result.iterations,
                "duration_s": duration,
                "converged": result.converged,
                "physical_ok": physical_ok,
                "residual": result.residual_norm,
                "boundary_pressure_residual": diagnostics.get(
                    "boundary_pressure_residual_max"
                ),
                "message": result.message,
            })
        except Exception:
            runtime_logger.exception(
                "backend_failed generation=%d", generation
            )
            self.calculationStateChanged.emit({
                "state": "fallback",
                "generation": generation,
                "engine": "legacy_sliced",
                "message": "Backend en erreur, repli sur le moteur historique",
            })
            dumpException()
            if self._backend is not None:
                self._backend.shutdown(wait=False)
                self._backend = None
            self._calc_running = False
            # A backend failure does not remove the backwards-compatible path.
            self._processLegacyFallback(generation)

    def _drainBackendProgress(self, generation, future):
        receiver = getattr(future, "progress_receiver", None)
        if receiver is None:
            return
        events = []
        try:
            while receiver.poll():
                events.append(receiver.recv())
        except (EOFError, OSError):
            return
        if not events:
            return
        # Node progress is intentionally coalesced, but convergence samples
        # must never be discarded: they are less frequent and drive the
        # residual/tolerance display in the toolbar.
        selected = [
            event for event in events
            if event.get("phase") == "convergence"
        ]
        if events[-1].get("phase") != "convergence":
            selected.append(events[-1])
        for event in selected:
            details = dict(event)
            details.update({
                "state": (
                    "convergence"
                    if details.get("phase") == "convergence"
                    else "progress"
                ),
                "generation": generation,
                "engine": "process_backend",
            })
            self.calculationStateChanged.emit(details)

    def _processLegacyFallback(self, generation):
        if generation != self._calc_generation:
            self._calc_timer.start(0)
            return
        self._calc_order = self._topologicalEvalOrder()
        self._calc_index = 0
        self._calc_pass = 1
        self._calc_previous_signature = None
        self._calc_running = True
        self.scene._iterative_children_evaluation = True
        QTimer.singleShot(0, lambda: self._processAsyncSlice(generation))

    def _applyBackendResult(self, result):
        by_component = result.results_by_component()
        result_state = dict(result.state)
        port_states = result_state.get("port_states", {})
        diagnostics = result_state.get("diagnostics", {})
        for node in list(self.scene.nodes):
            component_id = str(node.id)
            outputs = []
            for index in range(len(getattr(node, "outputs", ()))):
                state = port_states.get("%s.output_%d" % (component_id, index))
                if state is not None:
                    outputs.append([
                        state["fluid"],
                        state["mass_flow"],
                        state["pressure"] / 1e5,
                        state["enthalpy"] / 1000.0,
                    ])
            if outputs:
                node.value = outputs[0] if len(outputs) == 1 else outputs
            component_result = by_component.get(component_id)
            if component_result is not None:
                values = component_result.value_dict()
                labels = getattr(
                    getattr(node, "content", None), "result_labels", {}
                )
                display = {}
                if "velocity" in values:
                    display["v"] = "%.4f" % (values["velocity"] or 0.0)
                if "reynolds" in values:
                    display["re"] = "%.0f" % (values["reynolds"] or 0.0)
                if "delta_p" in values:
                    # Perte de charge en Pa, comme tous les noeuds (2026-09-24).
                    display["dp"] = "%.2f" % abs(values["delta_p"] or 0.0)
                if "pressure_out" in values:
                    display["pout"] = "%.4f" % (
                        (values["pressure_out"] or 0.0) / 1e5
                    )
                    display["pref"] = display["pout"]
                if "hydraulic_power" in values:
                    display["q"] = "%.3f" % (
                        (values["hydraulic_power"] or 0.0) / 1000.0
                    )
                if values.get("shaft_power") is not None:
                    # Noeud Pompe : « q » est la puissance A L'ARBRE. Le
                    # solveur nodal y ecrivait la puissance hydraulique.
                    display["q"] = "%.3f" % (values["shaft_power"] / 1000.0)
                if "eta_basis" in values:
                    if values["eta_basis"] == "electrical":
                        display["q"] = "- (rendement du groupe : voir la puissance électrique)"
                    pe = values.get("electrical_power")
                    display["pelec"] = ("%.3f" % (pe / 1000.0) if pe is not None else
                                        "- (rendement moteur ou variateur non renseigné)")
                if "speed_ratio" in values:
                    display["vitesse"] = ("%.1f" % (100.0 * values["speed_ratio"])
                                          if values.get("variable_speed") else "-")
                if values.get("extrapolated") and "volume_flow_m3h" in values:
                    display["flowop"] = "%.3f (hors courbe, extrapolé)" % (
                        values["volume_flow_m3h"] or 0.0)
                if "head" in values:
                    display["hmt"] = "%.2f" % (values["head"] or 0.0)
                if "efficiency" in values:
                    # None = rendement non connu : « - », jamais un 0.000
                    # qui se lirait comme une mesure
                    display["eta"] = ("%.3f" % values["efficiency"]
                                      if values["efficiency"] is not None else "-")
                if "volume_flow_m3h" in values:
                    operating_flow = values["volume_flow_m3h"] or 0.0
                    if "flowop" not in display:
                        display["flowop"] = "%.3f" % operating_flow
                    node._backend_operating_flow_m3h = float(operating_flow)
                if "flow_straight" in values:
                    display["fst"] = "%.4f" % values["flow_straight"]
                if "ta_kv" in values:
                    # Vanne TA : debit du circuit et Kv du reglage, resolus.
                    display["kv"] = "%.3f" % values["ta_kv"]
                    display["q"] = "%.3f" % values["ta_flow_m3h"]
                    display["plage"] = "%g à %g tours" % (
                        values["ta_turns_min"], values["ta_turns_max"])
                    # Modele de la vanne a l'etat RESOLU : sans lui le dialogue
                    # n'offrait pas la case « courbe de réseau » en nodal.
                    expose = getattr(node, "expose_backend_model", None)
                    if expose is not None:
                        expose(values, port_states.get("%s.output_0" % component_id) or {})
                if getattr(node, "op_code", None) == 10:
                    # Source (2026-11-09) : T et P EFFECTIVES lues sur son port
                    # de sortie resolu. Elle affichait ses valeurs de
                    # construction (15 °C, 1,013 bar) sur toute scene nodale,
                    # meme reglee a 7 °C et 2,5 bar.
                    st = port_states.get("%s.output_0" % component_id) or {}
                    if st.get("temperature") is not None:
                        display["t_eff"] = "%.3f" % (st["temperature"] - 273.15)
                    if st.get("pressure") is not None:
                        display["p_eff"] = "%.3f" % (st["pressure"] / 1e5)
                # Equipements d'EPANET (2026-11-09) : debit, pression d'entree,
                # regime de la vanne de consigne -- MESURES par le solveur.
                if "flow_m3h" in values:
                    display["qv"] = "%.4f" % values["flow_m3h"]
                if "pressure_in" in values and "flow_m3h" in values:
                    display["pin"] = "%.4f" % ((values["pressure_in"] or 0.0) / 1e5)
                if values.get("closed"):
                    display["mode"] = "fermée (débit inverse)"
                elif values.get("regulating") is True:
                    display["mode"] = "régule (consigne tenue)"
                elif values.get("regulating") is False:
                    display["mode"] = "grand ouvert (consigne hors d'atteinte)"
                if "tap_flows_m3h" in values:            # distributeur / collecteur
                    display["qtaps"] = " / ".join(
                        "%.2f" % q for q in values["tap_flows_m3h"])
                    display["qtot"] = "%.2f" % sum(values["tap_flows_m3h"])
                    display["ptaps"] = " / ".join(
                        "%.4f" % (p / 1e5) for p in values["tap_pressures"])
                    display["p"] = "%.5f" % ((values.get("pressure") or 0.0) / 1e5)
                    display["vcol"] = "%.3f" % (values.get("velocity_header") or 0.0)
                    display["dpcol"] = "%.1f" % (values.get("pressure_spread") or 0.0)
                    mal = values.get("maldistribution")
                    display["maldis"] = "-" if mal is None else "%.1f" % (100.0 * mal)
                    display["note"] = (
                        "partage au raccord NON calculé (alimentation en milieu)"
                        if values.get("feed_split_unmodelled") else "-")
                    temps = values.get("tap_temperatures") or []
                    display["ttaps"] = " / ".join(
                        "-" if t is None else "%.2f" % (t - 273.15) for t in temps) or "-"
                    t_main = values.get("temperature")
                    display["t"] = "-" if t_main is None else "%.2f" % (t_main - 273.15)
                if "heat_power" in values:               # charge thermique
                    q_th = values.get("heat_power")
                    display["qth"] = "-" if q_th is None else "%.3f" % (q_th / 1000.0)
                    for cle, nom in (("tin", "temperature_in"), ("tout", "temperature_out")):
                        t_k = values.get(nom)
                        display[cle] = "-" if t_k is None else "%.2f" % (t_k - 273.15)
                    expose = getattr(node, "expose_backend_model", None)
                    if expose is not None:       # grandeurs emises par signal
                        expose(values, port_states.get("%s.output_0" % component_id) or {})
                if "net_inflow_m3h" in values:           # bache a niveau variable
                    display["qnet"] = "%.4f" % values["net_inflow_m3h"]
                    display["p"] = "%.5f" % ((values.get("pressure") or 0.0) / 1e5)
                if (
                    getattr(node, "op_code", None) == 670
                    and "measurement_value" in values
                ):
                    try:
                        decimals = max(
                            0,
                            min(
                                12,
                                int(round(float(
                                    node.get_param_text("decimals", 1)
                                ))),
                            ),
                        )
                    except (TypeError, ValueError):
                        decimals = 1
                    measured = float(values["measurement_value"])
                    formatted = ("%%.%df" % decimals) % measured
                    unit = str(values.get("measurement_unit") or "")
                    display.update({
                        "display": ("%s %s" % (formatted, unit)).strip(),
                        "measurement": formatted,
                        "unit": unit,
                        "temperature": "%.3f" % (
                            values.get("temperature") or 0.0
                        ),
                        "pressure": "%.5f" % (
                            values.get("pressure_bar") or 0.0
                        ),
                        "mass_flow": "%.6f" % (
                            values.get("mass_flow") or 0.0
                        ),
                        "volume_flow": "%.6f" % (
                            values.get("volume_flow") or 0.0
                        ),
                        "normal_flow": "%.6f" % (
                            values.get("normal_flow") or 0.0
                        ),
                        "humidity": (
                            "-"
                            if values.get("humidity") is None
                            else "%.3f" % values["humidity"]
                        ),
                    })
                    node.value = measured
                # 2026-09 : certains noeuds (pompe, capteurs compacts) n'exposent
                # pas `content.result_labels` : on accepte aussi les cles de RESULTS.
                result_keys = {k for k, *_ in getattr(node, "RESULTS", [])}
                for key, text in display.items():
                    if (key in labels or key in result_keys) and hasattr(node, "show_result"):
                        node.show_result(key, text)
                node.markInvalid(not component_result.valid)
                node.markDirty(False)
                node.grNode.setToolTip(component_result.message or "")
                if (
                    getattr(node, "op_code", None) == 30
                    # `is False` et non `not ...` : une coherence NON VERIFIEE
                    # (`None`) n'est pas une incoherence constatee.
                    and self._physicalConsistency(diagnostics) is False
                ):
                    node.markInvalid(True)
                    node.grNode.setToolTip(result.message)
        # VB86 (11/12/2026) : grandeurs que le solveur nodal ne publie pas
        # (NPSH disponible, puissance a l'arbre d'une pompe a debit impose,
        # limite d'engorgement d'une vanne) -- le noeud les calcule LUI-MEME
        # sur l'etat d'entree RESOLU, par le meme modele que le moteur
        # historique. Rien n'est affiche si le composant n'est pas valide.
        for node in list(self.scene.nodes):
            complete = getattr(node, "complete_backend_display", None)
            component_result = by_component.get(str(node.id))
            if complete is None or component_result is None or not component_result.valid:
                continue
            inlet = self._resolvedInlet(node)
            if inlet is None:
                continue
            try:
                extra = complete(inlet, component_result.value_dict()) or {}
            except Exception:
                dumpException()
                extra = {}
            for key, text in extra.items():
                node.show_result(key, text)
        # Noeuds a grandeurs EMISES par le solveur nodal (charge thermique) :
        # les afficheurs et recepteurs relies relisent la valeur mesuree.
        from PyqtSimulator.nodes.signal_bus import recompute_signal_targets
        for node in list(self.scene.nodes):
            if getattr(node, "NODAL_SIGNAL_OUTPUTS", False):
                recompute_signal_targets(node)

    @staticmethod
    def _resolvedInlet(node):
        """Etat [fluide, debit, P bar, h kJ/kg] arrivant sur l'entree 0 d'un
        noeud, lu sur la sortie resolue du noeud amont ; None sans amont."""
        try:
            amont, index = node.getInputWithSocketIndex(0)
        except Exception:
            return None
        if amont is None:
            return None
        valeur = getattr(amont, "value", None)
        if isinstance(valeur, (list, tuple)) and valeur and isinstance(valeur[0], (list, tuple)):
            valeur = valeur[index] if index is not None and index < len(valeur) else None
        return valeur

    @staticmethod
    def _stableValue(value, decimales=9):
        if isinstance(value, float):
            return round(value, decimales)
        if isinstance(value, (list, tuple)):
            return tuple(CalculatorSubWindow._stableValue(v, decimales) for v in value)
        if isinstance(value, dict):
            return tuple(sorted((k, CalculatorSubWindow._stableValue(v, decimales))
                                for k, v in value.items()))
        if isinstance(value, PortElectrique):
            # chaque évaluation publie une COPIE : comparer les grandeurs, pas
            # l'objet (10/12/2026 : l'exemple PV + batterie ne convergeait jamais)
            return ("PortElectrique", round(value.S_kVA, 9), round(value.U_V, 9),
                    round(value.P_kW, 9), round(value.Q_kvar, 9),
                    value.amont, value.aval)
        return value

    @staticmethod
    def _signatureForNodes(nodes):
        # `SIGNATURE_DECIMALS` (capteurs : 6) : une mesure DÉDUITE du courant amont, par inversion
        # T(P, h), bouge encore au 9e chiffre quand le courant est déjà stable à 1e-9 ; comparée
        # aussi finement que lui, elle coûtait une passe du budget (24/12/2026, voir sensor.py).
        return tuple((node.id, CalculatorSubWindow._stableValue(
            getattr(node, "value", None), getattr(node, "SIGNATURE_DECIMALS", 9)
        ), bool(node.isInvalid())) for node in list(nodes))

    def _sceneSignature(self):
        return self._signatureForNodes(self.scene.nodes)

    def _processAsyncSlice(self, generation):
        if generation != self._calc_generation:
            self.scene._iterative_children_evaluation = False
            self._calc_running = False
            if not self._calc_cancel_requested:
                self._calc_timer.start(0)
            return

        timer = QElapsedTimer()
        timer.start()
        while self._calc_index < len(self._calc_order) and timer.elapsed() < 8:
            node = self._calc_order[self._calc_index]
            self._calc_index += 1
            try:
                node.eval()
            except Exception:
                dumpException()

        if self._calc_index < len(self._calc_order):
            QTimer.singleShot(0, lambda: self._processAsyncSlice(generation))
            return

        signature = self._sceneSignature()
        converged = signature == self._calc_previous_signature
        if not converged and self._calc_pass < self._calc_max_passes:
            self._calc_previous_signature = signature
            self._calc_pass += 1
            self._calc_index = 0
            for node in self._calc_order:
                node.markDirty()
                node.markInvalid(False)
            QTimer.singleShot(0, lambda: self._processAsyncSlice(generation))
            return

        self.scene._iterative_children_evaluation = False
        self._calc_running = False
        duration = (
            time.perf_counter() - self._calc_started_at
            if self._calc_started_at is not None else 0.0
        )
        runtime_logger.info(
            "calculation_finished generation=%d engine=legacy_sliced "
            "iterations=%d converged=%s duration_s=%.3f",
            generation,
            self._calc_pass,
            converged,
            duration,
        )
        self.calculationFinished.emit(self._calc_pass, converged)
        self.calculationStateChanged.emit({
            "state": "finished",
            "generation": generation,
            "engine": "legacy_sliced",
            "status": "converged" if converged else "not_converged",
            # Critere REEL de ce chemin : la signature de scene (valeurs et
            # validite de chaque nœud) reproduite d'une passe a l'autre.
            "criterion": "scene_signature_fixed_point",
            "iterations": self._calc_pass,
            "duration_s": duration,
            "converged": converged,
            "physical_ok": None,  # meme raison que `recalcAll`
            "residual": None,
            "boundary_pressure_residual": None,
            "message": "",
        })

    def onHistoryRestored(self):
        self.doEvalOutputs()

    #: Au-dela de ce nombre de noeuds, une scene s'ouvre sans calcul initial
    #: (surcharge : variable d'environnement ESM_OPEN_SIMULATE_MAX_NODES).
    #: 0 par defaut depuis le 16/11/2026 (consigne de Zoheir) : AUCUNE scene
    #: n'est calculee a l'ouverture, le calcul est toujours relance par
    #: l'utilisateur (« Simuler »), comme dans ProSim Plus.
    OPEN_SIMULATE_MAX_NODES = 0

    def openSimulateMaxNodes(self):
        try:
            return int(os.environ.get("ESM_OPEN_SIMULATE_MAX_NODES", self.OPEN_SIMULATE_MAX_NODES))
        except ValueError:
            return self.OPEN_SIMULATE_MAX_NODES

    def fileLoad(self, filename):
        self._async_enabled = False
        loaded = False
        self._backend_previous_state = {}
        try:
            loaded = bool(super().fileLoad(filename))
            return loaded
        finally:
            self._async_enabled = True
            n_nodes = len(getattr(self.scene, "nodes", []) or [])
            if loaded and n_nodes > self.openSimulateMaxNodes():
                # Ouverture SANS calcul (16/11/2026, consigne de Zoheir), comme
                # dans ProSim Plus : le calcul se relance a la demande. Le calcul
                # initial, synchrone dans le fil de l'interface, figeait la
                # fenetre plus d'une minute sur une scene de 2 736 noeuds
                # (Windows la declarait « ne repond pas »). Aucun statut de
                # convergence n'est affiche : rien n'a ete mesure (invariant 3).
                self.openDeferredMessage = (
                    "Scène ouverte (%d nœuds) sans calcul : cliquer sur « Simuler »." % n_nodes)
                self.calculationStateChanged.emit({
                    "state": "deferred", "nodes": n_nodes, "message": self.openDeferredMessage,
                })
            elif loaded:
                # Calcul initial a l'OUVERTURE (2026-09-24) : une scene que le
                # solveur nodal traduit entierement (scene hydraulique) est
                # calculee par lui -- le moteur historique ne terminait pas en
                # 600 s sur les quatre exemples hydrauliques a pompe
                # (test_examples_load, SCENES_TROP_LENTES) et donnait des points
                # de fonctionnement faux sur trois d'entre eux. Toute autre
                # scene garde le chemin historique. Meme regle que le bouton
                # « Simuler » : cf. `simulate`.
                self.simulate()

    def _clearTimeHistory(self):
        """Retire l'historique d'une simulation temporelle precedente : il ne
        doit jamais s'afficher a cote des resultats d'un autre calcul."""
        for n in getattr(self.scene, "nodes", []) or []:
            frame = getattr(n, "df", None)
            if frame is not None and getattr(frame, "attrs", {}).get("time_history"):
                n.df = None

    def simulateTime(self, duration_s, dt_s, method="heun", progress=None, first_step=0):
        """Simulation TEMPORELLE de la scene (baches a niveau variable,
        pompes regulees sur niveau) -- `adapters.nodal_network.simulate_scene`.

        Une scene pilotee par une serie chronologique, ou que le traducteur
        hydraulique ne couvre pas, est simulee pas a pas par
        `simulation_pas_a_pas` (resultat : `ResultatPasAPas`).

        Synchrone. Les resultats sont rendus (SimulationResult) et affiches sur
        les noeuds Bache (niveau final, debit net, temps avant alarme) ; les
        parametres saisis (niveau initial...) ne sont PAS modifies.
        Statut mesure : `completed` de la simulation, evenements en message.
        """
        from energysystemmodels.adapters.nodal_network import simulate_scene

        self._clearTimeHistory()
        self._calc_generation += 1
        started = time.perf_counter()
        node_count = len(self.scene.nodes)
        self._calc_running = True
        self.calculationStarted.emit(node_count)
        self.calculationStateChanged.emit({
            "state": "running", "generation": self._calc_generation,
            "engine": "temporel", "nodes": node_count,
        })
        sim, tr, message = None, None, ""
        from PyqtSimulator import simulation_pas_a_pas as pas_a_pas
        try:
            if not pas_a_pas.series_reliees(self.scene):
                data = self._sceneData()
                model = legacy_scene_to_model(data).model
                try:
                    # liens de signal (regulateurs PID : capteur -> PID -> vanne)
                    sim, tr = simulate_scene(model, float(duration_s), float(dt_s), method,
                                             signal_links=data.get("signal_links") or ())
                except ValueError as exc:       # pas un reseau hydraulique avec bache ou PID
                    if not re.search("non traduit|aucune bache|aucune source", str(exc)):
                        raise
            if sim is None:
                sim = pas_a_pas.simuler(self, float(duration_s), float(dt_s), progress, first_step)
        except Exception as exc:
            message = "Simulation temporelle : %s" % exc
        finally:
            self._calc_running = False

        if sim is not None and tr is None:
            message = "\n".join("t = %.2f h : %s" % (t / 3600.0, e) for t, e in sim.events)
        elif sim is not None:
            nodes = {str(n.id): n for n in self.scene.nodes}
            for cid, node_name in tr.node_of.items():
                if node_name not in sim.levels or cid not in nodes:
                    continue
                n = nodes[cid]
                levels = sim.levels[node_name]
                n.show_result("level_end", "%.3f" % levels[-1])
                tank = tr.network.tanks[node_name]
                alarm = next((t for t, text in sim.events if node_name in text), None)
                n.show_result("autonomie", "%.2f" % (alarm / 3600.0) if alarm is not None
                              else "> %.2f" % (sim.times[-1] / 3600.0))
            # Historique horodate de chaque composant (Timestamp = t, une
            # colonne par instant) : onglet « Résultats » du noeud et son
            # export CSV. Efface au prochain calcul (_clearTimeHistory).
            for cid, frame in (getattr(sim, "component_history", None) or {}).items():
                if cid in nodes:
                    nodes[cid].df = frame
            # Regulateurs PID : derniere commande et ecart sur le PID (les
            # parametres saisis, dont l'ouverture de la vanne, ne changent pas).
            for lp in getattr(sim, "pid_loops", ()) or ():
                trace = lp.trace
                pid_node = nodes.get(lp.cid)
                if not trace["t"] or pid_node is None:
                    continue
                pid_node.show_result("u", "%.4g" % trace["output"][-1])
                pid_node.show_result("delta", "%.4g" % (trace["setpoint"][-1]
                                                       - trace["measurement"][-1]))
                # Le capteur de la boucle affiche la mesure du regime FINAL
                # (sinon il garde celle du dernier calcul permanent, vanne a
                # son ouverture saisie -- source de confusion).
                sensor = nodes.get(lp.sensor_id)
                final = getattr(lp, "final_measurement", None)
                from energysystemmodels.adapters.nodal_network import (
                    _PID_MEASUREMENT_OF_TYPE)
                same_quantity = sensor is not None and _PID_MEASUREMENT_OF_TYPE.get(
                    sensor.choice("measurement", "")) == lp.sensor_attr
                if same_quantity and final is not None:
                    unit = sensor.get_result_text("unit") or ""
                    sensor.show_result("measurement", "%.3f" % final)
                    sensor.show_result("display", ("%.3f %s" % (final, unit)).strip())
            message = "\n".join("t = %.2f h : %s" % (t / 3600.0, e) for t, e in sim.events)
        completed = bool(sim is not None and sim.completed)
        self.calculationFinished.emit(sim.steps if sim else 0, completed)
        self.calculationStateChanged.emit({
            "state": "finished", "generation": self._calc_generation,
            "engine": "temporel",
            "status": "converged" if completed else "failed",
            "iterations": sim.steps if sim else 0,
            "duration_s": time.perf_counter() - started,
            "converged": completed,
            # coherence du DERNIER regime resolu, mesuree par ses diagnostics
            "physical_ok": None,
            "residual": None, "boundary_pressure_residual": None,
            "message": message or "Simulation temporelle terminée.",
        })
        self._last_time_simulation = (sim, tr)
        if self.onglets is not None:
            self.onglets.garder_temporel()
        return sim

    def simulateWaterHammer(self, valve_title, T_close, wave_speed, duration_s,
                            lump_shorter_than=20.0):
        """Coup de belier : fermeture de la vanne `valve_title` en `T_close` s
        -- `adapters.nodal_network.simulate_water_hammer` (methode des
        caracteristiques, validee contre Frelin BM 4 176). Synchrone. Statut
        mesure : `completed` du calcul (arret sur cavitation). Rend le dict de
        resultats, ou None si la scene ne s'y prete pas (message d'etat)."""
        from energysystemmodels.adapters.nodal_network import simulate_water_hammer

        self._calc_generation += 1
        started = time.perf_counter()
        self._calc_running = True
        self.calculationStarted.emit(len(self.scene.nodes))
        self.calculationStateChanged.emit({
            "state": "running", "generation": self._calc_generation,
            "engine": "belier", "nodes": len(self.scene.nodes),
        })
        out, message = None, ""
        try:
            model = legacy_scene_to_model(self._sceneData()).model
            out = simulate_water_hammer(model, valve_title, T_close, wave_speed,
                                        duration_s, lump_shorter_than=lump_shorter_than)
        except Exception as exc:
            message = "Coup de bélier : %s" % exc
        finally:
            self._calc_running = False
        completed = bool(out is not None and out["result"].completed)
        if out is not None:
            message = "\n".join("t = %.3f s : %s" % (t, e) for t, e in out["events"])
        self.calculationFinished.emit(len(out["result"].times) if out else 0, completed)
        self.calculationStateChanged.emit({
            "state": "finished", "generation": self._calc_generation,
            "engine": "belier",
            "status": "converged" if completed else "failed",
            "iterations": len(out["result"].times) - 1 if out else 0,
            "duration_s": time.perf_counter() - started,
            "converged": completed, "physical_ok": None,
            "residual": None, "boundary_pressure_residual": None,
            "message": message or "Coup de bélier calculé.",
        })
        self._last_water_hammer = out
        if self.onglets is not None:
            self.onglets.garder_belier(out)
        return out

    def _recalcAfterEdit(self):
        """Recalcul declenche par une modification de parametre : meme regle
        qu'a l'ouverture (fileLoad). Une scene que le solveur nodal traduit
        entierement est recalculee par lui, les autres par le moteur
        historique. Avant le 2026-09-24, toute modification passait par le
        moteur historique, qui gelait l'IHM sur l'usine maillee.

        Depuis le 2026-11-09 : exactement la regle de « Simuler » (y compris
        le decoupage d'une scene mixte en sous-graphes).

        Depuis le 2026-11-16 (consigne de Zoheir) : PAR DEFAUT, une
        modification de parametre ne lance PLUS de calcul, comme dans ProSim
        Plus. Chaque frappe dans un champ (« 1 », « 1. », « 1.5 ») relancait
        une simulation SYNCHRONE complete sur un etat de saisie intermediaire ;
        sur une grande scene, l'interface se figeait et l'application finissait
        par se fermer. Les noeuds sont marques « a recalculer » et la barre
        d'etat invite a cliquer sur « Simuler ». Aucun statut de convergence
        n'est affiche : rien n'a ete mesure (invariant n.3).
        `ESM_AUTO_RECALC_ON_EDIT=1` retablit le recalcul a chaque modification."""
        if self.autoRecalcOnEdit():
            return self.simulate()
        self.editDeferredMessage = (
            "Paramètres modifiés : résultats non recalculés, cliquer sur « Simuler ».")
        self.calculationStateChanged.emit({
            "state": "deferred", "nodes": len(getattr(self.scene, "nodes", []) or []),
            "message": self.editDeferredMessage,
        })
        return None

    #: Recalcul automatique a chaque modification de parametre (16/11/2026 :
    #: desactive par defaut ; le calcul se lance par « Simuler »).
    AUTO_RECALC_ON_EDIT = False

    def autoRecalcOnEdit(self):
        flag = os.environ.get("ESM_AUTO_RECALC_ON_EDIT")
        if flag is None:
            return bool(self.AUTO_RECALC_ON_EDIT)
        return flag.strip().lower() in ("1", "true", "yes", "oui")

    def _meshedHydraulicCoveredByNodal(self):
        """Vrai si la scene est un reseau hydraulique MAILLE (au moins une
        boucle dans le graphe fluide, capteurs et signaux exclus) que le
        solveur nodal traduit entierement."""
        try:
            model = legacy_scene_to_model(self._sceneData()).model
        except Exception:
            return False
        if meshes_count(model) == 0:
            return False
        return self._nodalCoversScene()

    def _nodalCoversScene(self):
        """Vrai si le solveur nodal traduit TOUTE la scene (aucun refus)."""
        return self._nodalCoversSnapshot(None)

    def _nodalCoversSnapshot(self, snapshot):
        """Vrai si le solveur nodal traduit tout l'instantane (None : la scene)."""
        return self.nodalRefusalReason(snapshot) is None

    def nodalRefusalReason(self, snapshot=None):
        """Pourquoi le solveur nodal ne traduit pas l'instantane (None : la
        scene) ; None s'il le traduit. Les identifiants de noeuds du message
        du traducteur sont remplaces par les TITRES affiches."""
        from energysystemmodels.adapters.nodal_network import build_network
        try:
            model = legacy_scene_to_model(self._sceneData(snapshot)).model
            if not any(c.type.startswith(("hydraulic.", "aeraulic."))
                       for c in model.components):
                return "aucun composant hydraulique ou aéraulique"
            build_network(model)
            return None
        except Exception as exc:
            return self._readableNodeIds(str(exc) or type(exc).__name__)

    def _readableNodeIds(self, text):
        """Remplace les identifiants internes de noeuds par « titre »."""
        import re
        titres = {str(n.id): n.title for n in self.scene.nodes}
        return re.sub(r"\b\d{6,}\b",
                      lambda m: "« %s »" % titres[m.group(0)]
                      if m.group(0) in titres else m.group(0), text)

    def initNewNodeActions(self):
        self.node_actions = {}
        keys = list(CALC_NODES.keys())
        keys.sort()
        for key in keys:
            node = CALC_NODES[key]
            self.node_actions[node.op_code] = QAction(
                QIcon(resolve_node_icon(node.icon)), node.op_title
            )
            self.node_actions[node.op_code].setData(node.op_code)

    def initNodesContextMenu(self):
        context_menu = QMenu(self)
        keys = list(CALC_NODES.keys())
        keys.sort()
        for key in keys:
            if key not in OPCODES_HORS_PALETTE:
                context_menu.addAction(self.node_actions[key])
        return context_menu

    def setTitle(self):
        self.setWindowTitle(self.getUserFriendlyFilename())

    def addCloseEventListener(self, callback):
        self._close_event_listeners.append(callback)

    def closeEvent(self, event):
        self.cancelCalculation()
        if self._backend is not None:
            self._backend.shutdown(wait=False)
            self._backend = None
        for callback in self._close_event_listeners: callback(self, event)

    def onDragEnter(self, event):
        if event.mimeData().hasFormat(LISTBOX_MIMETYPE):
            event.acceptProposedAction()
        else:
            # print(" ... denied drag enter event")
            event.setAccepted(False)

    def onDrop(self, event):
        if event.mimeData().hasFormat(LISTBOX_MIMETYPE):
            eventData = event.mimeData().data(LISTBOX_MIMETYPE)
            dataStream = QDataStream(eventData, QIODevice.ReadOnly)
            pixmap = QPixmap()
            dataStream >> pixmap
            op_code = dataStream.readInt()
            text = dataStream.readQString()

            mouse_position = event.pos()
            scene_position = self.scene.grScene.views()[0].mapToScene(mouse_position)

            if DEBUG: print("GOT DROP: [%d] '%s'" % (op_code, text), "mouse:", mouse_position, "scene:", scene_position)

            try:
                node = get_class_from_opcode(op_code)(self.scene)
                node.setPos(scene_position.x(), scene_position.y())
                self.scene.history.storeHistory("Created node %s" % node.__class__.__name__)
            except Exception as e: dumpException(e)


            event.setDropAction(Qt.MoveAction)
            event.accept()
        else:
            # print(" ... drop ignored, not requested format '%s'" % LISTBOX_MIMETYPE)
            event.ignore()


    def contextMenuEvent(self, event):
        try:
            item = self.scene.getItemAt(event.pos())
            if DEBUG_CONTEXT: print(item)

            if type(item) == QGraphicsProxyWidget:
                item = item.widget()

            if hasattr(item, 'node') or hasattr(item, 'socket'):
                self.handleNodeContextMenu(event)
            elif hasattr(item, 'edge'):
                # La configuration des edges se fait au double-clic (pas clic droit).
                return super().contextMenuEvent(event)
            #elif item is None:
            else:
                self.handleNewNodeContextMenu(event)

            return super().contextMenuEvent(event)
        except Exception as e: dumpException(e)

    def handleNodeContextMenu(self, event):
        if DEBUG_CONTEXT: print("CONTEXT: NODE")
        context_menu = QMenu(self)
        configAct = context_menu.addAction("Configuration / Résultats…")
        context_menu.addSeparator()
        rotateCWAct = context_menu.addAction("Rotation +90°")
        rotateCCWAct = context_menu.addAction("Rotation −90°")
        mirrorAct = context_menu.addAction("Effet miroir")
        action = context_menu.exec_(self.mapToGlobal(event.pos()))

        selected = None
        item = self.scene.getItemAt(event.pos())
        if type(item) == QGraphicsProxyWidget:
            item = item.widget()

        if hasattr(item, 'node'):
            selected = item.node
        if hasattr(item, 'socket'):
            selected = item.socket.node

        if DEBUG_CONTEXT: print("got item:", selected)
        # Acces au menu Configuration / Resultats (meme dialog que le double-clic).
        if selected is not None and action == configAct:
            try:
                if hasattr(selected, "openParametersDialog"):
                    selected.openParametersDialog()
                elif hasattr(selected, "onDoubleClicked"):
                    selected.onDoubleClicked(None)
            except Exception as e:
                dumpException(e)

        if selected is not None and action == mirrorAct and hasattr(selected, "toggle_mirror"):
            selected.toggle_mirror()
            try:
                self.scene.has_been_modified = True
            except Exception:
                pass

        rotation_action = None
        if action == rotateCWAct: rotation_action = ("by", 90)
        elif action == rotateCCWAct: rotation_action = ("by", -90)
        if selected is not None and rotation_action is not None and hasattr(selected, "set_rotation"):
            mode, value = rotation_action
            if mode == "by":
                selected.rotate_by(value)
            else:
                selected.set_rotation(value)
            try:
                self.scene.has_been_modified = True
            except Exception:
                pass


    def openEdgeConfigMenuForEdge(self, selected, global_pos):
        if selected is None:
            return

        context_menu = QMenu(self)
        bezierAct = context_menu.addAction("Bezier Edge")
        directAct = context_menu.addAction("Direct Edge")
        orthogonalAct = context_menu.addAction("Orthogonal 90° (Manhattan)")
        context_menu.addSeparator()
        colorAct = context_menu.addAction("Couleur du flux…")
        resetColorAct = context_menu.addAction("Réinitialiser couleur du flux")
        arrowAct = context_menu.addAction("Afficher la flèche de sens")
        arrowAct.setCheckable(True)
        signalConfigAct = None
        try:
            if bool(selected.grEdge._is_signal_edge()):
                signalConfigAct = context_menu.addAction("Configurer la liaison de signal…")
        except Exception:
            signalConfigAct = None

        # Tracé d'un lien de signal : horizontal d'abord (historique) ou vertical d'abord.
        # Le sous-menu n'existe que pour un lien de signal.
        routeHorizontalAct = routeVerticalAct = None
        if self.isSignalEdge(selected):
            routeMenu = context_menu.addMenu(self.SIGNAL_ROUTE_MENU)
            routeHorizontalAct = routeMenu.addAction(self.SIGNAL_ROUTE_LABELS[None])
            routeVerticalAct = routeMenu.addAction(self.SIGNAL_ROUTE_LABELS["vertical"])
            for act in (routeHorizontalAct, routeVerticalAct):
                act.setCheckable(True)
            vertical = getattr(selected, "signal_route", None) == "vertical"
            routeHorizontalAct.setChecked(not vertical)
            routeVerticalAct.setChecked(vertical)

        widthMenu = context_menu.addMenu("Épaisseur")
        widthThinAct = widthMenu.addAction("Fin (1.2 px)")
        widthNormalAct = widthMenu.addAction("Normal (2.0 px)")
        widthThickAct = widthMenu.addAction("Épais (3.0 px)")
        widthCustomAct = widthMenu.addAction("Personnalisé…")

        for act in (widthThinAct, widthNormalAct, widthThickAct):
            act.setCheckable(True)

        behaviorMenu = context_menu.addMenu("Comportement visuel")
        behaviorNormalAct = behaviorMenu.addAction("Normal")
        behaviorDashedAct = behaviorMenu.addAction("Pointillé")
        behaviorBoldAct = behaviorMenu.addAction("Épais")
        behaviorSubtleAct = behaviorMenu.addAction("Discret")

        for act in (behaviorNormalAct, behaviorDashedAct, behaviorBoldAct, behaviorSubtleAct):
            act.setCheckable(True)

        behavior_map = {
            "normal": behaviorNormalAct,
            "dashed": behaviorDashedAct,
            "bold": behaviorBoldAct,
            "subtle": behaviorSubtleAct,
        }

        arrowAct.setChecked(bool(getattr(selected, "show_arrow", False)))
        current_behavior = getattr(selected, "style_behavior", "normal")
        behavior_map.get(current_behavior, behaviorNormalAct).setChecked(True)

        line_width = float(getattr(selected, "line_width", 2.0) or 2.0)
        if line_width <= 1.4:
            widthThinAct.setChecked(True)
        elif line_width >= 2.6:
            widthThickAct.setChecked(True)
        else:
            widthNormalAct.setChecked(True)

        action = context_menu.exec_(global_pos)

        if action is None:
            return

        if signalConfigAct is not None and action == signalConfigAct:
            try:
                from PyqtSimulator.nodes.signal_dialog import configure_signal_edge
                configure_signal_edge(selected)
            except Exception as e:
                dumpException(e)
            return

        if routeHorizontalAct is not None and action in (routeHorizontalAct, routeVerticalAct):
            self.setEdgeSignalRoute(selected, "vertical" if action == routeVerticalAct else None)
            return

        if action == widthThinAct: selected.line_width = 1.2
        if action == widthNormalAct: selected.line_width = 2.0
        if action == widthThickAct: selected.line_width = 3.0
        if action == widthCustomAct:
            value, ok = QInputDialog.getDouble(
                self,
                "Épaisseur de la liaison",
                "Épaisseur (px) :",
                line_width,
                0.8,
                12.0,
                1,
            )
            if ok:
                selected.line_width = float(value)

        if selected and action == bezierAct: selected.edge_type = EDGE_TYPE_BEZIER
        if selected and action == directAct: selected.edge_type = EDGE_TYPE_DIRECT
        if selected and action == orthogonalAct: selected.edge_type = EDGE_TYPE_ORTHOGONAL
        if selected and action in (bezierAct, directAct, orthogonalAct):
            try:
                self.scene.history.storeHistory("Edge type changed", setModified=True)
            except Exception:
                pass

        if selected and action == arrowAct:
            selected.show_arrow = not bool(getattr(selected, "show_arrow", False))
            selected.grEdge.update()
            try:
                self.scene.history.storeHistory("Edge arrow toggled", setModified=True)
            except Exception:
                pass

        if selected and action in (behaviorNormalAct, behaviorDashedAct, behaviorBoldAct, behaviorSubtleAct):
            if action == behaviorNormalAct: selected.style_behavior = "normal"
            if action == behaviorDashedAct: selected.style_behavior = "dashed"
            if action == behaviorBoldAct: selected.style_behavior = "bold"
            if action == behaviorSubtleAct: selected.style_behavior = "subtle"
            selected.grEdge.update()
            try:
                self.scene.history.storeHistory("Edge behavior changed", setModified=True)
            except Exception:
                pass

        if selected and action in (colorAct, resetColorAct):
            is_signal = False
            try:
                is_signal = bool(selected.grEdge._is_signal_edge())
            except Exception:
                is_signal = False

            # Les liaisons de signal gardent le style impose (pointille bleu).
            if is_signal:
                QMessageBox.information(
                    self,
                    "Couleur des liaisons",
                    "Les liaisons de signal utilisent un style imposé (pointillé bleu).",
                )
                return

            if action == colorAct:
                initial = QColor(getattr(selected, "user_color", "#000000") or "#000000")
                chosen = QColorDialog.getColor(initial, self, "Choisir une couleur de flux")
                if chosen.isValid():
                    selected.user_color = chosen.name()
                    selected.grEdge.applyVisualSettingsFromEdge()
                    try:
                        self.scene.history.storeHistory("Edge color changed", setModified=True)
                    except Exception:
                        pass

            if action == resetColorAct:
                selected.user_color = None
                selected.grEdge.applyVisualSettingsFromEdge()
                try:
                    self.scene.history.storeHistory("Edge color reset", setModified=True)
                except Exception:
                    pass

        if action in (widthThinAct, widthNormalAct, widthThickAct, widthCustomAct):
            selected.grEdge.applyVisualSettingsFromEdge()
            try:
                self.scene.history.storeHistory("Edge width changed", setModified=True)
            except Exception:
                pass

    #: Sous-menu « Tracé du lien » du menu d'une liaison de signal, et ses deux choix
    #: (clé = valeur de `Edge.signal_route`).
    SIGNAL_ROUTE_MENU = "Tracé du lien"
    SIGNAL_ROUTE_LABELS = {None: "Horizontal d'abord", "vertical": "Vertical d'abord"}

    @staticmethod
    def isSignalEdge(edge):
        """Vrai si `edge` est un lien de signal (prise de type 5 ou nœud de signal)."""
        try:
            return bool(edge.grEdge._is_signal_edge())
        except Exception:
            return False

    def setEdgeSignalRoute(self, edge, route):
        """Pose le tracé d'un lien de signal : `route` None (horizontal d'abord, tracé
        historique) ou "vertical" (vertical d'abord). Redessine le lien, marque la scène
        modifiée et enregistre l'étape dans l'historique (annuler / rétablir).
        Rend True si le tracé a changé ; sans effet (False) sur une liaison de fluide,
        sur une valeur inconnue ou si le lien a déjà ce tracé."""
        from NodeEditor.nodeeditor.node_graphics_edge import SIGNAL_ROUTES
        if edge is None or not self.isSignalEdge(edge):
            return False
        if route is not None and route not in SIGNAL_ROUTES:
            return False
        if getattr(edge, "signal_route", None) == route:
            return False
        edge.signal_route = route
        try:
            edge.updatePositions()
            edge.grEdge.setPath(edge.grEdge.calcPath())
            edge.grEdge.update()
        except Exception as e:
            dumpException(e)
        try:
            self.scene.history.storeHistory("Edge signal route changed", setModified=True)
        except Exception:
            pass
        return True

    def toggleEdgeSignalRoute(self, edge):
        """Bascule le tracé d'un lien de signal entre horizontal d'abord et vertical d'abord."""
        vertical = getattr(edge, "signal_route", None) == "vertical"
        return self.setEdgeSignalRoute(edge, None if vertical else "vertical")

    def handleEdgeContextMenu(self, event):
        # Conservé pour compatibilite, mais non utilise dans contextMenuEvent.
        item = self.scene.getItemAt(event.pos())
        selected = item.edge if hasattr(item, 'edge') else None
        if selected is not None:
            self.openEdgeConfigMenuForEdge(selected, self.mapToGlobal(event.pos()))


    # helper functions
    def determine_target_socket_of_node(self, was_dragged_flag, new_calc_node):
        target_socket = None
        if was_dragged_flag:
            if len(new_calc_node.inputs) > 0: target_socket = new_calc_node.inputs[0]
        else:
            if len(new_calc_node.outputs) > 0: target_socket = new_calc_node.outputs[0]
        return target_socket

    def finish_new_node_state(self, new_calc_node):
        self.scene.doDeselectItems()
        new_calc_node.grNode.doSelect(True)
        new_calc_node.grNode.onSelected()


    def handleNewNodeContextMenu(self, event):

        if DEBUG_CONTEXT: print("CONTEXT: EMPTY SPACE")
        context_menu = self.initNodesContextMenu()
        action = context_menu.exec_(self.mapToGlobal(event.pos()))

        if action is not None:
            new_calc_node = get_class_from_opcode(action.data())(self.scene)
            scene_pos = self.scene.getView().mapToScene(event.pos())
            new_calc_node.setPos(scene_pos.x(), scene_pos.y())
            if DEBUG_CONTEXT: print("Selected node:", new_calc_node)

            if self.scene.getView().mode == MODE_EDGE_DRAG:
                # if we were dragging an edge...
                target_socket = self.determine_target_socket_of_node(self.scene.getView().dragging.drag_start_socket.is_output, new_calc_node)
                if target_socket is not None:
                    self.scene.getView().dragging.edgeDragEnd(target_socket.grSocket)
                    self.finish_new_node_state(new_calc_node)

            else:
                self.scene.history.storeHistory("Created %s" % new_calc_node.__class__.__name__)
