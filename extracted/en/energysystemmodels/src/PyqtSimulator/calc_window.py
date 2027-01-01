import os
import logging
import sys
import time
from pathlib import Path
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
try:
    from PyQt5.QtSvg import QSvgGenerator
except Exception:
    QSvgGenerator = None

#sys.path.insert(0, os.path.join( os.path.dirname(__file__), "..", ".." ))


from NodeEditor.nodeeditor.utils import loadStylesheets
from NodeEditor.nodeeditor.node_editor_window import NodeEditorWindow
from PyqtSimulator.exemples_classement import CLASSEMENT, NON_CLASSES
from PyqtSimulator.calc_sub_window import CalculatorSubWindow
from PyqtSimulator.calc_drag_listbox import QDMDragListbox
from NodeEditor.nodeeditor.utils import dumpException, pp
from PyqtSimulator.calc_conf import *
from PyqtSimulator.nodes import esm_node_helpers

# Enabling edge validators
from NodeEditor.nodeeditor.node_edge import Edge
from NodeEditor.nodeeditor.node_edge_validators import *
Edge.registerEdgeValidator(edge_validator_debug)
Edge.registerEdgeValidator(edge_cannot_connect_two_outputs_or_two_inputs)
Edge.registerEdgeValidator(edge_cannot_connect_input_and_output_of_same_node)


# images for the dark skin
import PyqtSimulator.qss.nodeeditor_dark_resources


DEBUG = False

# Adresse affichée dans le menu Help pour les corrections et les suggestions
CONTACT_EMAIL = "zoheir.hadid@gmail.com"

runtime_logger = logging.getLogger("energysystemmodels.pyqtsimulator")


