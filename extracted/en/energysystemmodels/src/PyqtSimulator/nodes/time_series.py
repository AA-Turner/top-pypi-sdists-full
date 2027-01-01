# -*- coding: utf-8 -*-
"""Nœud « Séries chronologiques » : un fichier de mesures qui pilote la scène dans le temps.

Le nœud lit un fichier Excel/CSV (``TimeSeriesTable``), détecte chaque série,
l'agrège comme l'utilisateur le demande (pas, méthode par série, trous) et la
**rejoue pas à pas**. À chaque pas, ses séries sont émises sur le bus de signaux :
on les relie (socket de signal) aux paramètres des modèles — température et débit
d'une Source, consigne d'un régulateur, charge d'un procédé… — comme n'importe
quel autre signal.

Simulation sur toute la série (bouton du dialogue, ou ``run()``) : pour chaque pas,

1. le nœud fixe l'indice, publie l'instant simulé (horloge de scène, que lisent le
   tuyau à retard et le capteur à constante de temps) et sa convention de tenue
   (« backward » : la valeur du pas a été tenue PENDANT l'intervalle qui finit à
   l'horloge publiée) ;
2. les équipements **à mémoire** en aval (ballon stratifié, ballon mélangé,
   bâche à niveau variable, tuyau à retard, capteur à constante de temps)
   reçoivent le pas de temps réel du fichier (``arm_time_step``) : leur état
   se propage d'un pas au suivant, au lieu de repartir de l'état initial, et
   chaque simulation repart de cet état initial (``reset_time_state``) ;
3. la scène est recalculée en régime quasi statique pour les équipements sans mémoire ;
4. les résultats affichés des nœuds en aval sont relevés dans un tableau.

Convention : la valeur du pas ``i`` est tenue sur l'intervalle [t_i, t_i + dt_i[
(palier) ; la ligne relevée au pas ``i`` donne l'état à la **fin** de cet intervalle.

Protocole d'un équipement à mémoire (facultatif) : ``reset_time_state()``,
``arm_time_step(dt_s)``, ``time_step_pending()``.
"""
import json
import os
import re
from types import SimpleNamespace

from PyqtSimulator.calc_conf import register_node, OP_NODE_TIME_SERIES
from PyqtSimulator.nodes.esm_node_helpers import CalcNode
from PyqtSimulator.nodes.signal_bus import (
    publish_scene_time, reset_scene_time, propagate_from_signal_targets, _links,
    _resolve_node_ref, set_scene_time_hold)
from NodeEditor.nodeeditor.utils import dumpException
from ThermodynamicCycles.Signals.TimeSeries import (
    TimeSeriesTable, TimeSeriesError, AGGREGATIONS, AGGREGATION_LABELS, FILL_METHODS,
    DUPLICATE_POLICIES)

_PRESETS = [("Brut (aucune agrégation)", ""), ("1 s", "1s"), ("10 s", "10s"), ("1 min", "1min"), ("5 min", "5min"),
            ("10 min", "10min"), ("15 min", "15min"), ("30 min", "30min"),
            ("1 heure", "1h"), ("3 heures", "3h"), ("6 heures", "6h"), ("1 jour", "1D"),
            ("1 semaine", "1W"), ("1 mois", "MS"), ("1 an", "YS")]
_AUTRE_PAS = "Autre pas (à saisir)"
_AIDE_PAS = "ex. 2 h, 45 min, 10 jours, 3 mois ; un nombre seul = des secondes"

_NUM = re.compile(r"[-+]?\d+(?:[.,]\d+)?(?:[eE][-+]?\d+)?")


def _first_number(text):
    """Premier nombre d'un texte de résultat (« 61.50 », « 3.2 kW »), sinon None."""
    m = _NUM.search(str(text).replace(" ", " "))
    if not m:
        return None
    try:
        return float(m.group(0).replace(",", "."))
    except ValueError:
        return None


