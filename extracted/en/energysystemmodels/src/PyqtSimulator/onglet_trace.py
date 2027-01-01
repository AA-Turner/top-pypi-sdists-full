# -*- coding: utf-8 -*-
"""Onglets « Scène » / « Tracé » en bas d'une scène, à la manière d'OMEdit et de Dymola.

Même fonction que `trace.js` du site : à gauche l'arbre des grandeurs de la dernière
simulation de la scène (temporelle ou coup de bélier), rangées par nœud ; à droite le
graphique des grandeurs cochées. Rien n'est recalculé ici : les séries sont celles de
`simulateTime` et de `simulateWaterHammer`.
"""
import csv
import math
import re
import unicodedata

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QCheckBox, QDialog, QFileDialog, QHBoxLayout, QLabel, QLineEdit, QPushButton, QSplitter,
    QTabBar, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget)

COURBES_MAX = 8
#: mêmes couleurs que les graphiques du site (graphe.js)
COULEURS = ("#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647")
_UNITE = re.compile(r"\(([^()]*)\)\s*$")
_HORLOGE = re.compile(r"(heure|temps|instant|horloge)\b", re.I)


# --- grandeurs d'un résultat, sans interface -----------------------------------
class Grandeur:
    """Une série traçable : nœud, libellé, unité, abscisses et ordonnées (None = trou)."""

    def __init__(self, noeud, grandeur, x, y, xlabel, unite=None, cle=None):
        self.noeud, self.grandeur, self.xlabel = noeud, grandeur, xlabel
        self.cle = cle or "%s — %s" % (noeud, grandeur)
        m = _UNITE.search(grandeur)
        self.unite = unite if unite is not None else (m.group(1) if m else "")
        n = min(len(x), len(y))
        self.x, self.y = [float(v) for v in x[:n]], [_nombre(v) for v in y[:n]]
        finis = [v for v in self.y if v is not None]
        self.varie = any(v != finis[0] for v in finis)


def _nombre(v):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def _uniques(grandeurs):
    """Clés distinctes : deux nœuds de même nom ne doivent pas partager une case."""
    vues = {}
    for g in grandeurs:
        n = vues[g.cle] = vues.get(g.cle, 0) + 1
        if n > 1:
            g.noeud = "%s (%d)" % (g.noeud, n)
            g.cle = "%s — %s" % (g.noeud, g.grandeur)
    return grandeurs


def grandeurs_temporelles(sim, tr=None, titres=None):
    """Grandeurs de `simulateTime` : table du calcul pas à pas, ou niveaux, puissances et
    boucles PID d'un réseau hydraulique (`tr` = traduction de la scène)."""
    if sim is None:
        return []
    from PyqtSimulator.simulation_pas_a_pas import echelle
    if tr is None:
        f = sim.frame
        if not len(f):
            return []
        div, unite = echelle(sim.times[-1] + float(f["dt_s"].iloc[-1]))
        x, xlabel, out = [t / div for t in sim.times], "temps (%s)" % unite, []
        for c in f.columns:
            if c in ("t_s", "dt_s"):
                continue
            y = [_nombre(v) for v in f[c]]
            if all(v is None for v in y):            # colonne de texte
                continue
            noeud, sep, libelle = str(c).partition(" — ")
            out.append(Grandeur(noeud if sep else "Scène", libelle if sep else str(c),
                                x, y, xlabel, cle=str(c)))
        return out
    titres = titres or {}
    div, unite = echelle(sim.times[-1] if sim.times else 0.0)
    x, xlabel, out = [t / div for t in sim.times], "temps (%s)" % unite, []
    bacs = {nom: titres.get(cid, nom) for cid, nom in tr.node_of.items()}
    pompes = {el.name: titres.get(cid, el.name) for cid, (_, el) in tr.element_of.items()
              if hasattr(el, "head_m")}
    for nom, niveaux in sim.levels.items():
        out.append(Grandeur(bacs.get(nom, nom), "Niveau (m)", x, niveaux, xlabel))
    boucles = [lp for lp in (getattr(sim, "pid_loops", ()) or ()) if lp.trace["t"]]
    if not boucles:                                  # même règle que TimeSimulationDialog
        for nom, watts in sim.pump_power_W.items():
            out.append(Grandeur(pompes.get(nom, nom), "Puissance (kW)", x,
                                [w / 1e3 for w in watts], xlabel))
    from PyqtSimulator.time_simulation_dialog import _UNITS
    for lp in boucles:
        t, u = [v / div for v in lp.trace["t"]], _UNITS.get(lp.sensor_attr, "")
        suffixe = " (%s)" % u if u else ""
        out.append(Grandeur(lp.title, "Mesure" + suffixe, t, lp.trace["measurement"], xlabel))
        out.append(Grandeur(lp.title, "Consigne" + suffixe, t, lp.trace["setpoint"], xlabel))
        out.append(Grandeur(lp.title, "Ouverture de la vanne (%)", t,
                            [100.0 * v for v in lp.trace["output"]], xlabel))
    return _uniques(out)


