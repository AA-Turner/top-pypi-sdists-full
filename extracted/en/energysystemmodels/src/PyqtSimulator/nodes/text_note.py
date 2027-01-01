# -*- coding: utf-8 -*-
"""Visual annotation node for labels/comments in a simulation scene.

This node is intentionally non-physical:
- no process sockets
- no signal socket
- no computation output

It only displays user-provided text so diagrams can be documented in-place.
"""

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont, QFontMetrics

from PyqtSimulator.calc_conf import register_node, OP_NODE_TEXT_NOTE
from PyqtSimulator.nodes.esm_node_helpers import CalcNode


@register_node(OP_NODE_TEXT_NOTE)
class CalcNode_TextNote(CalcNode):
    icon = "icons/signal_libelle.svg"
    op_code = OP_NODE_TEXT_NOTE
    op_title = "Libelle"
    content_label_objname = "calc_node_text_note"

    HAS_SIGNAL_SOCKET = False
    INPUTS = []
    OUTPUTS = []

    COMPACT_UI = True
    COMPACT_SYMBOL_ONLY = False
    COMPACT_SHOW_RESULTS = True
    COMPACT_RESULT_COUNT = 1
    COMPACT_SHOW_RESULT_LABELS = False
    COMPACT_SHOW_HINT = False
    COMPACT_ICON_SIZE = 18
    COMPACT_HEIGHT = 120
    COMPACT_WIDTH = 280
    MARGE_TEXTE = 26            # marges et bordure du style, plus une réserve de mesure
    COMPACT_LAYOUT_ALIGNMENT = Qt.AlignTop | Qt.AlignLeft
    COMPACT_RESULT_STYLE = (
        "QLabel { background-color: #1c232a; color: #d8e5f0; "
        "border: 1px solid #6a7a88; border-radius: 5px; "
        "padding: 6px 8px; font-size: 11px; font-weight: 500; "
        "qproperty-alignment: 'AlignLeft | AlignTop'; }"
    )

    FIELDS = [
        ("text", "Texte du libelle (utiliser \\n pour retour ligne)", "Nouveau libelle"),
        ("font_size", "Taille police (px)", 11),
    ]

    RESULTS = [
        ("text", "Texte"),
    ]

    def __init__(self, scene):
        super().__init__(scene)
        self._refresh_text_style()

    def _refresh_text_style(self):
        lbl = getattr(self.content, "result_labels", {}).get("text")
        if lbl is None:
            return

        size = int(round(self.num("font_size", 11)))
        if size < 8:
            size = 8
        if size > 28:
            size = 28

        lbl.setWordWrap(True)
        lbl.setStyleSheet(
            "QLabel { background-color: #1c232a; color: #d8e5f0; "
            "border: 1px solid #6a7a88; border-radius: 5px; "
            "padding: 6px 8px; font-size: %dpx; font-weight: 500; "
            "qproperty-alignment: 'AlignLeft | AlignTop'; }" % size
        )

    def _adapter_cadre(self, texte):
        """Texte sur toute la largeur du cadre, cadre allongé vers le bas si le texte n'y tient pas."""
        lbl = getattr(self.content, "result_labels", {}).get("text")
        gr = self.grNode
        if lbl is None or gr is None:
            return
        police = QFont()
        taille = min(28, max(8, int(round(self.num("font_size", 11)))))
        police.setPixelSize(taille)
        mesure = QFontMetrics(police)
        largeur = int(gr.width) - 2 * int(gr.edge_padding)
        utile = largeur - self.MARGE_TEXTE
        lignes = 0
        for paragraphe in texte.split("\n"):
            courante, lignes = 0, lignes + 1
            for mot in paragraphe.split(" "):
                w = mesure.horizontalAdvance(mot + " ")
                if courante and courante + w > utile:
                    courante, lignes = 0, lignes + 1
                courante += w
        haut = lignes * max(mesure.height(), int(taille * 1.35)) + 16
        bandeau = int(gr.title_height) + 2 * int(gr.edge_padding)
        hauteur = max(self.COMPACT_HEIGHT, haut + bandeau + 2)
        if hauteur != gr.height:
            gr.prepareGeometryChange()
            gr.height = hauteur
        self.content.setGeometry(int(gr.edge_padding), int(gr.title_height + gr.edge_padding),
                                 largeur, hauteur - bandeau)
        icone = getattr(self.content, "_compact_icon_label", None)
        if icone is not None:
            icone.hide()
        lbl.setMinimumWidth(0)
        self.content.layout.removeWidget(lbl)
        lbl.setGeometry(0, 0, largeur, hauteur - bandeau)
        lbl.raise_()
        gr.update()

    def onDeserialized(self, data):
        # Un libelle n'a ni entree ni sortie : aucun calcul ne l'evalue a
        # l'ouverture d'un fichier, et son texte restait vide jusqu'au premier
        # double-clic. Il est affiche des la relecture.
        super().onDeserialized(data)
        self.evalImplementation()

    def evalImplementation(self):
        raw = self.get_param_text("text", "")
        text = (raw or "").replace("\\n", "\n").strip()
        if not text:
            text = "(libelle vide)"

        self.show_result("text", text)
        self._refresh_text_style()
        self._adapter_cadre(text)

        self.value = None
        self.markDirty(False)
        self.markInvalid(False)
        self.grNode.setToolTip("Annotation visuelle uniquement (pas de calcul).")
        return None