@register_node(OP_NODE_TIME_SERIES)
class CalcNode_TimeSeries(CalcNode):
    icon = "icons/signal_timeseries.svg"
    op_code = OP_NODE_TIME_SERIES
    op_title = "Séries chronologiques"
    content_label_objname = "calc_node_time_series"

    SOCKET_POS_INPUTS = []
    SOCKET_POS_OUTPUTS = []
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = []
    OUTPUTS = []              # seul le socket de SIGNAL (ajouté automatiquement)
    HEIGHT = 260
    WIDTH = 220

    FIELDS = [
        ("path", "Fichier (xlsx, csv…)", ""),
        ("sheet", "Feuille (Excel)", ""),
        ("time_column", "Colonne de temps (vide = auto)", ""),
        ("freq", "Pas d'agrégation (vide = brut)", ""),
        ("rules", "Séries et méthodes (JSON)", ""),
    ]
    CHOICES = [
        ("fill", "Trous (valeurs manquantes)", list(FILL_METHODS), "none"),
        ("origin", "Bornes des pas", ["start", "epoch"], "start"),
        ("doublons", "Horodatages en double", list(DUPLICATE_POLICIES), "garder"),
    ]
    #: valeurs proposées pour un champ (l'interface y ajoute la saisie libre)
    FIELD_PRESETS = {"freq": _PRESETS + [(_AUTRE_PAS, None)]}
    FIELD_PLACEHOLDERS = {"freq": _AIDE_PAS}
    #: libellés des valeurs de CHOICES
    CHOICE_LABELS = {
        "fill": {"none": "Laisser les trous", "ffill": "Reporter la dernière valeur",
                 "bfill": "Reporter la valeur suivante", "interpolate": "Interpoler linéairement",
                 "zero": "Remplacer par 0"},
        "origin": {"start": "Premier point du fichier",
                   "epoch": "Calendaire (heures rondes, minuit)"},
        "doublons": dict(DUPLICATE_POLICIES),
    }
    RESULTS = [
        ("n", "Pas de temps"),
        ("t", "Instant courant (s)"),
        ("index", "Indice courant"),
    ]

    # --- états --------------------------------------------------------------
    def __init__(self, scene):
        self._table = None
        self._table_key = None
        self._player = None
        self._player_key = None
        self._index = 0
        self.last_run = None            # DataFrame de la dernière simulation
        self.last_run_key = None        # réglages utilisés par cette simulation
        self.last_run_at = None         # heure de fin de cette simulation
        self.last_error = None
        super().__init__(scene)

    # --- paramètres ---------------------------------------------------------
    def _p(self, key):
        return str(self.get_param_text(key, "") or "").strip()

    def rules(self):
        """{"use": [séries] | None, "methods": {série: [méthodes]}}."""
        raw = self._p("rules")
        if not raw:
            return {"use": None, "methods": {}}
        try:
            d = json.loads(raw)
        except ValueError:
            raise TimeSeriesError("Paramètre « Séries et méthodes » : JSON illisible.")
        return {"use": d.get("use"), "methods": d.get("methods") or {}}

    def set_rules(self, use, methods):
        self.set_param_text("rules", json.dumps({"use": use, "methods": methods}, ensure_ascii=False))

    # --- table et rejeu -----------------------------------------------------
    def table(self):
        """TimeSeriesTable du fichier configuré (relue seulement si la config change)."""
        path = self.resolved_path()
        import os
        key = (path, self._p("sheet"), self._p("time_column"),
               self.choice("doublons", "garder"),
               os.path.getmtime(path) if os.path.isfile(path) else None)
        if self._table is None or key != self._table_key:
            self._table = TimeSeriesTable.from_file(
                path, sheet=self._p("sheet") or None, time_column=self._p("time_column") or None,
                doublons=self.choice("doublons", "garder"))
            self._table_key = key
            self._player = None
        return self._table

    def resolved_path(self):
        """Chemin réel du fichier : tel quel, à côté de la scène, parmi les exemples livrés,
        puis la copie jointe à la scène (`fichiers_joints`)."""
        path = self._p("path")
        if not path:
            raise TimeSeriesError("Aucun fichier choisi : double-clic sur le nœud.")
        from PyqtSimulator.fichiers_joints import trouver
        return trouver(getattr(self, "scene", None), path)

    def player(self):
        t = self.table()
        r = self.rules()
        key = (self._table_key, self._p("freq"), self._p("rules"),
               self.choice("fill", "none"), self.choice("origin", "start"))
        if self._player is None or key != self._player_key:
            use = [c for c in (r["use"] if r["use"] is not None else t.names) if c in t.names]
            if not use:
                raise TimeSeriesError("Aucune série retenue.")
            freq = self._p("freq") or None
            self._player = t.player(freq, r["methods"], use, self.choice("fill", "none"),
                                    self.choice("origin", "start"))
            self._player_key = key
            self._index = min(self._index, max(0, len(self._player) - 1))
        return self._player

    # --- bus de signaux -----------------------------------------------------
    @property
    def _signal_model(self):
        """Grandeurs émises : une par série (clé sûre) + t_s, dt_s, index, n_steps."""
        try:
            p = self.player()
        except Exception:
            return None
        vals = dict(p.values(self._index))
        if len(p):
            i = max(0, min(self._index, len(p) - 1))
            vals.update(t_s=float(p.time_s[i]), dt_s=float(p.dt_s[i]), index=float(i),
                        n_steps=float(len(p)))
        return SimpleNamespace(**vals)

    SIGNAL_LABELS = {"t_s": "Instant (s)", "dt_s": "Pas de temps (s)",
                     "index": "Indice du pas", "n_steps": "Nombre de pas"}

    def signal_labels(self):
        """{clé: nom d'origine de la colonne} pour les menus de mapping."""
        try:
            p = self.player()
        except Exception:
            return {}
        return {p.keys[c]: str(c) for c in p.columns}

    def evalImplementation(self):
        try:
            p = self.player()
            self.last_error = None
            self.show_result("n", str(len(p)))
            i = max(0, min(self._index, len(p) - 1)) if len(p) else 0
            self.show_result("t", "%.0f" % p.time_s[i] if len(p) else "-")
            self.show_result("index", str(i))
            self.value = float(len(p))
            self.markDirty(False)
            self.markInvalid(False)
            self.markDescendantsInvalid(False)
            self.grNode.setToolTip("\n".join(["%d séries, %d pas — %s" % (
                len(p.columns), len(p), self._p("path"))]
                + ["⚠ " + note for note in self.table().notes]))
            return self.value
        except TimeSeriesError as e:
            self.last_error = str(e)
            self._player = None
            self.value = None
            self.markInvalid()
            self.grNode.setToolTip(str(e))
            return None
        except Exception as e:
            self.last_error = str(e)
            self.markInvalid()
            self.grNode.setToolTip(str(e))
            dumpException(e)
            return None

    # --- avancement ---------------------------------------------------------
    @property
    def n_steps(self):
        try:
            return len(self.player())
        except Exception:
            return 0

    def set_index(self, i):
        n = self.n_steps
        self._index = max(0, min(int(i), max(0, n - 1)))
        self.markDirty()
        self.eval()

    def _downstream(self):
        """Nœuds alimentés par ce nœud : cibles de signal, puis tout leur aval de flux."""
        scene = getattr(self, "scene", None)
        seen, order, queue = {id(self)}, [], []
        for link in _links(scene):
            if _resolve_node_ref(scene, link.get("src")) is self:
                tgt = _resolve_node_ref(scene, link.get("tgt"))
                if tgt is not None:
                    queue.append(tgt)
        while queue:
            n = queue.pop(0)
            if id(n) in seen:
                continue
            seen.add(id(n))
            order.append(n)
            try:
                queue.extend(n.getChildrenNodes())
            except Exception:
                pass
        return order

    def _refresh_displays(self):
        """Afficheurs (op 920/921) : reliés par signal, donc hors du flux de calcul ;
        on les relit après chaque pas pour qu'ils montrent l'état courant."""
        from PyqtSimulator import calc_conf
        codes = (calc_conf.OP_NODE_SIGNAL_DISPLAY, calc_conf.OP_NODE_SIGNAL_MULTI_DISPLAY)
        for n in getattr(self.scene, "nodes", []) or []:
            if getattr(n, "op_code", None) in codes:
                try:
                    n.markDirty()
                    n.eval()
                except Exception:
                    pass

    def step(self, dynamic_nodes=()):
        """Avance d'un pas (sans remise à zéro) ; rend False après le dernier pas."""
        p = self.player()
        i = self._index
        if i >= len(p):
            return False
        scene = getattr(self, "scene", None)
        self.set_index(i)
        dt = float(p.dt_s[i])
        for n in dynamic_nodes:
            n.arm_time_step(dt)
        publish_scene_time(scene, float(p.time_s[i]) + dt)
        # valeur du pas tenue PENDANT [t_i, t_i + dt[, horloge = fin du pas
        set_scene_time_hold(scene, "backward")
        propagate_from_signal_targets(self)
        self._refresh_displays()
        for n in dynamic_nodes:             # un équipement non atteint par la propagation
            if n.time_step_pending():
                n.markDirty()
                n.eval()
        self._index = i + 1
        return True

    def run(self, progress=None, record=True):
        """Simule la scène sur toute la série. Rend (et garde dans ``last_run``) le
        DataFrame des séries relevées + résultats des nœuds en aval."""
        import pandas as pd
        p = self.player()
        scene = getattr(self, "scene", None)
        downstream = self._downstream()
        dyn = [n for n in downstream if hasattr(n, "arm_time_step")]
        reset_scene_time(scene)
        for n in dyn:
            n.reset_time_state()
        columns = {}
        for n in downstream:
            for key, label in getattr(n.__class__, "RESULTS", []) or []:
                columns[(id(n), key)] = "%s #%s — %s" % (n.get_display_name_text(),
                                                          getattr(n, "id", "?"), label)
        rows = []
        self._index = 0
        try:
            for i in range(len(p)):
                if progress is not None and progress(i, len(p)) is False:
                    break
                self.step(dyn)
                if not record:
                    continue
                row = {"t_s": float(p.time_s[i]), "dt_s": float(p.dt_s[i])}
                row.update({str(c): float(v) for c, v in zip(p.columns, p._values[i])})
                for n in downstream:
                    for key, _label in getattr(n.__class__, "RESULTS", []) or []:
                        v = _first_number(n.get_result_text(key, ""))
                        if v is not None:
                            row[columns[(id(n), key)]] = v
                rows.append(row)
        finally:
            reset_scene_time(scene)
        frame = pd.DataFrame(rows)
        if not frame.empty:
            frame.index = p.frame.index[:len(frame)]
        self.last_run = frame
        self.last_run_key = self.run_key()
        import datetime
        self.last_run_at = datetime.datetime.now()
        return frame

    def run_key(self):
        """Réglages dont dépend une simulation : s'ils changent, ``last_run`` est périmé."""
        return (self._p("path"), self._p("sheet"), self._p("time_column"), self._p("freq"),
                self._p("rules"), self.choice("fill", "none"), self.choice("origin", "start"))

    def reset_run(self):
        self._index = 0
        reset_scene_time(getattr(self, "scene", None))
        self.markDirty()
        self.eval()

    # --- dialogue -----------------------------------------------------------
    def openParametersDialog(self):
        dlg = TimeSeriesDialog(self)
        dlg.exec_()


