# -*- coding: utf-8 -*-
"""Saisie d'une durée simulée et d'un pas de temps, chacun dans l'unité choisie."""
from PyQt5.QtWidgets import (QComboBox, QDialog, QDialogButtonBox, QDoubleSpinBox, QFormLayout,
                             QHBoxLayout, QLabel, QWidget)

#: (symbole, libellé, secondes) ; repris tel quel par la version web
UNITES = [("s", "secondes", 1.0), ("min", "minutes", 60.0), ("h", "heures", 3600.0),
          ("j", "jours", 86400.0), ("sem", "semaines", 604800.0)]
DUREE_MAX_S = 366 * 86400.0
PAS_MIN_S, PAS_MAX_S = 0.01, 86400.0


def bilan(duree_s, pas_s):
    """(texte, valable) affiché sous la saisie."""
    if not 0 < duree_s <= DUREE_MAX_S:
        return "Durée hors limites : un an au plus.", False
    if not PAS_MIN_S <= pas_s <= PAS_MAX_S:
        return "Pas hors limites : de 0,01 s à 1 jour.", False
    if pas_s > duree_s:
        return "Le pas de temps dépasse la durée simulée.", False
    n = duree_s / pas_s
    return "Soit %s pas de temps." % ("%d" % round(n) if n < 1e6 else "%.3g" % n), True


class _Temps(QWidget):
    """Nombre et unité. Changer l'unité garde le nombre : « 6 h » devient « 6 jours »."""

    def __init__(self, valeur, unite, parent=None):
        super().__init__(parent)
        self.nombre = QDoubleSpinBox(self)
        self.nombre.setDecimals(3)
        self.nombre.setRange(0.0, 4e7)
        self.nombre.setValue(valeur)
        self.unite = QComboBox(self)
        for symbole, libelle, _s in UNITES:
            self.unite.addItem(libelle, symbole)
        self.unite.setCurrentIndex(self.unite.findData(unite))
        ligne = QHBoxLayout(self)
        ligne.setContentsMargins(0, 0, 0, 0)
        ligne.addWidget(self.nombre, 1)
        ligne.addWidget(self.unite)

    def secondes(self):
        return self.nombre.value() * {u[0]: u[2] for u in UNITES}[self.unite.currentData()]


class DureeDialog(QDialog):
    def __init__(self, titre, duree, pas, parent=None):
        super().__init__(parent)
        self.setWindowTitle(titre)
        self.duree, self.pas = _Temps(*duree, parent=self), _Temps(*pas, parent=self)
        self.info = QLabel("", self)
        corps = QFormLayout(self)
        corps.addRow("Durée simulée", self.duree)
        corps.addRow("Pas de temps", self.pas)
        corps.addRow(self.info)
        self.boutons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel, parent=self)
        self.boutons.accepted.connect(self.accept)
        self.boutons.rejected.connect(self.reject)
        corps.addRow(self.boutons)
        for t in (self.duree, self.pas):
            t.nombre.valueChanged.connect(self._controler)
            t.unite.currentIndexChanged.connect(self._controler)
        self._controler()

    def _controler(self, *_):
        texte, valable = bilan(*self.valeurs())
        self.info.setText(texte)
        self.boutons.button(QDialogButtonBox.Ok).setEnabled(valable)

    def valeurs(self):
        """(durée, pas), en secondes."""
        return self.duree.secondes(), self.pas.secondes()


def _relire(reglages, cle, defaut):
    """Dernière saisie validée sur ce poste, sinon la valeur proposée."""
    try:
        valeur, unite = str(reglages.value(cle) or "").split(" ")
        valeur = float(valeur)
    except ValueError:
        return defaut
    return (valeur, unite) if 0 < valeur <= 4e7 and unite in {u[0] for u in UNITES} else defaut


def demander_duree_et_pas(parent, titre, duree, pas, reglages=None, memoire="duree"):
    """(durée, pas) en secondes, ou None si l'utilisateur annule.

    `reglages` (QSettings) garde la dernière saisie validée, sous la clé `memoire`."""
    if reglages is not None:
        duree = _relire(reglages, memoire + "/duree", duree)
        pas = _relire(reglages, memoire + "/pas", pas)
    d = DureeDialog(titre, duree, pas, parent)
    if d.exec_() != QDialog.Accepted:
        return None
    if reglages is not None:
        for cle, t in (("duree", d.duree), ("pas", d.pas)):
            reglages.setValue("%s/%s" % (memoire, cle), "%r %s" % (t.nombre.value(), t.unite.currentData()))
    return d.valeurs()
