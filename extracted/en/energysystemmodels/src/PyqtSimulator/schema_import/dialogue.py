# -*- coding: utf-8 -*-
"""Fenêtre « Proposer une scène depuis un schéma » : lire, vérifier, corriger, créer.

Tout se passe sur le poste. La lecture tourne dans un fil séparé ; la scène n'est créée
qu'après validation, à partir du schéma tel qu'il a été corrigé dans les tableaux."""
import os

from PyQt5.QtCore import QRectF, Qt, QThread, pyqtSignal
from PyQt5.QtGui import QBrush, QColor, QFont, QImage, QPainter, QPen, QPixmap
from PyQt5.QtSvg import QSvgRenderer
from PyQt5.QtWidgets import (QAbstractItemView, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QGraphicsScene,
                             QGraphicsView, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QPlainTextEdit,
                             QPushButton, QSpinBox, QSplitter, QTableWidget, QTableWidgetItem, QTabWidget,
                             QVBoxLayout, QWidget)

from PyqtSimulator.schema_import import catalogue as cat
from PyqtSimulator.schema_import import lecture, lecture_locale
from PyqtSimulator.schema_import.modele import Equipement, LectureImpossible, Liaison, Schema

IGNORER = "— ignorer —"
FLUIDE_AUTO = "— lu sur le schéma, sinon eau —"
_VERT, _ORANGE = QColor("#1b8a3a"), QColor("#d9680a")


class _Lecteur(QThread):
    fini = pyqtSignal(object, object, str)           # schéma, image, message d'erreur

    def __init__(self, chemin, page, parent=None):
        super().__init__(parent)
        self.chemin, self.page = chemin, page

    def run(self):
        try:
            schema, image = lecture_locale.analyser_fichier(self.chemin, self.page)
        except LectureImpossible as e:
            self.fini.emit(None, None, str(e))
        except Exception as e:                       # un dessin imprévu ne doit pas fermer l'application
            self.fini.emit(None, None, "Lecture interrompue (%s : %s)." % (type(e).__name__, e))
        else:
            self.fini.emit(schema, image, "")


class _Vue(QGraphicsView):
    """Le dessin, zoomable à la molette."""

    def __init__(self):
        super().__init__(QGraphicsScene())
        self.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        self.setDragMode(QGraphicsView.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)

    def wheelEvent(self, event):
        k = 1.2 if event.angleDelta().y() > 0 else 1 / 1.2
        self.scale(k, k)


