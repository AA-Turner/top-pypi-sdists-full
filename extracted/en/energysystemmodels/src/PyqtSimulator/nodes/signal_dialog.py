# -*- coding: utf-8 -*-
"""Menu de MAPPING d'un signal, ouvert a la connexion de deux sockets de signal.

L'utilisateur choisit : quel noeud EMET quel attribut -> quel noeud RECOIT dans
quel attribut (sens libre). Les listes sont alimentees par introspection du modele
de chaque noeud (tous les parametres ET resultats). Valider cree le SignalLink.
"""
from PyQt5.QtWidgets import (QDialog, QComboBox, QFormLayout, QDialogButtonBox,
                             QLabel, QVBoxLayout, QRadioButton, QButtonGroup, QWidget, QHBoxLayout,
                             QLineEdit, QToolButton)

from PyqtSimulator.nodes.signal_bus import (node_signal_labels, add_link,
                                            emitted_signals, received_targets, why_no_signal)


def _title(node):
    return getattr(node, "op_title", type(node).__name__)


def _est_afficheur(node):
    from PyqtSimulator.nodes.signal_display import CalcNode_SignalDisplay
    return isinstance(node, CalcNode_SignalDisplay)


def _est_serie(node):
    from PyqtSimulator.calc_conf import OP_NODE_TIME_SERIES
    return getattr(node, "op_code", None) == OP_NODE_TIME_SERIES