class CalculatorWindow(NodeEditorWindow):

    @staticmethod
    def _module_dir():
        return Path(__file__).resolve().parent

    @classmethod
    def _candidate_examples_dirs(cls):
        """Retourne les dossiers d'exemples possibles.

        Source unique: PyqtSimulator/json, embarque dans le paquet (package_data)
        donc identique en developpement et apres installation via pip.
        """
        module_dir = cls._module_dir()
        return [module_dir / "json"]

    def _read_ui_preferences(self):
        settings = QSettings(self.name_company, self.name_product)
        value = settings.value("prefs/showSymbolNameLabels", True)
        if isinstance(value, str):
            return value.strip().lower() in ("1", "true", "yes", "on")
        return bool(value)

    def _write_ui_preference(self, key, value):
        settings = QSettings(self.name_company, self.name_product)
        settings.setValue(key, value)

    def _apply_symbol_name_preference(self):
        show_labels = bool(self.pref_show_symbol_name_labels)
        esm_node_helpers.GLOBAL_COMPACT_SHOW_NAME_LABEL = show_labels

        for subwnd in self.mdiArea.subWindowList():
            node_editor = subwnd.widget()
            scene = getattr(node_editor, "scene", None)
            if scene is None:
                continue
            for node in getattr(scene, "nodes", []):
                try:
                    node.COMPACT_SHOW_NAME_LABEL = show_labels
                    content = getattr(node, "content", None)
                    if content is not None and hasattr(content, "refreshCompactIcon"):
                        content.refreshCompactIcon()
                except Exception:
                    continue

    def onToggleSymbolNameLabels(self, checked):
        self.pref_show_symbol_name_labels = bool(checked)
        self._write_ui_preference("prefs/showSymbolNameLabels", self.pref_show_symbol_name_labels)
        self._apply_symbol_name_preference()

    @staticmethod
    def build_app_icon():
        """Create a multi-size EnergySystemModels icon for title bar and taskbar."""
        icon = QIcon()

        def _draw_logo(size):
            pixmap = QPixmap(size, size)
            pixmap.fill(Qt.transparent)

            painter = QPainter(pixmap)
            painter.setRenderHint(QPainter.Antialiasing)
            painter.setRenderHint(QPainter.TextAntialiasing)

            margin = max(2, int(size * 0.06))
            radius = max(4, int(size * 0.2))
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor("#2980B9"))
            painter.drawRoundedRect(margin, margin, size - 2 * margin, size - 2 * margin, radius, radius)

            # High-contrast geometric "E" glyph (better than text at 16px).
            painter.setBrush(QColor("#FFFFFF"))
            x0 = int(size * 0.28)
            y0 = int(size * 0.23)
            w = max(2, int(size * 0.10))
            bar = max(2, int(size * 0.09))
            span = int(size * 0.44)
            # Vertical stroke
            painter.drawRoundedRect(x0, y0, w, int(size * 0.54), max(1, int(size * 0.03)), max(1, int(size * 0.03)))
            # Top, middle, bottom strokes
            painter.drawRoundedRect(x0, y0, span, bar, max(1, int(size * 0.03)), max(1, int(size * 0.03)))
            painter.drawRoundedRect(x0, int(size * 0.47), int(size * 0.35), bar, max(1, int(size * 0.03)), max(1, int(size * 0.03)))
            painter.drawRoundedRect(x0, int(size * 0.68), span, bar, max(1, int(size * 0.03)), max(1, int(size * 0.03)))

            # Small energy accent on the right.
            painter.setBrush(QColor("#50E3C2"))
            painter.drawRoundedRect(int(size * 0.72), int(size * 0.27), max(2, int(size * 0.12)), int(size * 0.46), max(1, int(size * 0.04)), max(1, int(size * 0.04)))

            painter.end()
            return pixmap

        for size in (16, 24, 32, 48, 64, 128, 256):
            icon.addPixmap(_draw_logo(size))

        return icon

    def initUI(self):
        self.name_company = 'Blenderfreak'
        self.name_product = 'Calculator NodeEditor'
        self.pref_show_symbol_name_labels = self._read_ui_preferences()

        self.stylesheet_filename = os.path.join(os.path.dirname(__file__), "qss/nodeeditor.qss")
        loadStylesheets(
            os.path.join(os.path.dirname(__file__), "qss/nodeeditor-rtd.qss"),
            self.stylesheet_filename
        )

        self.empty_icon = QIcon(".")

        if DEBUG:
            print("Registered nodes:")
            pp(CALC_NODES)


        self.mdiArea = QMdiArea()
        self.mdiArea.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.mdiArea.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.mdiArea.setViewMode(QMdiArea.TabbedView)
        self.mdiArea.setDocumentMode(True)
        self.mdiArea.setTabsClosable(True)
        self.mdiArea.setTabsMovable(True)
        self.setCentralWidget(self.mdiArea)

        self.mdiArea.subWindowActivated.connect(self.updateMenus)
        self.windowMapper = QSignalMapper(self)
        self.windowMapper.mapped[QWidget].connect(self.setActiveSubWindow)

        self.createNodesDock()

        self.createActions()
        self.createMenus()
        self.createToolBars()
        self.createStatusBar()
        self.updateMenus()

        self.readSettings()

        self.setWindowIcon(self.build_app_icon())
        self.setWindowTitle("Calcul des systèmes énergétiques - © Zoheir HADID")
        self._apply_symbol_name_preference()

    def closeEvent(self, event):
        self.mdiArea.closeAllSubWindows()
        if self.mdiArea.currentSubWindow():
            event.ignore()
        else:
            self.writeSettings()
            event.accept()
            # hacky fix for PyQt 5.14.x
            import sys
            sys.exit(0)


    def createActions(self):
        super().createActions()

        self.actClose = QAction("Cl&ose", self, statusTip="Close the active window", triggered=self.mdiArea.closeActiveSubWindow)
        self.actCloseAll = QAction("Close &All", self, statusTip="Close all the windows", triggered=self.mdiArea.closeAllSubWindows)
        self.actTile = QAction("&Tile", self, statusTip="Tile the windows", triggered=self.mdiArea.tileSubWindows)
        self.actCascade = QAction("&Cascade", self, statusTip="Cascade the windows", triggered=self.mdiArea.cascadeSubWindows)
        self.actNext = QAction("Ne&xt", self, shortcut=QKeySequence.NextChild, statusTip="Move the focus to the next window", triggered=self.mdiArea.activateNextSubWindow)
        self.actPrevious = QAction("Pre&vious", self, shortcut=QKeySequence.PreviousChild, statusTip="Move the focus to the previous window", triggered=self.mdiArea.activatePreviousSubWindow)

        self.actSeparator = QAction(self)
        self.actSeparator.setSeparator(True)

        # Recalcul GLOBAL : simple bouton triangle vert (play).
        self.actRecalcAll = QAction(
            self._make_play_icon(), "Simuler", self,
            shortcut=QKeySequence("F5"),
            statusTip="Simulation stationnaire ; le moteur est choisi selon la scène "
                      "(solveur nodal pour un réseau hydraulique, moteur historique "
                      "sinon)",
            triggered=self.onRecalcAll,
        )

        # Second moteur (2026-09-24) : solveur NODAL des reseaux hydrauliques
        # (mailles, pompes en parallele, clapets, regulateurs). « Simuler »
        # garde le moteur historique ; les deux boutons coexistent.
        self.actRecalcNodal = QAction(
            "Forcer le solveur nodal", self,
            shortcut=QKeySequence("Shift+F5"),
            statusTip="Résoudre le réseau hydraulique par le solveur nodal "
                      "(mailles, pompes en parallèle, clapets, régulateurs)",
            triggered=self.onRecalcNodal,
        )

        # TAValveOptim (12/11/2026) : reglage CONSEILLE des vannes TA. Il ne
        # modifie aucun reglage ; l'utilisateur applique ou non.
        self.actTAValveOptim = QAction(
            "Optimiser les vannes TA (TAValveOptim)…", self,
            statusTip="Calculer le réglage (tours) des vannes TA qui portent un débit "
                      "visé, pour le fonctionnement courant. Conseil seulement : "
                      "aucun réglage n'est modifié",
            triggered=self.onTAValveOptim,
        )

        # Simulation TEMPORELLE (2026-09-24) : baches a niveau variable,
        # pompes regulees sur niveau -- HydraulicNetwork.simulate.
        self.actSimulateTime = QAction(
            "Simulation temporelle…", self,
            statusTip="Simuler l'évolution dans le temps : niveaux des bâches, pompes "
                      "régulées sur niveau, régulateurs PID (capteur -> vanne)",
            triggered=self.onSimulateTime,
        )
        # Rouvrir la fenetre de resultats de la DERNIERE simulation temporelle
        # (elle ne bloque plus l'IHM et peut etre fermee puis rouverte).
        self.actTimeResults = QAction(
            "Résultats temporels", self,
            statusTip="Rouvrir les courbes de la dernière simulation temporelle "
                      "(l'historique de chaque nœud est dans son onglet Résultats)",
            triggered=self.onShowTimeResults,
        )

        # Coup de belier (2026-09-24) : fermeture d'une vanne, methode des
        # caracteristiques (transient.py, valide contre Frelin BM 4 176).
        self.actWaterHammer = QAction(
            "Coup de bélier…", self,
            statusTip="Calculer le coup de bélier provoqué par la fermeture d'une vanne",
            triggered=self.onWaterHammer,
        )

        # Tableau des courants (2026-11-09) : une ligne par sortie raccordee,
        # etat lu sans recalcul, mis a jour a chaque fin de simulation.
        self.actStreamTable = QAction(
            "Tableau des courants", self,
            shortcut=QKeySequence("F6"),
            statusTip="Lister les courants de la scène (débit, P, h, T, titre) ; "
                      "copie et export CSV",
            triggered=self.onStreamTable,
        )

        # Arrangement automatique et cadrage (2026-11-10).
        self.actArrange = QAction(
            self._make_arrange_icon(), "Arranger", self,
            shortcut=QKeySequence("Ctrl+L"),
            statusTip="Ranger les nœuds selon leurs branchements, de gauche à "
                      "droite, sans écarts inutiles, puis cadrer le schéma "
                      "(Ctrl+Z pour annuler)",
            triggered=self.onArrangeScene,
        )
        self.actFitView = QAction(
            "Cadrer", self,
            shortcut=QKeySequence("Ctrl+0"),
            statusTip="Afficher tout le schéma à l'écran, sans déplacer les nœuds",
            triggered=self.onFitView,
        )

        self.actAbout = QAction("À &propos", self, statusTip="Présentation de PyqtSimulator et contact", triggered=self.about)
        self.actContact = QAction(
            "Envoyer une correction ou une suggestion…", self,
            statusTip="Écrire à %s" % CONTACT_EMAIL,
            triggered=self.onContact)
        self.actSceneDepuisSchema = QAction(
            "Proposer une scène depuis un schéma…", self,
            statusTip="Lire un schéma SVG, PDF ou image et proposer la scène qui le modélise",
            triggered=self.onSceneDepuisSchema)
        self.actExportSceneSvg = QAction(
            "Exporter la scène en SVG…",
            self,
            statusTip="Exporter le schéma courant en SVG (vectoriel)",
            triggered=self.onExportSceneSvg,
        )
        self.actExportScenePng = QAction(
            "Exporter le rendu en PNG…",
            self,
            statusTip="Exporter le rendu visuel courant en PNG (fidèle à l'écran)",
            triggered=self.onExportScenePng,
        )
        if QSvgGenerator is None:
            self.actExportSceneSvg.setEnabled(False)
            self.actExportSceneSvg.setStatusTip("QtSvg indisponible: export SVG désactivé")
        self.actShowSymbolNameLabels = QAction(
            "Afficher les étiquettes sous les symboles",
            self,
            checkable=True,
            checked=bool(self.pref_show_symbol_name_labels),
            statusTip="Afficher ou masquer le nom sous les symboles des éléments",
            triggered=self.onToggleSymbolNameLabels,
        )

    def getCurrentNodeEditorWidget(self):
        """ we're returning NodeEditorWidget here... """
        activeSubWindow = self.mdiArea.activeSubWindow()
        if activeSubWindow:
            return activeSubWindow.widget()
        return None

    def onFileNew(self):
        try:
            subwnd = self.createMdiChild()
            subwnd.widget().fileNew()
            subwnd.show()
        except Exception as e: dumpException(e)


    def onFileOpen(self):
        fnames, filter = QFileDialog.getOpenFileNames(self, 'Open graph from file', self.getFileDialogDirectory(), self.getFileDialogFilter())

        try:
            for fname in fnames:
                if fname:
                    existing = self.findMdiChild(fname)
                    if existing:
                        self.mdiArea.setActiveSubWindow(existing)
                    else:
                        # we need to create new subWindow and open the file
                        nodeeditor = CalculatorSubWindow()
                        if nodeeditor.fileLoad(fname):
                            self.statusBar().showMessage("File %s loaded" % fname, 5000)
                            nodeeditor.setTitle()
                            subwnd = self.createMdiChild(nodeeditor)
                            subwnd.show()
                            self._showOpenDeferred(nodeeditor)
                            self._add_recent_file(fname)
                        else:
                            nodeeditor.close()
        except Exception as e: dumpException(e)


    # ------------------------------------------------------------------
    # Fichiers récents : accès rapide aux derniers schémas ouverts/enregistrés
    # ------------------------------------------------------------------
    RECENT_FILES_MAX = 12

    def _recent_files(self):
        settings = QSettings(self.name_company, self.name_product)
        value = settings.value("recentFiles", [])
        if value is None:
            return []
        if isinstance(value, str):
            value = [value]
        return [f for f in value if isinstance(f, str)]

    def _save_recent_files(self, files):
        QSettings(self.name_company, self.name_product).setValue("recentFiles", files)

    def _add_recent_file(self, fname):
        if not fname:
            return
        target = os.path.abspath(fname)
        files = [f for f in self._recent_files() if os.path.abspath(f) != target]
        files.insert(0, target)
        del files[self.RECENT_FILES_MAX:]
        self._save_recent_files(files)
        self.updateRecentFilesMenu()

    def updateRecentFilesMenu(self):
        menu = getattr(self, "recentFilesMenu", None)
        if menu is None:
            return
        menu.clear()
        files = self._recent_files()
        # purge les fichiers qui n'existent plus sur le disque
        present = [f for f in files if os.path.exists(f)]
        if present != files:
            self._save_recent_files(present)
            files = present
        if not files:
            act = menu.addAction("(aucun fichier récent)")
            act.setEnabled(False)
            return
        for i, f in enumerate(files):
            act = menu.addAction("&%d  %s" % (i + 1, os.path.basename(f)))
            act.setStatusTip(f)
            act.triggered.connect(lambda checked=False, path=f: self.openRecentFile(path))
        menu.addSeparator()
        clear = menu.addAction("Effacer la liste")
        clear.triggered.connect(self.clearRecentFiles)

    def clearRecentFiles(self):
        self._save_recent_files([])
        self.updateRecentFilesMenu()

    # ------------------------------------------------------------------
    # Exemples fournis (dossier PyqtSimulator/json embarqué dans le paquet)
    # ------------------------------------------------------------------
    #: fichiers .json présents mais qui ne sont pas des schémas ouvrables
    _EXAMPLES_EXCLUDE = {"parity_baseline.json"}

    def _examples_dir(self):
        for candidate in self._candidate_examples_dirs():
            if candidate.is_dir():
                return str(candidate)
        # Aucun dossier d'exemples disponible: retourner la priorite package.
        return str(self._candidate_examples_dirs()[0])

    def updateExamplesMenu(self):
        menu = getattr(self, "examplesMenu", None)
        if menu is None:
            return
        menu.clear()
        root = Path(self._examples_dir())
        classes = self._populateClassifiedExamples(menu, root)
        if classes:
            if any(p.stem not in classes for p in self._example_files(root)):
                self._populateExamplesMenu(menu.addMenu(NON_CLASSES), root, classes)
        elif not self._populateExamplesMenu(menu, root):
            act = menu.addAction("(aucun exemple)")
            act.setEnabled(False)

    def _example_files(self, root):
        """Scènes ouvrables sous ``root`` (sans suivre les liens de dossiers)."""
        return [Path(d) / f for d, _dirs, noms in os.walk(str(root)) for f in noms
                if f.lower().endswith(".json") and f not in self._EXAMPLES_EXCLUDE]

    def _addExampleAction(self, menu, path):
        full = str(path.resolve())
        action = menu.addAction(path.stem.replace("&", "&&"))
        action.setStatusTip(full)
        action.triggered.connect(
            lambda checked=False, path=full: self.openRecentFile(path)
        )

    def _populateClassifiedExamples(self, menu, root):
        """Menu par métier (``exemples_classement``) ; rend les noms des scènes placées."""
        fichiers = {p.stem: p for p in self._example_files(root)}
        familles, places = {}, set()
        for famille, sous, scenes in CLASSEMENT:
            presentes = [s for s in scenes if s in fichiers]
            if not presentes:
                continue
            if famille not in familles:
                familles[famille] = menu.addMenu(famille)
            cible = familles[famille].addMenu(sous) if sous else familles[famille]
            for scene in presentes:
                self._addExampleAction(cible, fichiers[scene])
            places.update(presentes)
        return places

    def _populateExamplesMenu(self, menu, directory, exclure=()):
        """Mirror recursively the on-disk examples tree into a QMenu, sans les
        scènes ``exclure`` ni les dossiers qui n'en contiennent pas d'autres."""
        try:
            entries = sorted(
                directory.iterdir(),
                key=lambda path: (not path.is_dir(), path.name.casefold()),
            )
        except OSError:
            return False

        added = False
        for entry in entries:
            # Do not follow directory links: an examples symlink could create a
            # cycle or escape the packaged examples tree.
            if entry.is_dir() and not entry.is_symlink():
                if exclure and all(p.stem in exclure for p in self._example_files(entry)):
                    continue
                submenu = menu.addMenu(entry.name)
                if not self._populateExamplesMenu(submenu, entry, exclure):
                    empty = submenu.addAction("(aucun exemple)")
                    empty.setEnabled(False)
                added = True
                continue
            if (
                not entry.is_file()
                or entry.suffix.lower() != ".json"
                or entry.name in self._EXAMPLES_EXCLUDE
                or entry.stem in exclure
            ):
                continue
            self._addExampleAction(menu, entry)
            added = True
        return added

    def _showOpenDeferred(self, nodeeditor):
        """Affiche « ouverte sans calcul » : l'etat « deferred » est emis pendant
        fileLoad, avant que la sous-fenetre ne soit reliee a la fenetre."""
        msg = getattr(nodeeditor, "openDeferredMessage", None)
        if msg:
            self._onCalculationStateChanged(nodeeditor, {"state": "deferred", "message": msg})

    def openRecentFile(self, fname):
        if not os.path.exists(fname):
            QMessageBox.warning(self, "Fichier introuvable",
                                "Ce fichier n'existe plus :\n%s" % fname)
            self._save_recent_files(
                [f for f in self._recent_files() if os.path.abspath(f) != os.path.abspath(fname)])
            self.updateRecentFilesMenu()
            return
        try:
            existing = self.findMdiChild(fname)
            if existing:
                self.mdiArea.setActiveSubWindow(existing)
            else:
                nodeeditor = CalculatorSubWindow()
                if nodeeditor.fileLoad(fname):
                    self.statusBar().showMessage("File %s loaded" % fname, 5000)
                    nodeeditor.setTitle()
                    subwnd = self.createMdiChild(nodeeditor)
                    subwnd.show()
                    self._showOpenDeferred(nodeeditor)
                else:
                    nodeeditor.close()
            self._add_recent_file(fname)
        except Exception as e:
            dumpException(e)

    def onFileSave(self):
        result = super().onFileSave()
        active = self.getCurrentNodeEditorWidget()
        if result and active is not None and getattr(active, "filename", None):
            self._add_recent_file(active.filename)
        return result

    def onFileSaveAs(self):
        result = super().onFileSaveAs()
        active = self.getCurrentNodeEditorWidget()
        if result and active is not None and getattr(active, "filename", None):
            self._add_recent_file(active.filename)
        return result

    def _current_export_basepath(self, suffix):
        active = self.getCurrentNodeEditorWidget()
        base_dir = self.getFileDialogDirectory()
        default_name = "simulation"
        if active is not None:
            filename = getattr(active, "filename", "") or ""
            if filename:
                base_dir = os.path.dirname(filename) or base_dir
                default_name = os.path.splitext(os.path.basename(filename))[0]
        return os.path.join(base_dir, default_name + suffix)

    def _active_scene_and_view(self):
        editor = self.getCurrentNodeEditorWidget()
        if editor is None:
            return None, None, None
        scene = getattr(editor, "scene", None)
        gr_scene = getattr(scene, "grScene", None) if scene is not None else None
        if gr_scene is None:
            return editor, None, None
        views = gr_scene.views()
        view = views[0] if views else None
        return editor, gr_scene, view

    def onExportSceneSvg(self):
        if QSvgGenerator is None:
            QMessageBox.warning(
                self,
                "Export SVG",
                "QtSvg n'est pas disponible dans cet environnement.",
            )
            return

        _, gr_scene, _ = self._active_scene_and_view()
        if gr_scene is None:
            QMessageBox.information(self, "Export SVG", "Aucune scène active à exporter.")
            return

        default_path = self._current_export_basepath("_scene.svg")
        out_path, _ = QFileDialog.getSaveFileName(
            self,
            "Exporter la scène en SVG",
            default_path,
            "Fichier SVG (*.svg)",
        )
        if not out_path:
            return
        if not out_path.lower().endswith(".svg"):
            out_path += ".svg"

        from PyqtSimulator.scene_export import export_scene_svg
        export_scene_svg(gr_scene, out_path)

        self.statusBar().showMessage("SVG exporté: %s" % out_path, 6000)

    def onExportScenePng(self):
        _, gr_scene, view = self._active_scene_and_view()
        if gr_scene is None:
            QMessageBox.information(self, "Export PNG", "Aucune scène active à exporter.")
            return

        default_path = self._current_export_basepath("_ui.png")
        out_path, _ = QFileDialog.getSaveFileName(
            self,
            "Exporter le rendu en PNG",
            default_path,
            "Image PNG (*.png)",
        )
        if not out_path:
            return
        if not out_path.lower().endswith(".png"):
            out_path += ".png"

        # Export le rendu tel qu'affiché à l'écran (UI fidèle), puis fallback sur
        # rendu de la scène complète si la vue n'est pas disponible.
        image_saved = False
        if view is not None:
            pix = view.grab()
            if not pix.isNull():
                image_saved = bool(pix.save(out_path, "PNG"))

        if not image_saved:
            source = gr_scene.itemsBoundingRect()
            if not source.isValid() or source.isNull():
                source = gr_scene.sceneRect()
            source = source.adjusted(-24, -24, 24, 24)
            width = max(1, int(round(source.width())))
            height = max(1, int(round(source.height())))
            img = QImage(width, height, QImage.Format_ARGB32_Premultiplied)
            img.fill(Qt.transparent)
            painter = QPainter(img)
            painter.setRenderHint(QPainter.Antialiasing, True)
            gr_scene.render(painter, QRectF(0, 0, width, height), source, Qt.KeepAspectRatio)
            painter.end()
            image_saved = bool(img.save(out_path, "PNG"))

        if image_saved:
            self.statusBar().showMessage("PNG exporté: %s" % out_path, 6000)
        else:
            QMessageBox.warning(self, "Export PNG", "Échec de l'export PNG.")


    def about(self):
        QMessageBox.about(
            self, "À propos de PyqtSimulator",
            "<b>PyqtSimulator</b> est l'interface graphique de la librairie EnergySystemModels.<br><br>"
            "Une correction ou une suggestion ? Écrivez à "
            "<a href='mailto:{0}'>{0}</a>.<br><br>"
            "Éditeur de nœuds : NodeEditor, "
            "<a href='https://www.blenderfreak.com/'>www.BlenderFreak.com</a>".format(CONTACT_EMAIL))

    @staticmethod
    def _contact_url():
        url = QUrl("mailto:" + CONTACT_EMAIL)
        query = QUrlQuery()
        query.addQueryItem("subject", "PyqtSimulator : correction ou suggestion")
        url.setQuery(query)
        return url

    def onContact(self):
        """Ouvre un mail prérempli ; sans messagerie installée, affiche l'adresse."""
        if not QDesktopServices.openUrl(self._contact_url()):
            QMessageBox.information(
                self, "Correction ou suggestion",
                "Aucune messagerie n'a pu être ouverte. Écrivez à %s." % CONTACT_EMAIL)

    def createMenus(self):
        super().createMenus()

        # Sous-menu "Fichiers récents" inséré juste après "Ouvrir"
        self.recentFilesMenu = QMenu("Fichiers récents", self)
        self.fileMenu.insertMenu(self.actSave, self.recentFilesMenu)
        self.updateRecentFilesMenu()
        self.fileMenu.aboutToShow.connect(self.updateRecentFilesMenu)

        # Sous-menu "Exemples" : ouvre en un clic une scène livrée, classée par métier
        self.examplesMenu = QMenu("Exemples", self)
        self.fileMenu.insertMenu(self.actSave, self.examplesMenu)
        self.fileMenu.insertAction(self.actSave, self.actSceneDepuisSchema)
        self.fileMenu.insertSeparator(self.actSave)
        self.updateExamplesMenu()
        self.examplesMenu.aboutToShow.connect(self.updateExamplesMenu)

        self.fileMenu.insertSeparator(self.actSave)
        self.fileMenu.insertAction(self.actSave, self.actExportSceneSvg)
        self.fileMenu.insertAction(self.actSave, self.actExportScenePng)

        self.fileMenu.addSeparator()
        self.fileMenu.addAction(self.actShowSymbolNameLabels)

        self.simulationMenu = self.menuBar().addMenu("&Simulation")
        for act in (self.actRecalcAll, self.actRecalcNodal, None,
                    self.actTAValveOptim, None,
                    self.actSimulateTime, self.actTimeResults, self.actWaterHammer,
                    None, self.actStreamTable):
            if act is None:
                self.simulationMenu.addSeparator()
            else:
                self.simulationMenu.addAction(act)
        self.simulationMenu.aboutToShow.connect(self.updateSimulationActions)

        self.windowMenu = self.menuBar().addMenu("&Window")
        self.updateWindowMenu()
        self.windowMenu.aboutToShow.connect(self.updateWindowMenu)

        self.menuBar().addSeparator()

        self.helpMenu = self.menuBar().addMenu("&Help")
        self.helpMenu.addAction(self.actContact)
        self.helpMenu.addAction(self.actAbout)

        self.editMenu.aboutToShow.connect(self.updateEditMenu)
        self.editMenu.addSeparator()
        self.editMenu.addAction(self.actArrange)
        self.editMenu.addAction(self.actFitView)

    def updateMenus(self):
        # print("update Menus")
        active = self.getCurrentNodeEditorWidget()
        hasMdiChild = (active is not None)

        self.actSave.setEnabled(hasMdiChild)
        self.actSaveAs.setEnabled(hasMdiChild)
        self.actClose.setEnabled(hasMdiChild)
        self.actCloseAll.setEnabled(hasMdiChild)
        self.actTile.setEnabled(hasMdiChild)
        self.actCascade.setEnabled(hasMdiChild)
        self.actNext.setEnabled(hasMdiChild)
        self.actPrevious.setEnabled(hasMdiChild)
        self.actSeparator.setVisible(hasMdiChild)

        self.updateEditMenu()

    def updateEditMenu(self):
        try:
            # print("update Edit Menu")
            active = self.getCurrentNodeEditorWidget()
            hasMdiChild = (active is not None)

            self.actPaste.setEnabled(hasMdiChild)

            self.actCut.setEnabled(hasMdiChild and active.hasSelectedItems())
            self.actCopy.setEnabled(hasMdiChild and active.hasSelectedItems())
            self.actDelete.setEnabled(hasMdiChild and active.hasSelectedItems())

            self.actUndo.setEnabled(hasMdiChild and active.canUndo())
            self.actRedo.setEnabled(hasMdiChild and active.canRedo())
        except Exception as e: dumpException(e)



    def updateWindowMenu(self):
        self.windowMenu.clear()

        toolbar_nodes = self.windowMenu.addAction("Nodes Toolbar")
        toolbar_nodes.setCheckable(True)
        toolbar_nodes.triggered.connect(self.onWindowNodesToolbar)
        toolbar_nodes.setChecked(self.nodesDock.isVisible())

        onglets = getattr(self.getCurrentNodeEditorWidget(), "onglets", None)
        for texte, vue in (("Onglet Scène", "scene"), ("Onglet Tracé", "trace")):
            action = self.windowMenu.addAction(texte)
            action.setEnabled(onglets is not None)
            if onglets is not None:
                action.triggered.connect(lambda _c=False, v=vue, o=onglets: o.montrer(v))

        self.windowMenu.addSeparator()

        self.windowMenu.addAction(self.actClose)
        self.windowMenu.addAction(self.actCloseAll)
        self.windowMenu.addSeparator()
        self.windowMenu.addAction(self.actTile)
        self.windowMenu.addAction(self.actCascade)
        self.windowMenu.addSeparator()
        self.windowMenu.addAction(self.actNext)
        self.windowMenu.addAction(self.actPrevious)
        self.windowMenu.addAction(self.actSeparator)

        windows = self.mdiArea.subWindowList()
        self.actSeparator.setVisible(len(windows) != 0)

        for i, window in enumerate(windows):
            child = window.widget()

            text = "%d %s" % (i + 1, child.getUserFriendlyFilename())
            if i < 9:
                text = '&' + text

            action = self.windowMenu.addAction(text)
            action.setCheckable(True)
            action.setChecked(child is self.getCurrentNodeEditorWidget())
            action.triggered.connect(self.windowMapper.map)
            self.windowMapper.setMapping(action, window)

    def onWindowNodesToolbar(self):
        if self.nodesDock.isVisible():
            self.nodesDock.hide()
        else:
            self.nodesDock.show()

    def _make_play_icon(self, size=22):
        """Icône 'play' : triangle vert plein sur fond transparent."""
        pix = QPixmap(size, size)
        pix.fill(Qt.transparent)
        p = QPainter(pix)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#56CE52"))     # vert charte Soberway
        m = size * 0.22
        tri = QPolygonF([
            QPointF(m, m),
            QPointF(size - m, size / 2.0),
            QPointF(m, size - m),
        ])
        p.drawPolygon(tri)
        p.end()
        return QIcon(pix)

    def _createViewToolBar(self):
        """Barre « Affichage » (2026-11-10), DISTINCTE de la barre « Calcul » :
        celle-ci ne porte que les deux boutons de calcul (décision du
        2026-11-09, `test_barre_simuler_unique.py`). « Arranger » range et
        oriente les nœuds puis cadre ; « Cadrer » ne déplace rien."""
        self.viewToolBar = self.addToolBar("Affichage")
        self.viewToolBar.setMovable(False)
        self.arrangeButton = QToolButton(self.viewToolBar)
        self.arrangeButton.setDefaultAction(self.actArrange)
        self.arrangeButton.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        self.viewToolBar.addWidget(self.arrangeButton)
        self.fitButton = QToolButton(self.viewToolBar)
        self.fitButton.setDefaultAction(self.actFitView)
        self.fitButton.setToolButtonStyle(Qt.ToolButtonTextOnly)
        self.viewToolBar.addWidget(self.fitButton)

    def _make_arrange_icon(self, size=22):
        """Icône « arranger » : trois blocs alignés, reliés de gauche à droite."""
        pix = QPixmap(size, size)
        pix.fill(Qt.transparent)
        p = QPainter(pix)
        p.setRenderHint(QPainter.Antialiasing, True)
        couleur = QColor("#8FB8DE")
        p.setPen(QPen(couleur, 1.4))
        u = size / 22.0
        p.drawLine(QPointF(7 * u, 11 * u), QPointF(10 * u, 6 * u))
        p.drawLine(QPointF(7 * u, 11 * u), QPointF(10 * u, 16 * u))
        p.drawLine(QPointF(15 * u, 6 * u), QPointF(17 * u, 11 * u))
        p.drawLine(QPointF(15 * u, 16 * u), QPointF(17 * u, 11 * u))
        p.setPen(Qt.NoPen)
        p.setBrush(couleur)
        for x, y in ((2, 8.5), (10, 3.5), (10, 13.5), (17, 8.5)):
            p.drawRoundedRect(QRectF(x * u, y * u, 5 * u, 5 * u), 1.2 * u, 1.2 * u)
        p.end()
        return QIcon(pix)

    def onSceneDepuisSchema(self):
        """Lit un schéma dessiné et ouvre la scène proposée, NON calculée : ses
        paramètres non lus sont encore ceux par défaut (voir ``schema_import``)."""
        from PyqtSimulator.schema_import.dialogue import DialogueSchema
        dialogue = DialogueSchema(self, self.getFileDialogDirectory())
        if dialogue.exec_() != DialogueSchema.Accepted:
            return None
        return self.creerSceneDepuisSchema(dialogue.schema_corrige(), dialogue.chemin.text())

    def creerSceneDepuisSchema(self, schema, chemin):
        from PyqtSimulator.schema_import.construction import construire
        nodeeditor = CalculatorSubWindow()
        nodeeditor._async_enabled = False
        try:
            noeuds, avertissements = construire(nodeeditor.scene, schema, os.path.basename(chemin))
        except Exception as e:
            dumpException(e)
            nodeeditor.close()
            QMessageBox.warning(self, "Scène depuis un schéma", "Construction impossible :\n%s" % e)
            return None
        finally:
            nodeeditor._async_enabled = True
        nodeeditor.scene.history.storeHistory("Scène proposée depuis un schéma", setModified=True)
        self.createMdiChild(nodeeditor).show()
        nodeeditor.fitSceneInView()
        self._onCalculationStateChanged(nodeeditor, {
            "state": "deferred", "nodes": len(noeuds),
            "message": "Scène proposée (%d nœuds), non calculée : vérifier les paramètres, puis « Simuler »."
                       % len(noeuds)})
        if avertissements:
            boite = QMessageBox(QMessageBox.Information, "Scène proposée",
                                "%d nœuds créés. %d point(s) à vérifier avant de simuler."
                                % (len(noeuds), len(avertissements)), QMessageBox.Ok, self)
            boite.setInformativeText("\n".join("• " + m for m in avertissements[:12])
                                     + ("\n…" if len(avertissements) > 12 else ""))
            boite.setDetailedText("\n".join(avertissements))
            boite.exec_()
        return nodeeditor

    def onArrangeScene(self):
        fenetre = self.getCurrentNodeEditorWidget()
        if fenetre is None or not hasattr(fenetre, "arrangeScene"):
            return
        deplaces = fenetre.arrangeScene()
        self.statusBar().showMessage(
            "Schéma arrangé : %d nœud(s) déplacé(s). Ctrl+Z pour annuler." % deplaces
            if deplaces else "Schéma déjà arrangé : aucun nœud déplacé.", 5000)

    def onFitView(self):
        fenetre = self.getCurrentNodeEditorWidget()
        if fenetre is not None and hasattr(fenetre, "fitSceneInView"):
            fenetre.fitSceneInView()

    def _make_stop_icon(self, size=22):
        pix = QPixmap(size, size)
        pix.fill(Qt.transparent)
        painter = QPainter(pix)
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor("#ff5c5c"))
        margin = size * 0.25
        painter.drawRoundedRect(
            QRectF(margin, margin, size - 2 * margin, size - 2 * margin),
            2,
            2,
        )
        painter.end()
        return QIcon(pix)

    def createToolBars(self):
        """Barre de calcul avec un état persistant et non ambigu."""
        self.mainToolBar = self.addToolBar("Calcul")
        self.mainToolBar.setMovable(False)
        # Deux boutons (2026-11-09) au lieu de six. « Simuler » choisit seul
        # le moteur stationnaire (CalculatorSubWindow.chooseEngine) ; sa fleche
        # donne les etudes qui demandent des parametres (temporel, belier) et
        # le forcage du solveur nodal. « Résultats » regroupe les vues.
        self.simulateMenu = QMenu(self)
        for act in (self.actSimulateTime, self.actWaterHammer, None,
                    self.actTAValveOptim, None,
                    self.actRecalcNodal):
            if act is None:
                self.simulateMenu.addSeparator()
            else:
                self.simulateMenu.addAction(act)
        self.simulateMenu.aboutToShow.connect(self.updateSimulationActions)
        self.simulateButton = QToolButton(self.mainToolBar)
        self.simulateButton.setDefaultAction(self.actRecalcAll)
        self.simulateButton.setMenu(self.simulateMenu)
        self.simulateButton.setPopupMode(QToolButton.MenuButtonPopup)
        self.simulateButton.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        self.simulateButton.setText("Simuler")
        self.mainToolBar.addWidget(self.simulateButton)

        self.resultsMenu = QMenu(self)
        self.resultsMenu.addAction(self.actStreamTable)
        self.resultsMenu.addAction(self.actTimeResults)
        self.resultsMenu.aboutToShow.connect(self.updateSimulationActions)
        self.resultsButton = QToolButton(self.mainToolBar)
        self.resultsButton.setText("Résultats")
        self.resultsButton.setMenu(self.resultsMenu)
        self.resultsButton.setPopupMode(QToolButton.InstantPopup)
        self.resultsButton.setToolButtonStyle(Qt.ToolButtonTextOnly)
        self.mainToolBar.addWidget(self.resultsButton)
        self.mainToolBar.addSeparator()

        self.simulationProgress = QProgressBar(self.mainToolBar)
        # Resting state is determinate so Qt does not keep the busy-animation
        # timer alive while the widget is hidden.
        self.simulationProgress.setRange(0, 1)
        self.simulationProgress.setValue(1)
        self.simulationProgress.setFixedWidth(110)
        self.simulationProgress.setFixedHeight(16)
        self.simulationProgress.setTextVisible(False)
        self.simulationProgressAction = self.mainToolBar.addWidget(
            self.simulationProgress
        )
        self.simulationProgressAction.setVisible(False)

        self.simulationStatus = QLabel("Prêt", self.mainToolBar)
        self.simulationStatus.setMinimumWidth(360)
        self.simulationStatus.setStyleSheet(
            "QLabel { color: #b8c7d9; padding-left: 6px; }"
        )
        self.mainToolBar.addWidget(self.simulationStatus)

        self._simulation_started_at = None
        self._simulation_summary = {}
        self._convergence_history = []
        self._simulation_clock = QTimer(self)
        self._simulation_clock.setInterval(250)
        self._simulation_clock.timeout.connect(self._refreshSimulationClock)

        self._createViewToolBar()

    @staticmethod
    def _engineLabel(engine):
        return {
            "process_backend": "backend isolé",
            "legacy_sliced": "moteur historique",
            "legacy_callback": "callback historique",
            "nodal": "solveur nodal",
            "mixed": "solveur nodal + moteur historique",
            "temporel": "simulation temporelle",
            "belier": "coup de bélier",
        }.get(engine, str(engine or "moteur inconnu"))

    def _refreshSimulationClock(self):
        if self._simulation_started_at is None:
            return
        elapsed = time.perf_counter() - self._simulation_started_at
        engine = self._engineLabel(
            self._simulation_summary.get("engine")
        )
        nodes = self._simulation_summary.get("nodes", "?")
        if self._simulation_summary.get("state") == "progress":
            completed = int(self._simulation_summary.get("completed", 0))
            total = max(1, int(self._simulation_summary.get("total", 1)))
            percent = 100.0 * completed / total
            iteration = self._simulation_summary.get("iteration")
            iteration_text = (
                " · itération %s" % iteration if iteration is not None else ""
            )
            criterion_text = ""
            if self._convergence_history:
                last = self._convergence_history[-1]
                residual = float(last["residual"])
                tolerance = float(last["tolerance"])
                criterion_iteration = last.get("iteration", "?")
                criterion_text = (
                    " · critère ΔP[it. %s] %.3g Pa / tol. %.3g Pa"
                    % (criterion_iteration, residual, tolerance)
                )
            self.simulationStatus.setText(
                "Simulation stationnaire · %s%s · réseau %.1f %% "
                "(%d/%d nœuds)%s · %.1f s"
                % (
                    engine,
                    iteration_text,
                    percent,
                    completed,
                    total,
                    criterion_text,
                    elapsed,
                )
            )
            return
        if self._simulation_summary.get("state") == "convergence":
            residual = float(self._simulation_summary.get("residual") or 0.0)
            tolerance = float(
                self._simulation_summary.get("tolerance") or 0.0
            )
            iteration = self._simulation_summary.get("iteration", "?")
            criterion = self._simulation_summary.get("criterion", "")
            if criterion == "boundary_pressure_residual_pa":
                criterion_label = "critère ΔP"
                unit = " Pa"
            else:
                criterion_label = "résidu normalisé"
                unit = ""
            history = self._convergence_history
            evolution = " → ".join(
                "%.3g" % float(item["residual"])
                for item in history[-4:]
            )
            reduction = ""
            if len(history) >= 2 and residual > 0.0:
                previous = float(history[-2]["residual"])
                reduction = " · réduction ×%.3g" % (previous / residual)
            self.simulationStatus.setText(
                "Convergence · %s · itération %s · %s "
                "%s%s · tolérance %.3g%s%s · %.1f s"
                % (
                    engine,
                    iteration,
                    criterion_label,
                    evolution,
                    unit,
                    tolerance,
                    unit,
                    reduction,
                    elapsed,
                )
            )
            return
        self.simulationStatus.setText(
            "Simulation stationnaire en cours · %s · %s nœuds · %.1f s"
            % (engine, nodes, elapsed)
        )

    def _onCalculationStateChanged(self, editor, details):
        if editor is not self.getCurrentNodeEditorWidget():
            return
        details = dict(details or {})
        state = details.get("state")
        self._simulation_summary = details
        if state == "running":
            self._simulation_started_at = time.perf_counter()
            self._convergence_history = []
            self.simulationProgress.setRange(0, 0)
            self.simulationProgressAction.setVisible(True)
            self.simulationProgress.show()
            self.actRecalcAll.setEnabled(True)
            self.actRecalcAll.setText("Arrêter")
            self.actRecalcAll.setIcon(self._make_stop_icon())
            self.actRecalcAll.setStatusTip("Arrêter immédiatement le calcul")
            self.simulateButton.setText("Arrêter")
            self.simulationStatus.setStyleSheet(
                "QLabel { color: #f5c542; font-weight: bold; padding-left: 6px; }"
            )
            self._simulation_clock.start()
            self._refreshSimulationClock()
            return
        if state == "progress":
            completed = max(0, int(details.get("completed", 0)))
            total = max(1, int(details.get("total", 1)))
            self.simulationProgress.setRange(0, total)
            self.simulationProgress.setValue(min(completed, total))
            self._refreshSimulationClock()
            return
        if state == "convergence":
            self._convergence_history.append({
                "iteration": details.get("iteration"),
                "residual": float(details.get("residual") or 0.0),
                "tolerance": float(details.get("tolerance") or 0.0),
            })
            self.simulationProgress.setRange(0, 1)
            self.simulationProgress.setValue(1)
            details["history"] = tuple(self._convergence_history)
            self._simulation_summary = details
            self._refreshSimulationClock()
            self.simulationStatus.setToolTip(
                "\n".join(
                    "Itération %s : résidu %.9g (tolérance %.9g)"
                    % (
                        item["iteration"],
                        item["residual"],
                        item["tolerance"],
                    )
                    for item in self._convergence_history
                )
            )
            return
        if state == "deferred":
            # grande scene ouverte sans calcul (calc_sub_window.fileLoad)
            self.simulationStatus.setText(details.get("message", "Calcul non lancé"))
            self.simulationStatus.setToolTip(details.get("message", ""))
            self.simulationStatus.setStyleSheet(
                "QLabel { color: #f5c542; font-weight: bold; padding-left: 6px; }"
            )
            self.statusBar().showMessage(details.get("message", ""), 10000)
            return
        if state == "fallback":
            self.simulationStatus.setText(
                "Backend non convergé · reprise avec le moteur historique…"
            )
            self.simulationStatus.setToolTip(details.get("message", ""))
            return
        if state == "cancelled":
            self._simulation_clock.stop()
            self._simulation_started_at = None
            self.simulationProgress.setRange(0, 1)
            self.simulationProgress.setValue(0)
            self.simulationProgress.hide()
            self.simulationProgressAction.setVisible(False)
            self.actRecalcAll.setEnabled(True)
            self.actRecalcAll.setText("Simuler")
            self.actRecalcAll.setIcon(self._make_play_icon())
            self.actRecalcAll.setStatusTip(
                "Lancer une simulation stationnaire"
            )
            self.simulateButton.setText("Simuler")
            self.simulationStatus.setText("Calcul arrêté par l’utilisateur")
            self.simulationStatus.setStyleSheet(
                "QLabel { color: #ff9f43; font-weight: bold; padding-left: 6px; }"
            )
            self.statusBar().showMessage(
                "Calcul arrêté — aucun résultat partiel appliqué", 5000
            )
            return
        if state != "finished":
            return

        self._simulation_clock.stop()
        self._simulation_started_at = None
        self.simulationProgress.setRange(0, 1)
        self.simulationProgress.setValue(1)
        self.simulationProgress.hide()
        self.simulationProgressAction.setVisible(False)
        self.actRecalcAll.setEnabled(True)
        self.actRecalcAll.setText("Simuler")
        self.actRecalcAll.setIcon(self._make_play_icon())
        self.actRecalcAll.setStatusTip(
            "Lancer une simulation stationnaire"
        )
        self.simulateButton.setText("Simuler")

        iterations = details.get("iterations", 0)
        duration = float(details.get("duration_s") or 0.0)
        engine = self._engineLabel(details.get("engine"))
        converged = details.get("converged")
        # Pas de defaut optimiste : une clef absente veut dire « pas de
        # diagnostic », donc None, donc « non verifiee ».
        physical_ok = details.get("physical_ok")
        pressure_residual = details.get("boundary_pressure_residual")
        # Constats de l'analyse de scene (2026-11-09) : leur nombre dans la
        # barre, leur detail dans l'infobulle (deja dans `message`).
        constats = len(details.get("analysis") or ())
        suffixe = (" · %d constat(s) d'analyse — survoler pour le détail" % constats
                   if constats else "")
        if converged is False:
            # Un echec MESURE se dit en rouge, meme sans diagnostic physique :
            # avant le 2026-11-09, un echec du moteur historique (physical_ok
            # None) tombait dans la branche grise « Terminé ».
            text = ("Non convergé ✗ · %s · %d itération(s) · %.2f s"
                    % (engine, iterations, duration))
            self.simulationStatus.setText(text + suffixe)
            self.simulationStatus.setStyleSheet(
                "QLabel { color: #ff5c5c; font-weight: bold; padding-left: 6px; }"
            )
            self.simulationStatus.setToolTip(details.get("message", ""))
            self.statusBar().showMessage(text + suffixe)
            return
        if details.get("status") == "unknown" or converged is None:
            # Invariant n.3 : ni ✓ vert (rien ne prouve la convergence) ni
            # ✗ rouge (rien ne prouve la divergence non plus).
            text = (
                "Terminé · convergence non mesurée · %s · %d passe(s) · %.2f s"
                % (engine, iterations, duration)
            )
            self.simulationStatus.setText(text + suffixe)
            self.simulationStatus.setStyleSheet(
                "QLabel { color: #9aa0a6; font-weight: bold; padding-left: 6px; }"
            )
            self.simulationStatus.setToolTip(details.get("message", ""))
            self.statusBar().showMessage(text + suffixe)
            return
        converged = bool(converged)
        if physical_ok is None:
            # Le solveur n'a produit aucun diagnostic : la coherence physique
            # n'a pas ete verifiee. Ne pas l'affirmer (✓) ni la nier (⚠).
            text = (
                "Terminé · %s · %d itération(s) · %.2f s · cohérence physique "
                "non vérifiée" % (engine, iterations, duration)
            )
            if pressure_residual is not None:
                text += " · résidu ΔP %.3g Pa" % pressure_residual
            self.simulationStatus.setText(text + suffixe)
            self.simulationStatus.setStyleSheet(
                "QLabel { color: #9aa0a6; font-weight: bold; padding-left: 6px; }"
            )
            self.simulationStatus.setToolTip(details.get("message", ""))
            self.statusBar().showMessage(text + suffixe)
            return
        physical_ok = bool(physical_ok)
        if converged and physical_ok:
            text = (
                "Terminé ✓ · %s · %d itération(s) · %.2f s"
                % (engine, iterations, duration)
            )
            if pressure_residual is not None:
                text += " · résidu ΔP %.3g Pa" % pressure_residual
            color = "#56ce52"
        elif converged:
            text = (
                "Terminé avec incohérence physique ⚠ · %d itération(s) · %.2f s"
                % (iterations, duration)
            )
            if pressure_residual is not None:
                text += " · résidu ΔP %.3g Pa" % pressure_residual
            color = "#ff9f43"
        else:
            text = (
                "Non convergé ✗ · %s · %d itération(s) · %.2f s"
                % (engine, iterations, duration)
            )
            color = "#ff5c5c"
        self.simulationStatus.setText(text + suffixe)
        self.simulationStatus.setStyleSheet(
            "QLabel { color: %s; font-weight: bold; padding-left: 6px; }"
            % color
        )
        self.simulationStatus.setToolTip(details.get("message", ""))
        self.statusBar().showMessage(text + suffixe)

    def onRecalcAll(self):
        """Start a calculation, or stop the active one."""
        current = self.getCurrentNodeEditorWidget()
        runtime_logger.info(
            "simulate_clicked current_widget=%s scene_nodes=%s running=%s",
            type(current).__name__ if current is not None else None,
            len(getattr(getattr(current, "scene", None), "nodes", []))
            if current is not None else None,
            bool(getattr(current, "_calc_running", False)) if current is not None else False,
        )
        if current is None or not hasattr(current, "recalcAll"):
            runtime_logger.warning(
                "simulate_rejected reason=no_active_scene"
            )
            self.statusBar().showMessage("Aucune scène active à recalculer", 3000)
            return
        if getattr(current, "_calc_running", False):
            runtime_logger.info("simulate_clicked action=cancel_running")
            if current.cancelCalculation():
                return
        # calcul nodal dans un fil de fond : barre de progression animée,
        # interface cliquable pendant le calcul (16/11/2026)
        lancer = getattr(current, "simulateInBackground", None) or current.simulate
        lancer()
        runtime_logger.info(
            "simulate_triggered scene_nodes=%d", len(current.scene.nodes)
        )

    @staticmethod
    def taValveOptimText(report):
        """Tableau lisible du rapport TAValveOptim (boîte de dialogue)."""
        lignes = ["%-28s %9s %9s %8s %8s %9s %9s" % (
            "vanne", "visé m³/h", "actuel", "tours", "conseil", "obtenu", "écart")]
        for v in report["valves"].values():
            note = v.get("limit") or ("grande ouverte" if v.get("fully_open") else "")
            if v.get("index"):
                note = ("circuit défavorisé " + note).strip()
            lignes.append("%-28s %9.2f %9.2f %8.2f %8.1f %9.2f %+8.1f%%  %s" % (
                str(v["title"])[:28], v["target_m3h"], v["current_flow_m3h"],
                v["current_turns"], v["turns"], v["flow_m3h"], 100.0 * v["error"], note))
        lignes.append("")
        lignes.append("Écart maximal : %.1f %% aujourd'hui, %.1f %% avec le réglage conseillé."
                      % (100.0 * report["current_max_error"], 100.0 * report["max_error"]))
        e0, e1 = report["energy"]["current"], report["energy"]["recommended"]

        def kw(x):
            return "-" if x is None else "%.1f kW" % (x / 1e3)

        lignes.append("%-34s %14s %14s" % ("", "actuel", "conseillé"))
        lignes.append("%-34s %10.2f bar %10.2f bar" % (
            "Σ pertes de charge des vannes TA", e0["valve_dp_Pa"] / 1e5, e1["valve_dp_Pa"] / 1e5))
        for nom, cle in (("Puissance dissipée dans les vannes", "valve_loss_W"),
                         ("Puissance hydraulique des pompes", "pump_hydraulic_W"),
                         ("Puissance à l'arbre des pompes", "pump_shaft_W"),
                         ("Puissance électrique des pompes", "pump_electrical_W")):
            lignes.append("%-34s %14s %14s" % (nom, kw(e0.get(cle)), kw(e1.get(cle))))
        head = report.get("excess_head_Pa")
        principale = report.get("partner")
        if principale is not None:
            lignes.append("Vanne principale « %s » : %.2f tours actuels, %.1f conseillés ; elle "
                          "reprend %.2f bar d'excès — c'est le surdimensionnement de la pompe."
                          % (principale["title"], principale["current_turns"],
                             principale["turns"], (head or 0.0) / 1e5))
        elif head is not None:
            lignes.append("Pression en trop : %.2f bar. La pression disponible pourrait baisser "
                          "d'autant sans déséquilibrer (≈ %s hydrauliques si la baisse se fait "
                          "en amont de toutes les vannes)."
                          % (head / 1e5, kw(report.get("recoverable_power_W"))))
        lignes.append("Optimum : %s." % report.get("citation", ""))
        lignes.append("Conseil seulement : aucun réglage n'a été modifié.")
        return "\n".join(lignes)

    def onTAValveOptim(self):
        """TAValveOptim : calcule et AFFICHE le réglage conseillé des vannes TA.
        Ne modifie rien."""
        current = self.getCurrentNodeEditorWidget()
        if current is None or not hasattr(current, "optimizeTAValves"):
            self.statusBar().showMessage("Aucune scène active", 3000)
            return
        try:
            report = current.optimizeTAValves()
        except Exception as exc:
            QMessageBox.warning(self, "TAValveOptim", str(exc))
            return
        box = QMessageBox(self)
        box.setWindowTitle("TAValveOptim — réglage conseillé des vannes TA")
        box.setIcon(QMessageBox.Information)
        box.setText("<pre>%s</pre>" % self.taValveOptimText(report))
        box.exec_()

    def onRecalcNodal(self):
        """Resout la scene courante par le solveur nodal (second bouton)."""
        current = self.getCurrentNodeEditorWidget()
        runtime_logger.info(
            "simulate_nodal_clicked current_widget=%s",
            type(current).__name__ if current is not None else None,
        )
        if current is None or not hasattr(current, "recalcNodal"):
            self.statusBar().showMessage("Aucune scène active à recalculer", 3000)
            return
        if getattr(current, "_calc_running", False):
            self.statusBar().showMessage(
                "Un calcul est déjà en cours : l'arrêter d'abord", 3000)
            return
        current.recalcNodal()

    def onSimulateTime(self):
        """Demande la duree et le pas, lance la simulation temporelle, puis
        affiche niveaux, puissances, energie et evenements."""
        current = self.getCurrentNodeEditorWidget()
        if current is None or not hasattr(current, "simulateTime"):
            self.statusBar().showMessage("Aucune scène active", 3000)
            return
        # Une regulation PID se joue en secondes, une bache en heures : les
        # valeurs proposees suivent le contenu de la scene.
        has_pid = any(getattr(n, "op_code", None) == 910 for n in current.scene.nodes)
        from PyqtSimulator.duree_dialog import demander_duree_et_pas
        choix = demander_duree_et_pas(self, "Simulation temporelle",
                                      (2.0 if has_pid else 6.0, "min" if has_pid else "h"),
                                      (1.0, "s" if has_pid else "min"),
                                      QSettings(self.name_company, self.name_product),
                                      "simulation_temporelle" + ("_pid" if has_pid else ""))
        if choix is None:
            return
        from PyQt5.QtWidgets import QProgressDialog
        attente = QProgressDialog("Simulation temporelle…", "Arrêter", 0, 100, self)
        attente.setWindowModality(Qt.WindowModal)
        attente.setMinimumDuration(800)

        def avancer(i, n):
            attente.setValue(int(100 * i / max(1, n)))
            QApplication.processEvents()
            return not attente.wasCanceled()
        try:
            sim = current.simulateTime(*choix, progress=avancer)
        finally:
            attente.close()
        if sim is None:
            return
        self._showTimeResults(current)

    def onShowTimeResults(self):
        """Rouvre la fenetre de resultats de la derniere simulation temporelle
        de la scene active."""
        current = self.getCurrentNodeEditorWidget()
        if current is None or not self._showTimeResults(current):
            self.statusBar().showMessage(
                "Aucune simulation temporelle dans cette scène : lancer d'abord "
                "« Simulation temporelle »", 4000)

    def _showTimeResults(self, current):
        """Fenetre NON modale (l'IHM reste utilisable, elle se rouvre par
        « Résultats temporels »). Rend False s'il n'y a rien a montrer."""
        last = getattr(current, "_last_time_simulation", None)
        if not last or last[0] is None:
            return False
        sim, tr = last
        from PyqtSimulator.time_simulation_dialog import TimeSimulationDialog
        titles = {str(n.id): n.title for n in current.scene.nodes}
        tank_titles = {name: titles.get(cid, name)
                       for cid, name in (tr.node_of if tr else {}).items()}
        pump_titles = {el.name: titles.get(cid, el.name)
                       for cid, (_, el) in (tr.element_of if tr else {}).items()
                       if hasattr(el, "head_m")}
        old = getattr(self, "_time_results_dialog", None)
        if old is not None:
            try:
                old.close()
            except RuntimeError:
                pass
        if tr is None:
            from PyqtSimulator.time_simulation_dialog import PasAPasDialog
            dlg = PasAPasDialog(sim, self)
        else:
            dlg = TimeSimulationDialog(sim, tank_titles, pump_titles, self)
        dlg.setModal(False)
        self._time_results_dialog = dlg
        dlg.show()
        dlg.raise_()
        return True

    #: op_codes des organes manoeuvrables proposes pour le coup de belier
    WATER_HAMMER_VALVE_OPS = (520, 932, 933, 934, 935, 936, 937, 938, 954)

    #: raison affichee quand une etude ne s'applique pas a la scene
    WHY_NOT_HYDRAULIC = "réservé aux réseaux hydrauliques que le solveur nodal traduit"

    def updateSimulationActions(self):
        """Active les etudes qui ont un sens pour la scene active et dit
        pourquoi les autres sont grisees (infobulle et barre d'etat)."""
        current = self.getCurrentNodeEditorWidget()
        has_scene = current is not None
        covered = False
        if has_scene and hasattr(current, "_nodalCoversScene"):
            try:
                covered = bool(current._nodalCoversScene())
            except Exception:
                covered = False
        has_valve = has_scene and any(
            getattr(n, "op_code", None) in self.WATER_HAMMER_VALVE_OPS
            for n in current.scene.nodes)
        last = getattr(current, "_last_time_simulation", None) if has_scene else None
        has_time = bool(last and last[0] is not None)

        def _set(act, ok, why):
            act.setEnabled(bool(ok))
            tip = act.property("baseTip")
            if tip is None:
                tip = act.statusTip()
                act.setProperty("baseTip", tip)
            act.setStatusTip(tip if ok else "%s — indisponible : %s" % (tip, why))
            act.setToolTip(act.statusTip())

        self.actRecalcAll.setEnabled(has_scene)
        # Une scène non hydraulique se simule pas à pas dès que quelque chose y varie
        # (série, horloge, équipement à mémoire) : même règle que `simulateTime`.
        pourquoi = None
        if has_scene and not covered:
            from PyqtSimulator.simulation_pas_a_pas import raison_grisee
            pourquoi = raison_grisee(current.scene)
        _set(self.actSimulateTime, has_scene and (covered or pourquoi is None),
             "%s ; sinon, %s" % (self.WHY_NOT_HYDRAULIC, pourquoi) if pourquoi else "aucune scène ouverte")
        _set(self.actWaterHammer, covered and has_valve,
             self.WHY_NOT_HYDRAULIC if not covered else "aucune vanne dans la scène")
        _set(self.actRecalcNodal, has_scene, "aucune scène ouverte")
        _set(self.actStreamTable, has_scene, "aucune scène ouverte")
        _set(self.actTimeResults, has_time, "lancer d'abord une simulation temporelle")
        for menu in (getattr(self, "simulateMenu", None), getattr(self, "resultsMenu", None),
                     getattr(self, "simulationMenu", None)):
            if menu is not None:
                menu.setToolTipsVisible(True)

    def onStreamTable(self):
        """Ouvre (ou ramène au premier plan) le tableau des courants de la
        scène active. Fenêtre NON modale, une par scène."""
        current = self.getCurrentNodeEditorWidget()
        if current is None:
            self.statusBar().showMessage("Aucune scène ouverte", 3000)
            return None
        from PyqtSimulator.stream_table_dialog import StreamTableDialog
        dlg = getattr(current, "_stream_table_dialog", None)
        if dlg is not None:
            try:
                dlg.refresh()
                dlg.show()
                dlg.raise_()
                dlg.activateWindow()
                return dlg
            except RuntimeError:  # fenetre detruite
                pass
        dlg = StreamTableDialog(current, self)
        current._stream_table_dialog = dlg
        dlg.show()
        return dlg

    def onWaterHammer(self):
        """Choix de la vanne et des parametres, calcul, puis resultats."""
        current = self.getCurrentNodeEditorWidget()
        if current is None or not hasattr(current, "simulateWaterHammer"):
            self.statusBar().showMessage("Aucune scène active", 3000)
            return
        titles = sorted({n.title for n in current.scene.nodes
                         if getattr(n, "op_code", None) in self.WATER_HAMMER_VALVE_OPS})
        if not titles:
            self.statusBar().showMessage("Aucune vanne dans la scène", 4000)
            return
        title, ok = QInputDialog.getItem(self, "Coup de bélier", "Vanne qui se ferme :",
                                         titles, 0, False)
        if not ok:
            return
        T, ok = QInputDialog.getDouble(self, "Coup de bélier",
                                       "Durée de fermeture (s) :", 2.0, 0.001, 3600.0, 3)
        if not ok:
            return
        c, ok = QInputDialog.getDouble(
            self, "Coup de bélier",
            "Célérité des ondes (m/s) — acier : 1 000 à 1 300 (Frelin, BM 4 176 p.9) :",
            1200.0, 50.0, 1500.0, 0)
        if not ok:
            return
        duration, ok = QInputDialog.getDouble(self, "Coup de bélier",
                                              "Durée simulée (s) :", max(5.0, 3 * T),
                                              0.01, 3600.0, 2)
        if not ok:
            return
        out = current.simulateWaterHammer(title, T, c, duration)
        if out is None:
            return
        from PyqtSimulator.water_hammer_dialog import WaterHammerDialog
        WaterHammerDialog(out, T, c, self).exec_()

    def _onCalculationStarted(self, editor, count):
        if editor is self.getCurrentNodeEditorWidget():
            self.statusBar().showMessage(
                "Calcul en cours… %d nœud(s), interface disponible" % count)

    def _onCalculationFinished(self, editor, passes, converged):
        if editor is not self.getCurrentNodeEditorWidget():
            return
        if converged is None:
            # Rien n'a ete mesure : ne pas annoncer la convergence, ne pas
            # annoncer non plus son echec (invariant n.3).
            message = ("Calcul terminé en %d passe(s) · convergence non mesurée"
                       % passes)
        elif converged:
            message = "Calcul convergé en %d passe(s)" % passes
        else:
            message = "Calcul arrêté après %d passe(s) sans convergence" % passes
        self.statusBar().showMessage(message, 5000)

    def createNodesDock(self):
        self.nodesListWidget = QDMDragListbox()

        self.nodesDock = QDockWidget("Nodes")
        self.nodesDock.setWidget(self.nodesListWidget)
        self.nodesDock.setFloating(False)
        self.nodesDock.setFeatures(
            QDockWidget.DockWidgetClosable |
            QDockWidget.DockWidgetFloatable |
            QDockWidget.DockWidgetMovable
        )

        title_bar = QWidget(self.nodesDock)
        title_bar_layout = QHBoxLayout(title_bar)
        title_bar_layout.setContentsMargins(8, 2, 4, 2)
        title_bar_layout.setSpacing(4)

        title_label = QLabel("Nodes", title_bar)
        title_label.setStyleSheet("color: white; font-weight: bold;")
        title_bar_layout.addWidget(title_label)
        title_bar_layout.addStretch(1)

        float_button = QToolButton(title_bar)
        float_button.setAutoRaise(True)
        float_button.setIcon(self.style().standardIcon(QStyle.SP_TitleBarNormalButton))
        float_button.setToolTip("Détacher / rattacher")
        float_button.clicked.connect(lambda: self.nodesDock.setFloating(not self.nodesDock.isFloating()))
        title_bar_layout.addWidget(float_button)

        close_button = QToolButton(title_bar)
        close_button.setAutoRaise(True)
        close_button.setIcon(self.style().standardIcon(QStyle.SP_TitleBarCloseButton))
        close_button.setToolTip("Masquer le panneau")
        close_button.clicked.connect(self.nodesDock.hide)
        title_bar_layout.addWidget(close_button)

        self.nodesDock.setTitleBarWidget(title_bar)

        self.addDockWidget(Qt.RightDockWidgetArea, self.nodesDock)

    def createStatusBar(self):
        self.statusBar().showMessage("Ready")

    def createMdiChild(self, child_widget=None):
        nodeeditor = child_widget if child_widget is not None else CalculatorSubWindow()
        if hasattr(nodeeditor, "installerOnglets"):
            nodeeditor.installerOnglets()
        subwnd = self.mdiArea.addSubWindow(nodeeditor)
        subwnd.setWindowIcon(self.empty_icon)
        # nodeeditor.scene.addItemSelectedListener(self.updateEditMenu)
        # nodeeditor.scene.addItemsDeselectedListener(self.updateEditMenu)
        nodeeditor.scene.history.addHistoryModifiedListener(self.updateEditMenu)
        nodeeditor.addCloseEventListener(self.onSubWndClose)
        nodeeditor.calculationStarted.connect(
            lambda count, editor=nodeeditor:
            self._onCalculationStarted(editor, count))
        nodeeditor.calculationFinished.connect(
            lambda passes, converged, editor=nodeeditor:
            self._onCalculationFinished(editor, passes, converged))
        nodeeditor.calculationStateChanged.connect(
            lambda details, editor=nodeeditor:
            self._onCalculationStateChanged(editor, details))
        self._apply_symbol_name_preference()
        return subwnd

    def onSubWndClose(self, widget, event):
        existing = self.findMdiChild(widget.filename)
        self.mdiArea.setActiveSubWindow(existing)

        if self.maybeSave():
            event.accept()
        else:
            event.ignore()


    def findMdiChild(self, filename):
        for window in self.mdiArea.subWindowList():
            if window.widget().filename == filename:
                return window
        return None


    def setActiveSubWindow(self, window):
        if window:
            self.mdiArea.setActiveSubWindow(window)