class DialogueSchema(QDialog):
    def __init__(self, parent=None, dossier=""):
        super().__init__(parent)
        self.setWindowTitle("Proposer une scène depuis un schéma")
        self.setWindowFlag(Qt.WindowMaximizeButtonHint, True)
        self.resize(1200, 760)
        self.dossier, self.schema, self.lecteur = dossier, None, None

        self.chemin = QLineEdit()
        self.chemin.setReadOnly(True)
        self.chemin.setPlaceholderText("Schéma SVG, PDF ou image (PNG, JPEG, TIFF…)")
        self.bt_fichier = QPushButton("Choisir un schéma…")
        self.bt_fichier.clicked.connect(self.choisir)
        self.page = QSpinBox()
        self.page.setPrefix("page ")
        self.page.setMinimum(1)
        self.page.setVisible(False)
        self.page.setKeyboardTracking(False)
        self.page.valueChanged.connect(lambda _v: self.analyser())
        haut = QHBoxLayout()
        for w in (self.bt_fichier, self.chemin, self.page):
            haut.addWidget(w)

        self.etat = QLabel("L'analyse se fait sur ce poste : le schéma n'est envoyé nulle part.")
        self.etat.setWordWrap(True)
        self.vue = _Vue()

        self.equipements = self._table(["N°", "Texte lu", "Équipement", "Valeurs lues"], 1)
        self.equipements.currentCellChanged.connect(lambda ligne, *_: self._montrer(ligne))
        self.liaisons = self._table(["De", "Vers", "Sens"], 1)
        boutons = QHBoxLayout()
        for texte, action in (("Ajouter", self._ajouter_liaison), ("Inverser le sens", self._inverser_liaison),
                              ("Supprimer", self._supprimer_liaison)):
            b = QPushButton(texte)
            b.clicked.connect(action)
            boutons.addWidget(b)
        boutons.addStretch()
        page_l = QWidget()
        disp = QVBoxLayout(page_l)
        disp.setContentsMargins(0, 0, 0, 0)
        disp.addWidget(self.liaisons)
        disp.addLayout(boutons)
        self.messages = QPlainTextEdit()
        self.messages.setReadOnly(True)
        self.onglets = QTabWidget()
        self.onglets.addTab(self.equipements, "Équipements")
        self.onglets.addTab(page_l, "Liaisons")
        self.onglets.addTab(self.messages, "À vérifier")

        from PyqtSimulator.nodes.esm_node_helpers import COOLPROP_FLUIDS
        self.fluide = QComboBox()
        self.fluide.addItem(FLUIDE_AUTO, None)
        for f in COOLPROP_FLUIDS:
            self.fluide.addItem(f, f)
        ligne = QHBoxLayout()
        ligne.addWidget(QLabel("Fluide, là où il n'est pas écrit :"))
        ligne.addWidget(self.fluide, 1)
        droite = QWidget()
        d = QVBoxLayout(droite)
        d.setContentsMargins(0, 0, 0, 0)
        d.addWidget(self.onglets, 1)
        d.addLayout(ligne)
        partage = QSplitter()
        partage.addWidget(self.vue)
        partage.addWidget(droite)
        partage.setSizes([620, 580])

        self.boutons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.boutons.button(QDialogButtonBox.Ok).setText("Créer la scène")
        self.boutons.button(QDialogButtonBox.Cancel).setText("Annuler")
        self.boutons.button(QDialogButtonBox.Ok).setEnabled(False)
        self.boutons.accepted.connect(self.accept)
        self.boutons.rejected.connect(self.reject)
        corps = QVBoxLayout(self)
        corps.addLayout(haut)
        corps.addWidget(self.etat)
        corps.addWidget(partage, 1)
        corps.addWidget(self.boutons)

        self._types = [(t.cle, t.libelle) for t in sorted(cat.TYPES, key=lambda t: cat.normaliser(t.libelle))]
        self._types += [(cle, lib + " (palette)") for cle, lib in cat.autres_noeuds()]

    @staticmethod
    def _table(titres, etiree):
        t = QTableWidget(0, len(titres))
        t.setHorizontalHeaderLabels(titres)
        t.verticalHeader().setVisible(False)
        t.setSelectionBehavior(QAbstractItemView.SelectRows)
        t.setEditTriggers(QAbstractItemView.NoEditTriggers)
        t.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        t.horizontalHeader().setSectionResizeMode(etiree, QHeaderView.Stretch)
        return t

    # --- lecture ----------------------------------------------------------
    def choisir(self):
        nom, _ = QFileDialog.getOpenFileName(self, "Choisir un schéma", self.dossier, lecture.FILTRE_FICHIERS)
        if nom:
            self.ouvrir(nom)

    def ouvrir(self, chemin):
        try:
            pages = lecture.nombre_de_pages(chemin)
        except LectureImpossible as e:
            self.etat.setText(str(e))
            return
        self.chemin.setText(chemin)
        self.dossier = os.path.dirname(chemin)
        self.page.blockSignals(True)
        self.page.setMaximum(max(1, pages))
        self.page.setValue(1)
        self.page.setSuffix(" / %d" % pages)
        self.page.blockSignals(False)
        self.page.setVisible(pages > 1)
        self.analyser()

    def analyser(self):
        if self.lecteur is not None or not self.chemin.text():
            return
        self._occuper(True)
        self.etat.setText("Lecture du schéma en cours…")
        self.lecteur = _Lecteur(self.chemin.text(), self.page.value() - 1, self)
        self.lecteur.fini.connect(self._lu)
        self.lecteur.start()

    def _occuper(self, oui):
        for w in (self.bt_fichier, self.page):
            w.setEnabled(not oui)
        self.boutons.button(QDialogButtonBox.Ok).setEnabled(not oui and self.schema is not None)

    def _lu(self, schema, image, erreur):
        if self.lecteur is not None:
            self.lecteur.wait()
            self.lecteur = None
        self.schema = schema
        self._remplir(image)
        self._occuper(False)
        if erreur:
            self.etat.setText(erreur)
            return
        n = sum(e.type is not None for e in schema.equipements)
        inconnus = len(schema.equipements) - n
        if not schema.equipements:
            self.etat.setText("Aucun équipement reconnu. L'analyse attend des équipements nommés ou dessinés "
                              "avec les symboles P&ID, reliés par des traits continus.")
            self.boutons.button(QDialogButtonBox.Ok).setEnabled(False)
        else:
            self.etat.setText("%d équipement(s) reconnu(s), %d à identifier, %d liaison(s), %d point(s) à vérifier. "
                              "Corriger si besoin, puis « Créer la scène »."
                              % (n, inconnus, len(schema.liaisons), len(schema.avertissements)))

    # --- tableaux ---------------------------------------------------------
    def _remplir(self, image):
        self.vue.scene().clear()
        self.equipements.setRowCount(0)
        self.liaisons.setRowCount(0)
        self.messages.clear()
        if self.schema is None:
            return
        h, w = image.shape[:2]
        qim = QImage(image.tobytes(), w, h, 3 * w, QImage.Format_RGB888)
        fond = QPixmap.fromImage(qim)
        if self.chemin.text().lower().endswith(".svg"):
            # l'image analysée est rendue sans ses textes (lus dans le fichier) : montrer l'original
            fond = QPixmap(w, h)
            fond.fill(Qt.white)
            peintre = QPainter(fond)
            QSvgRenderer(self.chemin.text()).render(peintre, QRectF(0, 0, w, h))
            peintre.end()
        self.vue.scene().addPixmap(fond)
        self._cadres = []
        for k, e in enumerate(self.schema.equipements):
            self.equipements.insertRow(k)
            self.equipements.setItem(k, 0, QTableWidgetItem(str(k + 1)))
            self.equipements.setItem(k, 1, QTableWidgetItem(e.nom))
            combo = QComboBox()
            combo.addItem(IGNORER, None)
            for cle, lib in self._types:
                combo.addItem(lib, cle)
            combo.setCurrentIndex(max(0, combo.findData(e.type)))
            combo.currentIndexChanged.connect(lambda _i, q=k: self._colorer(q))
            self.equipements.setCellWidget(k, 2, combo)
            self.equipements.setItem(k, 3, QTableWidgetItem(", ".join(
                "%g %s" % (v.valeur, v.unite) if v.grandeur != "rendement" else "η = %g" % v.valeur
                for v in e.valeurs)))
            x0, y0, x1, y1 = e.boite
            cadre = self.vue.scene().addRect(QRectF(x0, y0, x1 - x0, y1 - y0))
            num = self.vue.scene().addSimpleText(str(k + 1), QFont("Arial", max(10, int(w / 90)), QFont.Bold))
            num.setPos(x0, y0 - num.boundingRect().height())
            self._cadres.append((cadre, num))
            self._colorer(k)
        for l in self.schema.liaisons:
            self._ligne_liaison(l.de, l.vers, l)
        self.messages.setPlainText("\n".join("• " + m for m in self.schema.avertissements)
                                   or "Rien à signaler sur la lecture.")
        self.onglets.setTabText(2, "À vérifier (%d)" % len(self.schema.avertissements))
        self.vue.setSceneRect(QRectF(0, 0, w, h))
        self.vue.fitInView(QRectF(0, 0, w, h), Qt.KeepAspectRatio)

    def _colorer(self, k):
        connu = self.equipements.cellWidget(k, 2).currentData() is not None
        couleur = _VERT if connu else _ORANGE
        cadre, num = self._cadres[k]
        cadre.setPen(QPen(couleur, 6))
        num.setBrush(QBrush(couleur))

    def _montrer(self, k):
        if 0 <= k < len(getattr(self, "_cadres", ())):
            self.vue.centerOn(self._cadres[k][0])
            for q, (cadre, _n) in enumerate(self._cadres):
                stylo = cadre.pen()
                stylo.setWidth(14 if q == k else 6)
                cadre.setPen(stylo)

    def _ligne_liaison(self, de, vers, liaison=None):
        k = self.liaisons.rowCount()
        self.liaisons.insertRow(k)
        for col, courant in ((0, de), (1, vers)):
            combo = QComboBox()
            for q, e in enumerate(self.schema.equipements):
                combo.addItem("%d  %s" % (q + 1, e.nom or (cat.type_de(e.type).libelle if e.type else "non identifié")),
                              e.id)
            combo.setCurrentIndex(max(0, combo.findData(courant)))
            self.liaisons.setCellWidget(k, col, combo)
        item = QTableWidgetItem("ajoutée" if liaison is None else "lu" if liaison.sens_lu else "supposé")
        item.setData(Qt.UserRole, liaison)
        self.liaisons.setItem(k, 2, item)

    def _ajouter_liaison(self):
        if self.schema is not None and len(self.schema.equipements) > 1:
            self._ligne_liaison(self.schema.equipements[0].id, self.schema.equipements[1].id)

    def _supprimer_liaison(self):
        if self.liaisons.currentRow() >= 0:
            self.liaisons.removeRow(self.liaisons.currentRow())

    def _inverser_liaison(self):
        k = self.liaisons.currentRow()
        if k >= 0:
            a, b = self.liaisons.cellWidget(k, 0), self.liaisons.cellWidget(k, 1)
            ia, ib = a.currentIndex(), b.currentIndex()
            a.setCurrentIndex(ib)
            b.setCurrentIndex(ia)

    # --- résultat ---------------------------------------------------------
    def schema_corrige(self):
        """Le schéma tel qu'affiché : types choisis, liaisons corrigées, fluide."""
        s = Schema(self.schema.largeur, self.schema.hauteur, fluide=self.fluide.currentData() or self.schema.fluide)
        for k, e in enumerate(self.schema.equipements):
            s.equipements.append(Equipement(e.id, self.equipements.cellWidget(k, 2).currentData(), e.nom, e.boite,
                                            list(e.valeurs), e.fluide))
        for k in range(self.liaisons.rowCount()):
            de, vers = (self.liaisons.cellWidget(k, c).currentData() for c in (0, 1))
            lue = self.liaisons.item(k, 2).data(Qt.UserRole)
            if lue is not None and (lue.de, lue.vers) == (de, vers):
                s.liaisons.append(lue)
            elif lue is not None and (lue.vers, lue.de) == (de, vers):
                s.liaisons.append(Liaison(de, vers, point_de=lue.point_vers, point_vers=lue.point_de))
            else:
                s.liaisons.append(Liaison(de, vers))
        # « non identifié » et « sens supposé » viennent d'être tranchés ici par l'utilisateur
        s.avertissements = [m for m in self.schema.avertissements if not m.startswith("Forme non identifiée")]
        return s

    def done(self, code):
        if self.lecteur is not None:                 # un fil en cours ne doit pas survivre à la fenêtre
            self.lecteur.fini.disconnect()
            self.lecteur.wait()
            self.lecteur = None
        super().done(code)