class SignalMappingDialog(QDialog):
    """Definit un lien de signal entre deux noeuds (A et B), dans le sens choisi."""

    def __init__(self, node_a, node_b, parent=None):
        super().__init__(parent)
        self.node_a, self.node_b = node_a, node_b
        self.setWindowTitle("Liaison de signal")
        self.setMinimumWidth(420)

        sig_a = received_targets(node_a)     # {attr: value}
        sig_b = received_targets(node_b)
        labels_a = node_signal_labels(node_a)
        labels_b = node_signal_labels(node_b)

        root = QVBoxLayout(self)
        root.addWidget(QLabel("Définir le signal transporté et son sens :"))

        # sens : A -> B  ou  B -> A
        self._dir = QButtonGroup(self)
        row = QHBoxLayout()
        self._ab = QRadioButton(f"{_title(node_a)} → {_title(node_b)}", self)
        self._ba = QRadioButton(f"{_title(node_b)} → {_title(node_a)}", self)
        # un afficheur reçoit : la liaison part de l'autre nœud, quel que soit le sens du tracé
        vers_a = _est_afficheur(node_a) and not _est_afficheur(node_b)
        # une série chronologique ne fait qu'émettre : le sens est imposé
        series = [_est_serie(node_a), _est_serie(node_b)]
        if series[0] != series[1]:
            vers_a = series[1]
            (self._ab if vers_a else self._ba).setEnabled(False)
        (self._ba if vers_a else self._ab).setChecked(True)
        self._dir.addButton(self._ab); self._dir.addButton(self._ba)
        row.addWidget(self._ab); row.addWidget(self._ba)
        wrap = QWidget(self); wrap.setLayout(row)
        root.addWidget(wrap)

        form = QFormLayout()
        self._src = QComboBox(self)      # attribut EMIS
        self._tgt = QComboBox(self)      # attribut RECU
        form.addRow("Émettre (grandeur)", self._src)
        form.addRow("Recevoir dans (consigne)", self._tgt)
        # Ligne d'information transportee avec le signal (lue par l'Afficheur
        # multi-signaux) : libelle | unite | decimales | facteur, tous facultatifs.
        self._info = QLineEdit(self)
        self._info.setPlaceholderText("libellé | unité | décimales | facteur   (ex. Puissance | kW | 0)")
        form.addRow("Information affichée", self._info)
        root.addLayout(form)

        # Paires supplementaires « de ... vers ... » (icone +) : plusieurs valeurs
        # transportees d'un meme coup. La premiere paire (ci-dessus) reste le
        # signal simple historique ; sans paire ajoutee, rien ne change.
        self._extra = []                 # [(src_combo, tgt_combo, info_edit, ligne)]
        self._extra_box = QVBoxLayout()
        root.addLayout(self._extra_box)
        self._add = QToolButton(self)
        self._add.setText("+")
        self._add.setToolTip("Ajouter une information à transporter (de … vers …)")
        self._add.setAutoRaise(True)
        self._add.clicked.connect(lambda: self.add_pair())
        add_row = QHBoxLayout()
        add_row.addWidget(self._add)
        add_row.addWidget(QLabel("Ajouter une information à transporter", self))
        add_row.addStretch(1)
        root.addLayout(add_row)
        self._hint = QLabel("", self); self._hint.setWordWrap(True)
        self._hint.setStyleSheet("color:#8a94a2; font-size:11px;")
        root.addWidget(self._hint)

        self._sig_a, self._sig_b = sig_a, sig_b
        self._emis_a, self._emis_b = emitted_signals(node_a), emitted_signals(node_b)
        self._labels_a, self._labels_b = labels_a, labels_b
        self._ab.toggled.connect(self._refresh)
        self._refresh()

        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel, parent=self)
        bb.accepted.connect(self.accept); bb.rejected.connect(self.reject)
        root.addWidget(bb)

    def _fill(self, combo, signals, labels):
        combo.clear()
        for attr, val in signals.items():
            label = str((labels or {}).get(attr, attr))
            if label and label != attr:
                text = f"{label} [{attr}]"
            else:
                text = f"{attr}"
            if isinstance(val, (int, float)):
                text += f"  (={val:.4g})"
            elif val is not None and hasattr(val, "__len__"):
                text += f"  (série horaire, {len(val)} h)"
            combo.addItem(text, userData=attr)

    def add_pair(self, src_attr=None, tgt_attr=None, info=""):
        """Ajoute une paire « grandeur emise -> grandeur recue » (+ ligne d'information)."""
        line = QWidget(self)
        lay = QFormLayout(line)
        lay.setContentsMargins(0, 4, 0, 0)
        src, tgt, inf = QComboBox(line), QComboBox(line), QLineEdit(line)
        inf.setPlaceholderText("libellé | unité | décimales | facteur")
        inf.setText(info or "")
        rm = QToolButton(line)
        rm.setText("-")
        rm.setToolTip("Retirer cette information")
        rm.setAutoRaise(True)
        top = QHBoxLayout()
        top.addWidget(src, 1)
        top.addWidget(QLabel("→", line))
        top.addWidget(tgt, 1)
        top.addWidget(rm)
        lay.addRow(top)
        lay.addRow("Information affichée", inf)
        entry = (src, tgt, inf, line)
        self._extra.append(entry)
        self._extra_box.addWidget(line)

        def _remove():
            if entry in self._extra:
                self._extra.remove(entry)
            line.setParent(None)
            line.deleteLater()
        rm.clicked.connect(_remove)
        self._refresh()
        if src_attr is not None:
            i = src.findData(src_attr)
            src.setCurrentIndex(i if i >= 0 else 0)
        if tgt_attr is not None:
            j = tgt.findData(tgt_attr)
            tgt.setCurrentIndex(j if j >= 0 else 0)
        return entry

    def _refresh(self):
        a_to_b = self._ab.isChecked()
        src_sigs = self._emis_a if a_to_b else self._emis_b
        tgt_sigs = self._sig_b if a_to_b else self._sig_a
        src_labels = self._labels_a if a_to_b else self._labels_b
        tgt_labels = self._labels_b if a_to_b else self._labels_a
        # La paire principale GARDE sa sélection quand la grandeur existe encore :
        # add_pair() rappelle _refresh(), qui la remettait sur le 1er élément —
        # rouvrir un lien à deux valeurs (température + débit) écrasait la 1re.
        keep_main = (self._src.currentData(), self._tgt.currentData())
        self._fill(self._src, src_sigs, src_labels)
        # grandeurs MESUREES par le calcul (`SIGNAL_OUTPUT_KEYS`) : émises
        # seulement, jamais proposées comme consigne reçue
        emis_seuls = set(getattr(self.node_b if a_to_b else self.node_a,
                                 "SIGNAL_OUTPUT_KEYS", ()) or ())
        tgt_sigs = {k: v for k, v in tgt_sigs.items() if k not in emis_seuls}
        self._fill(self._tgt, tgt_sigs, tgt_labels)
        for cb, keep in zip((self._src, self._tgt), keep_main):
            k = cb.findData(keep) if keep is not None else -1
            if k >= 0:
                cb.setCurrentIndex(k)
        for s_cb, t_cb, _inf, _line in getattr(self, "_extra", []):
            keep_s, keep_t = s_cb.currentData(), t_cb.currentData()
            self._fill(s_cb, src_sigs, src_labels)
            self._fill(t_cb, tgt_sigs, tgt_labels)
            for cb, keep in ((s_cb, keep_s), (t_cb, keep_t)):
                k = cb.findData(keep)
                if k >= 0:
                    cb.setCurrentIndex(k)
        emitter = _title(self.node_a if a_to_b else self.node_b)
        receiver = _title(self.node_b if a_to_b else self.node_a)
        texte = (f"{emitter} émet la grandeur choisie ; {receiver} la reçoit "
                 f"comme consigne dans son modèle et recalcule.")
        if not src_sigs:
            texte = (f"⚠ {emitter} n'a rien à émettre : "
                     f"{why_no_signal(self.node_a if a_to_b else self.node_b)}")
        self._hint.setText(texte)

    def selection(self):
        """(src_node, src_attr, tgt_node, tgt_attr) selon le sens choisi."""
        a_to_b = self._ab.isChecked()
        src_node = self.node_a if a_to_b else self.node_b
        tgt_node = self.node_b if a_to_b else self.node_a
        return (src_node, self._src.currentData(), tgt_node, self._tgt.currentData())

    def pairs(self):
        """[(src_attr, tgt_attr, info)] : la paire principale puis les paires ajoutees."""
        out = [(self._src.currentData(), self._tgt.currentData(), self._info.text())]
        for s_cb, t_cb, inf, _line in self._extra:
            out.append((s_cb.currentData(), t_cb.currentData(), inf.text()))
        return [p for p in out if p[0] and p[1]]

    def create_links(self, scene):
        """Cree un lien par paire (le signal simple en cree un seul, comme avant)."""
        src_node, _a, tgt_node, _b = self.selection()
        return [add_link(scene, src_node, s, tgt_node, t, info=i)
                for s, t, i in self.pairs()]

    def create_link(self, scene):
        """Cree le SignalLink correspondant a la selection sur la scene."""
        src_node, src_attr, tgt_node, tgt_attr = self.selection()
        if src_attr and tgt_attr:
            return add_link(scene, src_node, src_attr, tgt_node, tgt_attr,
                            info=self._info.text())
        return None


