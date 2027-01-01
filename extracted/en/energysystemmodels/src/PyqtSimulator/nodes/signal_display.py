# -*- coding: utf-8 -*-
"""Nœud Afficheur (signal uniquement).

Ce nœud n'est pas un capteur physique : il ne transporte aucun flux et ne prend
aucune entrée process/scalaire. Il reçoit uniquement une liaison de SIGNAL
(socket type 5), puis affiche la valeur injectée par le bus de signaux.
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_SIGNAL_DISPLAY
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, fmt
from PyqtSimulator.nodes.signal_bus import inject_incoming
from PyQt5.QtCore import Qt, QPoint
from PyQt5.QtGui import QFontMetrics, QPainterPath
from PyQt5.QtCore import QRectF
from PyQt5.QtWidgets import QLabel


class _SignalHolder:
    """Conteneur MINIMAL de la valeur reçue — ce n'est pas un modèle physique, il
    ne fait aucun calcul. Il expose `value` pour que le bus de signaux puisse
    cibler l'afficheur (introspection `list_model_signals`)."""

    def __init__(self):
        self.value = None


@register_node(OP_NODE_SIGNAL_DISPLAY)
class CalcNode_SignalDisplay(CalcNode):
    icon = "icons/signal_afficheur.svg"
    op_code = OP_NODE_SIGNAL_DISPLAY
    op_title = "Afficheur"
    content_label_objname = "calc_node_signal_display"

    SOCKET_POS_INPUTS = []
    SOCKET_POS_OUTPUTS = []
    SIGNAL_SOCKET_POS = ("center", 100, -5, -5)
    INPUTS = []
    OUTPUTS = []          # terminal ; le socket de SIGNAL (type 5) est ajouté automatiquement
    #: « Arranger » le pose au-dessus du composant qu'il affiche (scene_layout).
    LAYOUT_SATELLITE = True
    COMPACT_UI = True
    COMPACT_SYMBOL_ONLY = True
    COMPACT_SHOW_RESULTS = True
    COMPACT_RESULT_COUNT = 1
    COMPACT_RESULTS_ABOVE_ICON = True
    COMPACT_LAYOUT_ALIGNMENT = Qt.AlignHCenter | Qt.AlignBottom
    COMPACT_SHOW_RESULT_LABELS = False
    COMPACT_SHOW_HINT = False
    COMPACT_ICON_SIZE = 0
    COMPACT_RESULTS_ICON_GAP = 0
    COMPACT_HEIGHT = 58
    COMPACT_WIDTH = 84
    COMPACT_RESULT_STYLE = (
        'QLabel { background-color: #161a1f; color: #7bf2ff; '
        'border: 1px solid #6a7a88; border-radius: 4px; '
        'padding: 1px 5px; font-size: 8px; font-weight: 600; '
        'qproperty-alignment: AlignCenter; }'
    )
    CHOICES = [
        ("op", "Operation", ["Aucune", "Multiplier", "Diviser"], "Multiplier"),
    ]
    FIELDS = [
        ("unit", "Unite affichee", ""),
        ("factor", "Facteur", 1),
        ("decimals", "Nombre de decimales", 2),
    ]
    RESULTS = [
        ("display", "Afficheur"),
        ("val", "Valeur"),
        ("src", "Source"),
    ]

    def __init__(self, scene):
        # Cible du bus de signaux (doit exister AVANT le dialogue de mapping).
        self._model = _SignalHolder()
        super().__init__(scene)

    def _fit_to_badge_text(self):
        """Ajuste la largeur du nœud au texte affiché pour obtenir un badge
        compact qui suit le nombre de chiffres."""
        content = getattr(self, "content", None)
        gr = getattr(self, "grNode", None)
        if content is None or gr is None:
            return
        lbl = getattr(content, "result_labels", {}).get("display")
        if lbl is None:
            return
        try:
            lbl.adjustSize()
            content.adjustSize()
            lay = content.layout()
            if lay is not None:
                lay.activate()
            hint = content.sizeHint()
            metrics = QFontMetrics(lbl.font())
            text = lbl.text() or "-"
            text_w = max(1, int(metrics.horizontalAdvance(text)))
            margins = lbl.contentsMargins()
            badge_w = text_w + int(margins.left()) + int(margins.right()) + 12
            # La largeur suit la zone réellement peinte par le texte, avec une
            # petite marge pour le contour du badge et la hitbox du node.
            w_from_badge = badge_w + 8
            w = max(84, int(hint.width()), int(w_from_badge))
            # Stabilise la verticale: seule la largeur suit le texte,
            # la hauteur reste celle du design compact pour eviter un "saut".
            base_h = int(getattr(self, "COMPACT_HEIGHT", 58))
            h = max(base_h, int(hint.height()))
            if abs(float(getattr(gr, "width", 0.0) or 0.0) - w) < 0.5 and abs(float(getattr(gr, "height", 0.0) or 0.0) - h) < 0.5:
                # Meme sans redimensionnement, le texte peut deplacer le badge:
                # on recale toujours les sockets sur la geometrie courante.
                self._relayout_sockets()
                return
            # Informe Qt que la hitbox (boundingRect) va changer avant resize.
            gr.prepareGeometryChange()
            gr.width = float(w)
            gr.height = float(h)
            content.setGeometry(0, 0, w, h)
            self._relayout_sockets()
        except Exception:
            pass

    def _incoming_signal_link(self):
        scene = getattr(self, "scene", None)
        for link in getattr(scene, "_signal_links", []) or []:
            if link.get("tgt") is self:
                return link
        return None

    def get_symbol_highlight_path(self):
        """Surbrillance ciblée sur le badge de valeur, pas sur la carte conteneur."""
        content = getattr(self, "content", None)
        if content is None:
            return None
        lbl = getattr(content, "result_labels", {}).get("display")
        if not isinstance(lbl, QLabel):
            return None
        try:
            lbl.adjustSize()
        except Exception:
            pass

        # Utilise la zone reellement peinte du badge (texte + padding CSS),
        # et non toute la largeur potentiellement transparente du QLabel.
        text = lbl.text() or "-"
        fm = QFontMetrics(lbl.font())
        text_w = max(1, int(fm.horizontalAdvance(text)))
        text_h = max(1, int(fm.height()))
        margins = lbl.contentsMargins()

        # padding horizontal/vertical du style COMPACT_RESULT_STYLE (~5px / 2px)
        # + bordure + petite marge anti-aliasing.
        badge_w = text_w + int(margins.left()) + int(margins.right()) + 12
        badge_h = text_h + int(margins.top()) + int(margins.bottom()) + 8

        # Centre sur la zone texte réelle. Si Qt n'a pas encore stabilisé
        # la géométrie du QLabel, on tombe sur un fallback centré en bas du
        # contenu (position du badge en layout compact) au lieu de revenir à
        # une surbrillance "carte".
        cg = content.geometry()
        content_w = float(max(1, cg.width()))
        content_h = float(max(1, cg.height()))

        r = lbl.geometry()
        if r.isValid() and r.width() > 1 and r.height() > 1:
            local_r = lbl.rect()
            text_x = local_r.center().x() - int(text_w / 2)
            text_bottom_y = local_r.center().y() + int(text_h / 2)
            bottom = lbl.mapTo(content, QPoint(text_x + int(text_w / 2), text_bottom_y))
            cx = float(bottom.x())
            cy = float(bottom.y()) - float(text_h) * 0.5
        else:
            cx = content_w * 0.5
            cy = content_h - (badge_h * 0.5) - 3.0

        # Clamp dans la zone contenu pour éviter tout débordement numérique.
        half_w = badge_w * 0.5
        half_h = badge_h * 0.5
        cx = max(half_w + 1.0, min(cx, content_w - half_w - 1.0))
        cy = max(half_h + 1.0, min(cy, content_h - half_h - 1.0))

        rr = QRectF(
            cx - half_w - 1.0,
            cy - half_h - 1.0,
            float(badge_w) + 2.0,
            float(badge_h) + 2.0,
        )

        p = QPainterPath()
        p.addRoundedRect(rr, 5.0, 5.0)
        return p

    def get_symbol_hit_path(self):
        """Hitbox de sélection élargie pour faciliter la sélection groupée.

        La surbrillance reste sur le badge (get_symbol_highlight_path), mais la
        zone cliquable suit la surface visible du nœud compact.
        """
        content = getattr(self, "content", None)
        if content is None:
            return None

        cg = content.geometry()
        w = float(max(1, cg.width()))
        h = float(max(1, cg.height()))
        rr = QRectF(0.0, 0.0, w, h)

        p = QPainterPath()
        p.addRoundedRect(rr, 5.0, 5.0)
        return p

    def getSocketPosition(self, index, position, num_out_of=1):
        """Place la socket signal exactement au centre-bas du badge affiche.
        Cela evite tout decalage quand la largeur du badge s'ajuste au texte."""
        sig_idx = getattr(self, "SIGNAL_SOCKET_INDEX", None)
        if index == sig_idx:
            content = getattr(self, "content", None)
            if content is not None:
                lbl = getattr(content, "result_labels", {}).get("display")
                if lbl is not None:
                    r = lbl.rect()
                    if r.isValid():
                        metrics = QFontMetrics(lbl.font())
                        text = lbl.text() or "-"
                        text_w = max(1, int(metrics.horizontalAdvance(text)))
                        text_h = max(1, int(metrics.height()))
                        text_x = r.center().x() - int(text_w / 2)
                        text_bottom_y = r.center().y() + int(text_h / 2)
                        # Utilise la zone de texte réellement dessinée, pas la
                        # largeur entière du QLabel, pour centrer la socket.
                        bottom = lbl.mapTo(content, QPoint(text_x + int(text_w / 2), text_bottom_y))
                        cg = content.geometry()
                        cx = float(cg.x() + bottom.x())
                        # Descend legerement la socket pour un alignement visuel
                        # sous le badge.
                        cy = float(cg.y() + bottom.y() + 2.0)
                        return [cx, cy]
        return super().getSocketPosition(index, position, num_out_of)

    def evalImplementation(self):
        value = None
        source = "—"

        # 1) Priorite au signal du BUS : un afficheur de signal doit d'abord
        # montrer la grandeur recue via la liaison de signal.
        self._model.value = None
        inject_incoming(self, self._model)     # applique <src.attr> -> self._model.value
        if self._model.value is not None:
            value = self._model.value
            link = self._incoming_signal_link()
            if link is not None:
                source = "%s.%s" % (getattr(link.get("src"), "op_title", "?"),
                                    link.get("src_attr"))

        op = self.choice("op", "Aucune")
        factor = self.num("factor")
        decimals = int(round(self.num("decimals")))
        if decimals < 0:
            decimals = 0
        if decimals > 12:
            decimals = 12
        shown_value = value
        if value is not None:
            if op == "Multiplier":
                shown_value = value * factor
            elif op == "Diviser":
                if factor == 0:
                    raise ValueError("Afficheur: facteur de division nul.")
                shown_value = value / factor

        # « Information affichée » de la liaison (libellé | unité | décimales | facteur) :
        # même ligne que pour l'afficheur multi-signaux ; vide = réglages du nœud
        libelle, unite_liaison = "", ""
        info = str((self._incoming_signal_link() or {}).get("info") or "").strip()
        if info and shown_value is not None:
            from PyqtSimulator.nodes.signal_display_multi import parse_lines
            _a, titre, unite_liaison, dec, fac = parse_lines("x|" + info)[0]
            libelle = titre or ""
            champs = [c.strip() for c in info.split("|")]
            if len(champs) > 2 and champs[2]:
                decimals = dec
            shown_value = float(shown_value) * fac

        value_fmt = "%%.%df" % decimals
        raw = fmt(shown_value, value_fmt) if shown_value is not None else "—"
        if shown_value is not None and "." in raw:
            raw = raw.rstrip("0").rstrip(".")
        unit = unite_liaison or self.get_param_text("unit", "").strip()
        shown = (raw + " " + unit).strip() if (shown_value is not None and unit) else raw
        if libelle:
            shown = "%s : %s" % (libelle, shown)
        self.show_result("display", shown)
        self._fit_to_badge_text()
        self.show_result("val", raw)
        op_changes_value = (
            (op == "Multiplier" and factor != 1)
            or (op == "Diviser" and factor not in (0, 1))
        )
        if shown_value is not None and op_changes_value:
            symbol = "x" if op == "Multiplier" else "/"
            source = "%s | %s %.6g" % (source, symbol, factor)
        self.show_result("src", source)
        if unit:
            self.grNode.setToolTip("Source: %s | Unite: %s" % (source, unit))
        else:
            self.grNode.setToolTip("Source: %s" % source)

        self.value = None
        self.markDirty(False)
        self.markInvalid(False)
        return None

    def onSignalInputsUpdated(self):
        """Temps réel : ré-affiche quand la source de signal change (nœuds async)."""
        try:
            self.markDirty()
            self.eval()
        except Exception:
            pass
