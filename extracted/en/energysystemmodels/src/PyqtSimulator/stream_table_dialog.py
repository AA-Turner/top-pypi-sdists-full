# -*- coding: utf-8 -*-
"""Fenêtre « Tableau des courants » (menu Simulation, F6).

Affiche `stream_table.collect_streams(scene)` : une ligne par courant, mise à
jour à chaque fin de simulation tant que la fenêtre est ouverte. Sélectionner
une ligne sélectionne la liaison correspondante sur le schéma et la centre.
Copie (presse-papiers, collable dans un tableur) et export CSV.
"""

from __future__ import annotations

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QColor
from PyQt5.QtWidgets import (
    QAbstractItemView, QApplication, QDialog, QFileDialog, QHBoxLayout, QLabel,
    QMessageBox, QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout,
)

from PyqtSimulator.stream_table import (
    COLUMNS, ETAT_NON_CALCULE, collect_streams, export_frame,
)

#: format d'affichage par colonne numérique
FORMATS = {
    "Débit (kg/s)": "%.4g",
    "P (bar)": "%.4f",
    "h (kJ/kg)": "%.2f",
    "T (°C)": "%.2f",
    "Titre vapeur (-)": "%.4f",
}


def format_cell(column, value):
    """Texte d'une case : vide pour une valeur absente (jamais « nan »)."""
    if value is None:
        return ""
    try:
        if value != value:  # NaN
            return ""
    except Exception:
        pass
    spec = FORMATS.get(column)
    if spec is not None:
        try:
            return spec % float(value)
        except (TypeError, ValueError):
            return str(value)
    return str(value)


class StreamTableDialog(QDialog):
    """Tableau des courants de la scène d'une sous-fenêtre de calcul."""

    def __init__(self, subwindow, parent=None):
        super().__init__(parent)
        self.subwindow = subwindow
        self.setWindowTitle("Tableau des courants")
        self.setModal(False)
        self.resize(1100, 420)
        self._df = None

        self.table = QTableWidget(0, len(COLUMNS), self)
        self.table.setHorizontalHeaderLabels(COLUMNS)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSortingEnabled(False)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.itemSelectionChanged.connect(self._select_on_scene)

        self.summary = QLabel(self)
        btn_refresh = QPushButton("Rafraîchir", self)
        btn_refresh.clicked.connect(self.refresh)
        btn_copy = QPushButton("Copier", self)
        btn_copy.setToolTip("Copier le tableau (collable dans un tableur)")
        btn_copy.clicked.connect(self.copy_to_clipboard)
        btn_csv = QPushButton("Exporter CSV…", self)
        btn_csv.clicked.connect(self.export_csv)
        btn_close = QPushButton("Fermer", self)
        btn_close.clicked.connect(self.close)

        buttons = QHBoxLayout()
        buttons.addWidget(self.summary, 1)
        for b in (btn_refresh, btn_copy, btn_csv, btn_close):
            buttons.addWidget(b)
        layout = QVBoxLayout(self)
        layout.addWidget(self.table)
        layout.addLayout(buttons)

        signal = getattr(subwindow, "calculationStateChanged", None)
        if signal is not None:
            signal.connect(self._on_calculation_state)
        self.refresh()

    # -- données ----------------------------------------------------------
    def refresh(self):
        self._df = collect_streams(self.subwindow.scene)
        df = self._df
        self.table.blockSignals(True)
        self.table.clearContents()
        self.table.setRowCount(len(df))
        grey = QColor("#8a8a8a")
        for r, (_, row) in enumerate(df.iterrows()):
            not_computed = row["État"] == ETAT_NON_CALCULE
            for c, col in enumerate(COLUMNS):
                item = QTableWidgetItem(format_cell(col, row[col]))
                if col in FORMATS:
                    item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                if not_computed:
                    item.setForeground(grey)
                if col == "État" and len(str(row[col])) > 40:
                    item.setToolTip(str(row[col]))
                self.table.setItem(r, c, item)
        self.table.blockSignals(False)
        self.table.resizeColumnsToContents()
        n_ko = int((df["État"] == ETAT_NON_CALCULE).sum()) if len(df) else 0
        self.summary.setText(
            "%d courant(s)%s" % (len(df), "" if not n_ko else
                                 " — %d non calculé(s)" % n_ko))

    def _on_calculation_state(self, state):
        if isinstance(state, dict) and state.get("state") == "finished":
            try:
                self.refresh()
            except RuntimeError:  # fenêtre détruite entre-temps
                pass

    # -- sélection sur le schéma -------------------------------------------
    def _select_on_scene(self):
        rows = sorted({i.row() for i in self.table.selectedItems()})
        if not rows or self._df is None:
            return
        edges = []
        for r in rows:
            if r < len(self._df):
                edges.extend(self._df.iloc[r]["_edges"])
        scene = self.subwindow.scene
        try:
            scene.grScene.clearSelection()
        except Exception:
            pass
        for e in edges:
            try:
                e.grEdge.setSelected(True)
            except Exception:
                pass
        if edges:
            try:
                scene.getView().centerOn(edges[0].grEdge)
            except Exception:
                pass

    # -- export -------------------------------------------------------------
    def _text_frame(self):
        df = export_frame(self._df if self._df is not None else collect_streams(self.subwindow.scene))
        return df.apply(lambda col: [format_cell(col.name, v) for v in col])

    def copy_to_clipboard(self):
        QApplication.clipboard().setText(
            self._text_frame().to_csv(sep="\t", index=False))

    def export_csv(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "Exporter le tableau des courants", "courants.csv",
            "CSV (*.csv)")
        if not path:
            return
        try:
            # point-virgule + BOM : ouverture directe dans un tableur français
            export_frame(self._df).to_csv(path, sep=";", decimal=",", index=False,
                                          encoding="utf-8-sig")
        except OSError as exc:
            QMessageBox.warning(self, "Export CSV", str(exc))