# ---------------------------------------------------------------------------
# Dialogue de configuration
# ---------------------------------------------------------------------------
from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QListWidget, QListWidgetItem, QFileDialog, QFormLayout, QHBoxLayout, QLabel,
    QLineEdit, QMessageBox, QProgressDialog, QPushButton, QTableWidget,
    QTableWidgetItem, QVBoxLayout, QDialogButtonBox, QApplication)

_AUTO = "auto (selon l'unité)"


class _FigureWindow(QDialog):
    """Fenêtre non modale : une figure matplotlib et sa barre d'outils (zoom,
    déplacement, enregistrement en PNG/SVG/PDF)."""

    def __init__(self, figure, title, parent=None):
        super().__init__(parent)
        from matplotlib.backends.backend_qt5agg import (
            FigureCanvasQTAgg, NavigationToolbar2QT)
        self.setWindowTitle(title)
        self.resize(950, 600)
        self.setAttribute(Qt.WA_DeleteOnClose, False)
        canvas = FigureCanvasQTAgg(figure)
        lay = QVBoxLayout(self)
        lay.addWidget(NavigationToolbar2QT(canvas, self))
        lay.addWidget(canvas, 1)
        self.figure = figure
        canvas.draw()
        self.show()


class TimeSeriesDialog(QDialog):
    """Fichier → séries détectées → agrégation → aperçu → simulation de la scène."""

    def __init__(self, node, parent=None):
        super().__init__(parent)
        self.node = node
        self.setWindowTitle("Séries chronologiques — configuration")
        self.resize(900, 720)
        self._table = None
        self._rows = []         # (nom de série, QCheckBox, QComboBox m1, QComboBox m2)
        lay = QVBoxLayout(self)

        form = QFormLayout()
        self.path = QLineEdit(node._p("path"))
        b = QPushButton("Parcourir…")
        b.clicked.connect(self._browse)
        r = QHBoxLayout()
        r.addWidget(self.path, 1)
        r.addWidget(b)
        form.addRow("Fichier", r)
        self.sheet = QComboBox()
        self.sheet.setEditable(True)
        self.sheet.setCurrentText(node._p("sheet"))
        form.addRow("Feuille (Excel)", self.sheet)
        self.tcol = QComboBox()
        self.tcol.setEditable(True)
        self.tcol.addItem("")
        self.tcol.setCurrentText(node._p("time_column"))
        form.addRow("Colonne de temps", self.tcol)
        self.preset = QComboBox()
        for label, v in node.FIELD_PRESETS["freq"]:
            self.preset.addItem(label, v)
        self.freq = QLineEdit(node._p("freq"))
        self.freq.setPlaceholderText(_AIDE_PAS)
        self.preset.currentIndexChanged.connect(self._preset_choisi)
        self.freq.textChanged.connect(self._montrer_preset)
        self._montrer_preset()
        pr = QHBoxLayout()
        pr.addWidget(self.preset)
        pr.addWidget(self.freq, 1)
        form.addRow("Pas d'agrégation", pr)
        load = QPushButton("Lire le fichier et détecter les séries")
        load.clicked.connect(self._load)
        form.addRow(load)
        lay.addLayout(form)

        self.info = QLabel("")
        self.info.setWordWrap(True)
        lay.addWidget(self.info)

        self.tbl = QTableWidget(0, 7)
        self.tbl.setHorizontalHeaderLabels(
            ["Utiliser", "Série", "Valides", "Min", "Max", "Méthode", "Méthode 2 (option)"])
        self.tbl.horizontalHeader().setStretchLastSection(True)
        self.tbl.setColumnWidth(1, 220)
        lay.addWidget(self.tbl, 2)

        agg = QFormLayout()
        self.fill = QComboBox()
        for k, label in node.CHOICE_LABELS["fill"].items():
            self.fill.addItem(label, k)
        self.fill.setCurrentIndex(max(0, self.fill.findData(node.choice("fill", "none"))))
        agg.addRow("Trous", self.fill)
        self.origin = QComboBox()
        for k, label in node.CHOICE_LABELS["origin"].items():
            self.origin.addItem(label, k)
        self.origin.setCurrentIndex(max(0, self.origin.findData(node.choice("origin", "start"))))
        agg.addRow("Bornes des pas", self.origin)
        self.doublons = QComboBox()
        for k, label in DUPLICATE_POLICIES.items():
            self.doublons.addItem(label, k)
        self.doublons.setCurrentIndex(max(0, self.doublons.findData(
            node.choice("doublons", "garder"))))
        self.doublons.setToolTip("Deux lignes au même instant : l'heure répétée du passage "
                                 "à l'heure d'hiver, ou un vrai doublon.")
        self.doublons.currentIndexChanged.connect(
            lambda _i: self._load(silent=True) if self.path.text().strip() else None)
        agg.addRow("Horodatages en double", self.doublons)
        conv = QLabel("Entre deux pas : valeur TENUE (palier) — la ligne i vaut sur "
                      "[t_i, t_i+1[, pour le rejeu, les tracés, la monotone et les "
                      "moyennes pondérées par la durée. Interpolation linéaire : "
                      "uniquement sur demande (TimeSeriesPlayer.at_time(..., "
                      "interpolation='linear')).")
        conv.setWordWrap(True)
        conv.setObjectName("ts_convention_interpolation")
        agg.addRow("Interpolation", conv)
        lay.addLayout(agg)

        btns = QHBoxLayout()
        for label, slot in (("Aperçu", self._preview), ("Exporter la série agrégée…", self._export),
                            ("Simuler la scène sur toute la série", self._simulate),
                            ("Exporter les résultats de simulation…", self._export_run)):
            bt = QPushButton(label)
            bt.clicked.connect(slot)
            btns.addWidget(bt)
        lay.addLayout(btns)

        plots = QHBoxLayout()
        for label, kind in (("Tracer les séries cochées", "series"),
                            ("Monotone des séries cochées", "monotone")):
            bt = QPushButton(label)
            bt.clicked.connect(lambda _c=False, k=kind: self._plot(k))
            plots.addWidget(bt)
        self.separate = QCheckBox("Un graphe par série")
        self.separate.setToolTip("Axes séparés (temps partagé) : utile quand les unités diffèrent.")
        plots.addWidget(self.separate)
        plots.addStretch(1)
        lay.addLayout(plots)
        self._plot_windows = []     # fenêtres de tracé ouvertes (gardées en vie)

        self.preview = QTableWidget(0, 0)
        lay.addWidget(self.preview, 3)

        # Résultats de la dernière simulation : colonnes à cocher puis tracer
        res = QHBoxLayout()
        self.results = QListWidget()
        self.results.setMaximumHeight(130)
        self.results.setToolTip("Colonnes de la dernière simulation (séries rejouées et "
                                "résultats des nœuds en aval) : cochez celles à tracer.")
        res.addWidget(self.results, 1)
        col = QVBoxLayout()
        col.addWidget(QLabel("Résultats de la simulation"))
        for label, kind in (("Tracer les résultats cochés", "series"),
                            ("Monotone des résultats cochés", "monotone")):
            bt = QPushButton(label)
            bt.clicked.connect(lambda _c=False, k=kind: self._plot_results(k))
            col.addWidget(bt)
        col.addStretch(1)
        res.addLayout(col)
        lay.addLayout(res)

        ok = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        ok.accepted.connect(self._accept)
        ok.rejected.connect(self.reject)
        lay.addWidget(ok)

        if node._p("path"):
            self._load(silent=True)
        self._show_last_run()

    # -- pas d'agrégation ---------------------------------------------------
    def _preset_choisi(self, _i=0):
        valeur = self.preset.currentData()
        if valeur is None:              # « Autre pas » : à saisir à droite
            self.freq.setFocus()
        else:
            self.freq.setText(valeur)

    def _montrer_preset(self, _texte=""):
        """La liste montre le pas réellement réglé (elle affichait toujours « Brut »)."""
        texte = self.freq.text().strip()
        valeurs = [v for _label, v in self.node.FIELD_PRESETS["freq"]]
        i = valeurs.index(texte) if texte in valeurs else len(valeurs) - 1
        if i != self.preset.currentIndex():
            self.preset.blockSignals(True)
            self.preset.setCurrentIndex(i)
            self.preset.blockSignals(False)

    def _show_last_run(self):
        """Réaffiche la dernière simulation : le résultat vit sur le nœud, pas sur le
        dialogue, et ne doit pas disparaître quand on ferme puis rouvre la fenêtre."""
        f = self.node.last_run
        if f is None or f.empty:
            return
        self._show_frame(self.preview, f)
        self._fill_results(f)
        at = self.node.last_run_at
        msg = "Dernière simulation%s : %d pas, %d colonnes relevées." % (
            " (%s)" % at.strftime("%d/%m %H:%M") if at else "", len(f), len(f.columns))
        if self.node.last_run_key != self.node.run_key():
            msg += " ⚠ Réglages modifiés depuis : relancez la simulation pour la mettre à jour."
        info = self.info.text()
        self.info.setText(info + "\n" + msg if info else msg)

    # -- lecture ------------------------------------------------------------
    def _browse(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Fichier de séries chronologiques", self.path.text(),
            "Séries (*.xlsx *.xlsm *.xls *.ods *.csv *.txt *.tsv);;Tous les fichiers (*)")
        if path:
            self.path.setText(path)
            self.sheet.clear()
            self.tcol.setCurrentText("")
            self._load()

    def _load(self, checked=False, silent=False):
        from ThermodynamicCycles.Signals.TimeSeries import sheet_names
        path = self.path.text().strip()
        try:
            names = sheet_names(path) if path else []
            feuille = self.sheet.currentText().strip()
            if names and self.sheet.count() == 0:
                self.sheet.addItems(names)
                # sans feuille demandée : la première qui contient des séries
                feuille = feuille if feuille in names else ""
            self._table = TimeSeriesTable.from_file(
                path, sheet=feuille or None,
                time_column=self.tcol.currentText().strip() or None,
                doublons=self.doublons.currentData())
        except Exception as e:
            self._table = None
            self.info.setText("⚠ %s" % e)
            if not silent:
                QMessageBox.warning(self, "Lecture impossible", str(e))
            return
        t = self._table
        if names:
            self.sheet.setCurrentText(str(t.sheet))
        if self.tcol.findText(t.time_column) < 0:
            self.tcol.addItem(t.time_column)
        self.info.setText(
            "Temps : « %s » (%s) — %d points de %s à %s — pas médian %s s — %d séries détectées"
            % (t.time_column, "calendaire" if t.time_is_datetime else "numérique",
               len(t.data), t.data.index[0], t.data.index[-1],
               "%g" % t.step_seconds if t.step_seconds else "?", len(t.series))
            + "".join("\n⚠ " + note for note in t.notes))
        self._fill_series_table()

    def _fill_series_table(self):
        rules = {}
        try:
            rules = self.node.rules()
        except Exception:
            rules = {"use": None, "methods": {}}
        use, methods = rules["use"], rules["methods"]
        self.tbl.setRowCount(0)
        self._rows = []
        for s in self._table.series:
            row = self.tbl.rowCount()
            self.tbl.insertRow(row)
            cb = QCheckBox()
            cb.setChecked(use is None or s.name in use)
            self.tbl.setCellWidget(row, 0, cb)
            name = QTableWidgetItem(s.name)
            name.setFlags(Qt.ItemIsEnabled)
            name.setToolTip("Signal : %s\n%s" % (s.key, s.reason))
            self.tbl.setItem(row, 1, name)
            for col, val in ((2, "%d (+%d trous)" % (s.n_valid, s.n_missing) if s.n_missing else str(s.n_valid)),
                             (3, "%.6g" % s.minimum if s.minimum is not None else "-"),
                             (4, "%.6g" % s.maximum if s.maximum is not None else "-")):
                it = QTableWidgetItem(val)
                it.setFlags(Qt.ItemIsEnabled)
                self.tbl.setItem(row, col, it)
            saved = methods.get(s.name) or []
            if isinstance(saved, str):
                saved = [saved]
            combos = []
            for k in (0, 1):
                c = QComboBox()
                if k == 0:
                    c.addItem("%s — %s" % (_AUTO, AGGREGATION_LABELS[s.default_method]), "auto")
                else:
                    c.addItem("(aucune)", "")
                for m in AGGREGATIONS:
                    c.addItem(AGGREGATION_LABELS[m], m)
                want = saved[k] if len(saved) > k else ("auto" if k == 0 else "")
                c.setCurrentIndex(max(0, c.findData(want)))
                c.setToolTip(s.reason)
                self.tbl.setCellWidget(row, 5 + k, c)
                combos.append(c)
            self._rows.append((s.name, cb, combos[0], combos[1]))

    # -- lecture des réglages ----------------------------------------------
    def _collect(self):
        use, methods = [], {}
        for name, cb, c1, c2 in self._rows:
            if cb.isChecked():
                use.append(name)
            lst = [m for m in (c1.currentData(), c2.currentData()) if m]
            if lst and lst != ["auto"]:
                # « auto » n'a de sens qu'seul ; avec une 2e méthode on fige la règle détectée
                default = next((s.default_method for s in (self._table.series if self._table else [])
                                if s.name == name), "mean")
                lst = [default if m == "auto" else m for m in lst]
                methods[name] = list(dict.fromkeys(lst))
        return use, methods

    def _frame(self):
        if self._table is None:
            self._load()
        if self._table is None:
            raise TimeSeriesError("Aucun fichier lu.")
        use, methods = self._collect()
        if not use:
            raise TimeSeriesError("Cochez au moins une série.")
        return self._table.resample(self.freq.text().strip() or None, methods, use,
                                    self.fill.currentData(), self.origin.currentData())

    def _show_frame(self, table, frame, max_rows=500):
        table.clear()
        table.setRowCount(min(len(frame), max_rows))
        table.setColumnCount(len(frame.columns))
        table.setHorizontalHeaderLabels([str(c) for c in frame.columns])
        table.setVerticalHeaderLabels([str(i) for i in frame.index[:max_rows]])
        for r in range(table.rowCount()):
            for c in range(len(frame.columns)):
                v = frame.iloc[r, c]
                table.setItem(r, c, QTableWidgetItem("" if v != v else "%.6g" % v))

    def _preview(self):
        try:
            f = self._frame()
        except Exception as e:
            QMessageBox.warning(self, "Aperçu impossible", str(e))
            return
        self._show_frame(self.preview, f)
        self.info.setText("Aperçu : %d pas × %d colonnes (500 premières lignes affichées)."
                          % (len(f), len(f.columns)))

    def _fill_results(self, frame):
        """Liste à cocher des colonnes de la simulation. Cochés par défaut : les
        résultats des nœuds en aval (pas t_s/dt_s ni les séries rejouées)."""
        inputs = set()
        try:
            inputs = set(self.node.player().columns)
        except Exception:
            pass
        before = {self.results.item(i).text(): self.results.item(i).checkState()
                  for i in range(self.results.count())}
        self.results.clear()
        for c in frame.columns:
            if c in ("t_s", "dt_s"):
                continue
            it = QListWidgetItem(str(c))
            it.setFlags(it.flags() | Qt.ItemIsUserCheckable)
            it.setCheckState(before.get(str(c), Qt.Unchecked if c in inputs else Qt.Checked))
            self.results.addItem(it)

    def _checked_results(self):
        return [self.results.item(i).text() for i in range(self.results.count())
                if self.results.item(i).checkState() == Qt.Checked]

    def _plot_results(self, kind):
        """Trace (ou trace la monotone de) les colonnes cochées de la dernière
        simulation de la scène."""
        f = self.node.last_run
        if f is None or f.empty:
            QMessageBox.information(self, "Aucun résultat", "Lancez d'abord une simulation.")
            return
        cols = [c for c in self._checked_results() if c in f.columns]
        try:
            if not cols:
                raise TimeSeriesError("Cochez au moins un résultat.")
            fig = (TimeSeriesTable.plot_frame if kind == "series"
                   else TimeSeriesTable.plot_duration_curve_frame)(
                f, cols, separate=self.separate.isChecked(),
                title=("Monotone — " if kind != "series" else "") + "résultats de la simulation")
        except Exception as e:
            QMessageBox.warning(self, "Tracé impossible", str(e))
            return
        self._plot_windows.append(_FigureWindow(
            fig, "Monotone des résultats" if kind != "series" else "Résultats de la simulation", self))

    def _plot(self, kind):
        """Trace les séries cochées, agrégées selon les réglages courants du
        dialogue (pas, méthodes, trous, bornes), ou leur monotone."""
        try:
            f = self._frame()
            fig = (TimeSeriesTable.plot_frame if kind == "series"
                   else TimeSeriesTable.plot_duration_curve_frame)(
                f, separate=self.separate.isChecked(),
                title=("Monotone — " if kind != "series" else "")
                + os.path.basename(self.path.text().strip()))
        except Exception as e:
            QMessageBox.warning(self, "Tracé impossible", str(e))
            return
        self._plot_windows.append(_FigureWindow(
            fig, "Monotone des séries" if kind != "series" else "Séries chronologiques", self))

    def _export(self):
        try:
            f = self._frame()
        except Exception as e:
            QMessageBox.warning(self, "Export impossible", str(e))
            return
        path, _ = QFileDialog.getSaveFileName(self, "Exporter la série agrégée", "series_agregees.csv",
                                              "CSV (*.csv);;Excel (*.xlsx)")
        if path:
            TimeSeriesTable.export(f, path)

    def _export_run(self):
        f = self.node.last_run
        if f is None or f.empty:
            QMessageBox.information(self, "Aucun résultat", "Lancez d'abord une simulation.")
            return
        path, _ = QFileDialog.getSaveFileName(self, "Exporter les résultats", "resultats_simulation.csv",
                                              "CSV (*.csv);;Excel (*.xlsx)")
        if path:
            TimeSeriesTable.export(f, path)

    # -- application --------------------------------------------------------
    def _apply(self):
        use, methods = self._collect()
        n = self.node
        n.set_param_text("path", self.path.text().strip())
        n.set_param_text("sheet", self.sheet.currentText().strip())
        n.set_param_text("time_column", self.tcol.currentText().strip()
                         if self._table is None or self.tcol.currentText().strip() != self._table.time_column
                         else self._table.time_column)
        n.set_param_text("freq", self.freq.text().strip())
        n.set_choice_text("fill", self.fill.currentData())
        n.set_choice_text("origin", self.origin.currentData())
        n.set_choice_text("doublons", self.doublons.currentData())
        n.set_rules(use if self._rows else None, methods)
        n._player = None
        n._table_key = None

    def _accept(self):
        self._apply()
        self.node.onInputChanged()
        self.accept()

    def _simulate(self):
        try:
            self._frame()                # valide la configuration avant de l'appliquer
        except Exception as e:
            QMessageBox.warning(self, "Simulation impossible", str(e))
            return
        self._apply()
        n = self.node
        total = n.n_steps
        prog = QProgressDialog("Simulation de la scène sur la série…", "Arrêter", 0, total, self)
        prog.setWindowModality(Qt.WindowModal)
        prog.setMinimumDuration(0)

        def progress(i, _n):
            prog.setValue(i)
            QApplication.processEvents()
            return not prog.wasCanceled()

        try:
            f = n.run(progress=progress)
        except Exception as e:
            dumpException(e)
            QMessageBox.warning(self, "Simulation interrompue", str(e))
            return
        finally:
            prog.close()
        self._show_frame(self.preview, f)
        self._fill_results(f)
        self.info.setText("Simulation : %d pas, %d colonnes relevées (séries + résultats des nœuds en aval)."
                          % (len(f), len(f.columns)))