def grandeurs_belier(sortie):
    """Charges de part et d'autre de la vanne manœuvrée (`simulateWaterHammer`)."""
    if sortie is None:
        return []
    r = sortie["result"]
    return [Grandeur("Vanne, " + cote, "Charge (m)", list(r.times), list(r.node_heads[sortie[cle]]),
                     "temps (s)") for cote, cle in (("amont", "upstream"), ("aval", "downstream"))]


def choix_par_defaut(grandeurs):
    """Clés cochées au premier affichage : les grandeurs de l'unité de la première qui varie
    (4 au plus), horloges passées ; sinon la première grandeur."""
    utiles = [g for g in grandeurs if g.varie and not _HORLOGE.match(g.grandeur)]
    if utiles:
        return {g.cle for g in [g for g in utiles if g.unite == utiles[0].unite][:4]}
    return {g.cle for g in ([g for g in grandeurs if g.varie] or grandeurs)[:1]}


def _simple(texte):
    return "".join(c for c in unicodedata.normalize("NFD", texte)
                   if not unicodedata.combining(c)).lower()


def ecrire_csv(chemin, grandeurs):
    """Une ligne par instant ; les grandeurs relevées à d'autres instants laissent un vide."""
    instants = sorted({t for g in grandeurs for t in g.x})
    valeurs = [dict(zip(g.x, g.y)) for g in grandeurs]

    def texte(v):
        return "" if v is None else repr(v).replace(".", ",")
    with open(chemin, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow([grandeurs[0].xlabel] + [g.cle for g in grandeurs])
        w.writerows([texte(t)] + [texte(v.get(t)) for v in valeurs] for t in instants)


# --- interface -----------------------------------------------------------------
def dessiner(grandeurs, titre):
    """Graphique des grandeurs données (8 au plus), une seule échelle verticale."""
    import pyqtgraph as pg
    p = pg.PlotWidget(background="w")
    p.setTitle(titre, color="#1d2730")
    p.showGrid(x=True, y=True, alpha=0.25)
    for cote in ("bottom", "left"):
        p.getAxis(cote).setPen("#5b6872")
        p.getAxis(cote).setTextPen("#1d2730")
        p.getAxis(cote).enableAutoSIPrefix(False)
    p.addLegend(brush=pg.mkBrush(255, 255, 255, 130), labelTextColor="#1d2730")
    unites = {g.unite for g in grandeurs}
    if grandeurs:
        p.setLabel("bottom", grandeurs[0].xlabel)
    if len(unites) == 1:
        p.setLabel("left", unites.pop())
    for i, g in enumerate(grandeurs[:COURBES_MAX]):
        p.plot(g.x, [math.nan if v is None else v for v in g.y], connect="finite",
               pen=pg.mkPen(COULEURS[i], width=2), name=g.cle)
    return p


class PanneauTrace(QWidget):
    """Arbre des grandeurs à gauche, graphique à droite."""

    def __init__(self, nom_scene, parent=None):
        super().__init__(parent)
        self._nom_scene = nom_scene
        self.source, self.grandeurs, self.choix, self.interrompu = "", [], set(), False
        self.graphique = None
        disposition = QVBoxLayout(self)
        self.vide = QLabel(
            "Aucun résultat à tracer dans cette scène.\n\nLancer « Simulation temporelle » ou "
            "« Coup de bélier » (menu Simulation) :\nles grandeurs calculées se choisissent ensuite ici.")
        self.vide.setAlignment(Qt.AlignCenter)
        disposition.addWidget(self.vide, 1)
        self.contenu = QSplitter(Qt.Horizontal)
        disposition.addWidget(self.contenu, 1)

        gauche = QWidget()
        g = QVBoxLayout(gauche)
        self.entete, self.filtre, self.arbre = QLabel(), QLineEdit(), QTreeWidget()
        self.filtre.setPlaceholderText("Rechercher une grandeur")
        self.filtre.setClearButtonEnabled(True)
        self.constantes = QCheckBox("Lister aussi les grandeurs constantes")
        self.arbre.setHeaderHidden(True)
        for w in (self.entete, self.filtre, self.constantes, self.arbre):
            g.addWidget(w)
        self.contenu.addWidget(gauche)

        droite = QWidget()
        d = QVBoxLayout(droite)
        boutons = QHBoxLayout()
        self.b_decocher = QPushButton("Tout décocher")
        self.b_detacher = QPushButton("Détacher")
        self.b_exporter = QPushButton("Exporter les grandeurs cochées (CSV)…")
        self.compte = QLabel()
        for w in (self.b_decocher, self.b_detacher, self.b_exporter, self.compte):
            boutons.addWidget(w)
        boutons.addStretch(1)
        d.addLayout(boutons)
        self.avis = QLabel()
        self.avis.setWordWrap(True)
        d.addWidget(self.avis)
        self._zone = QVBoxLayout()
        d.addLayout(self._zone, 1)
        self.contenu.addWidget(droite)
        self.contenu.setStretchFactor(1, 1)
        self.contenu.setSizes([320, 700])

        self.filtre.textChanged.connect(lambda _t: self.remplir())
        self.constantes.toggled.connect(lambda _c: self.remplir())
        self.arbre.itemChanged.connect(self._coche)
        self.b_decocher.clicked.connect(self._tout_decocher)
        self.b_detacher.clicked.connect(lambda _c=False: self.detacher())
        self.b_exporter.clicked.connect(lambda _c=False: self.exporter())
        self._montrer_contenu()

    def garder(self, source, grandeurs, interrompu=False):
        """Nouveau résultat ; les grandeurs déjà cochées qui existent encore le restent."""
        self.source, self.grandeurs, self.interrompu = source, list(grandeurs), interrompu
        gardees = {g.cle for g in self.grandeurs} & self.choix
        self.choix = gardees or choix_par_defaut(self.grandeurs)
        self.entete.setText("Grandeurs — " + source)
        self.constantes.blockSignals(True)
        self.constantes.setChecked(not any(g.varie for g in self.grandeurs))
        self.constantes.blockSignals(False)
        self._montrer_contenu()
        self.remplir()
        self.tracer()

    def _montrer_contenu(self):
        if self.source and not self.grandeurs:
            self.vide.setText("La dernière simulation n'a rendu aucune série à tracer.")
        self.vide.setVisible(not self.grandeurs)
        self.contenu.setVisible(bool(self.grandeurs))

    def cochees(self):
        return [g for g in self.grandeurs if g.cle in self.choix]

    def remplir(self):
        """Arbre filtré ; une grandeur cochée reste listée même si elle ne varie pas."""
        mots = _simple(self.filtre.text()).split()
        self.arbre.blockSignals(True)
        self.arbre.clear()
        noeuds = {}
        for g in self.grandeurs:
            if not (self.constantes.isChecked() or g.varie or g.cle in self.choix):
                continue
            if not all(m in _simple(g.cle) for m in mots):
                continue
            if g.noeud not in noeuds:
                noeuds[g.noeud] = QTreeWidgetItem(self.arbre, [g.noeud])
                noeuds[g.noeud].setExpanded(True)
            item = QTreeWidgetItem(noeuds[g.noeud], [g.grandeur])
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
            item.setCheckState(0, Qt.Checked if g.cle in self.choix else Qt.Unchecked)
            item.setData(0, Qt.UserRole, g.cle)
            item.setToolTip(0, g.cle)
        self.arbre.blockSignals(False)

    def _coche(self, item, _colonne):
        cle = item.data(0, Qt.UserRole)
        if cle is None:
            return
        (self.choix.add if item.checkState(0) == Qt.Checked else self.choix.discard)(cle)
        self.tracer()

    def _tout_decocher(self, _c=False):
        self.choix = set()
        self.remplir()
        self.tracer()

    def titre(self):
        return "%s — %s" % (self._nom_scene(), self.source)

    def tracer(self):
        prises, avis = self.cochees(), []
        self.compte.setText("%d grandeur(s) cochée(s) sur %d" % (len(prises), len(self.grandeurs)))
        unites = list(dict.fromkeys(g.unite or "sans unité" for g in prises))
        if self.interrompu:
            avis.append("⚠ Simulation interrompue ou incomplète : résultats partiels.")
        if not prises:
            avis.append("Cocher une grandeur dans la liste de gauche.")
        if len(unites) > 1:
            avis.append("Unités différentes (%s) : une seule échelle verticale." % ", ".join(unites))
        if len(prises) > COURBES_MAX:
            avis.append("%d grandeur(s) cochée(s) non tracée(s) : %d au plus par graphique."
                        % (len(prises) - COURBES_MAX, COURBES_MAX))
        if self.graphique is not None:
            self._zone.removeWidget(self.graphique)
            self.graphique.deleteLater()
            self.graphique = None
        try:
            self.graphique = dessiner(prises, self.titre())
            self._zone.addWidget(self.graphique)
        except ImportError as exc:                    # pyqtgraph absent : liste et export restent
            avis.append("Tracé indisponible : %s" % exc)
        self.avis.setText("\n".join(avis))
        self.avis.setVisible(bool(avis))
        self.b_exporter.setEnabled(bool(prises))
        self.b_detacher.setEnabled(bool(prises))

    def detacher(self):
        """Copie du graphique dans une fenêtre à part, qui reste ouverte à côté de la scène."""
        dlg = QDialog(self.window())
        dlg.setAttribute(Qt.WA_DeleteOnClose)
        dlg.setWindowTitle("Tracé — " + self._nom_scene())
        dlg.resize(860, 520)
        QVBoxLayout(dlg).addWidget(dessiner(self.cochees(), self.titre()))
        dlg.show()
        return dlg

    def exporter(self, chemin=None):
        if chemin is None:
            chemin, _ = QFileDialog.getSaveFileName(
                self, "Exporter", self._nom_scene() + " - tracé.csv", "CSV (*.csv)")
        if chemin and self.cochees():
            ecrire_csv(chemin, self.cochees())


class OngletsScene:
    """Barre « Scène » / « Tracé » sous le schéma d'une sous-fenêtre."""

    def __init__(self, fenetre):
        self.fenetre = fenetre
        self.panneau = PanneauTrace(lambda: fenetre.getUserFriendlyFilename().rstrip("*"), fenetre)
        self.panneau.hide()
        self.barre = QTabBar(fenetre)
        self.barre.setShape(QTabBar.RoundedSouth)
        self.barre.setExpanding(False)
        self.barre.addTab("Scène")
        self.barre.addTab("Tracé")
        fenetre.layout.addWidget(self.panneau)
        fenetre.layout.addWidget(self.barre)
        self.barre.currentChanged.connect(self._changer)
        self.garder_temporel()

    def montrer(self, vue):
        self.barre.setCurrentIndex(1 if vue == "trace" else 0)

    def _changer(self, i):
        if i == 1:            # schéma caché : « Supprimer » ne doit rien y effacer
            self.fenetre.scene.doDeselectItems()
        self.fenetre.view.setVisible(i == 0)
        self.panneau.setVisible(i == 1)

    def garder_temporel(self):
        sim, tr = getattr(self.fenetre, "_last_time_simulation", None) or (None, None)
        if sim is not None:
            titres = {str(n.id): n.title for n in self.fenetre.scene.nodes}
            self.panneau.garder("Simulation temporelle", grandeurs_temporelles(sim, tr, titres),
                                not sim.completed)

    def garder_belier(self, sortie):
        if sortie is not None:
            self.panneau.garder("Coup de bélier", grandeurs_belier(sortie),
                                not sortie["result"].completed)