def configure_signal_edge(edge, parent=None):
    """Ouvre le menu de mapping pour une arete de SIGNAL et (re)cree son lien.
    Reutilisable : a la connexion interactive ET au double-clic sur l'arete.
    Remplace le lien precedemment attache a cette arete (pas de doublon)."""
    ss = getattr(edge, "start_socket", None)
    es = getattr(edge, "end_socket", None)
    if ss is None or es is None:
        return None
    node_a = getattr(ss, "node", None)
    node_b = getattr(es, "node", None)
    if node_a is None or node_b is None:
        return None
    scene = getattr(node_a, "scene", None)

    from PyqtSimulator.nodes.signal_bus import (
        links_between, attach_links_to_edges, link_signature)
    dlg = SignalMappingDialog(node_a, node_b, parent)
    # Pre-selectionner le sens/les grandeurs des liens deja poses entre ces deux
    # NOEUDS (et pas seulement sur cette arete : avec deux aretes paralleles, le
    # chargement rattachait tout a la premiere et la seconde s'ouvrait vide).
    prevs = links_between(scene, node_a, node_b) if scene is not None else []
    prev = getattr(edge, "_signal_link", None)
    if prev not in prevs:
        prev = prevs[0] if prevs else None
    shown_src = prev.get("src") if prev is not None else None
    if prev is not None:
        try:
            a_to_b = prev.get("src") is node_a
            (dlg._ab if a_to_b else dlg._ba).setChecked(True)
            dlg._refresh()
            src_combo, tgt_combo = dlg._src, dlg._tgt
            i = src_combo.findData(prev.get("src_attr"));  src_combo.setCurrentIndex(i if i >= 0 else 0)
            j = tgt_combo.findData(prev.get("tgt_attr"));  tgt_combo.setCurrentIndex(j if j >= 0 else 0)
            dlg._info.setText(str(prev.get("info") or ""))
            shown = {link_signature(prev)}
            for other in prevs:
                if link_signature(other) not in shown and other.get("src") is prev.get("src"):
                    shown.add(link_signature(other))
                    dlg.add_pair(other.get("src_attr"), other.get("tgt_attr"), other.get("info") or "")
        except Exception:
            pass

    if dlg.exec_():
        new_src = dlg.selection()[0]
        if scene is not None:
            # REMPLACER (et non ajouter) : on retire les liens du sens affiche et du
            # sens choisi, doublons compris ; ceux de l'autre sens restent.
            drop = {link_signature(l) for l in prevs
                    if l.get("src") is shown_src or l.get("src") is new_src}
            scene._signal_links = [l for l in getattr(scene, "_signal_links", []) or []
                                   if link_signature(l) not in drop]
        links = dlg.create_links(scene)
        link = links[0] if links else None
        if scene is not None:
            attach_links_to_edges(scene, node_a, node_b)
        else:
            edge._signal_link = link
            edge._signal_links = links
        # Recalcule le noeud recepteur pour appliquer immediatement la consigne.
        try:
            if link is not None:
                link["tgt"].markDirty()
                link["tgt"].eval()
        except Exception:
            pass
        return link
    return None
