from PyQt5.QtGui import *
from PyQt5.QtCore import *
from PyQt5.QtWidgets import *
try:
    from PyQt5.QtSvg import QSvgRenderer
except Exception:
    QSvgRenderer = None
from contextlib import contextmanager
from collections import OrderedDict
import logging
import os
import math
from NodeEditor.nodeeditor.node_node import Node
from NodeEditor.nodeeditor.node_content_widget import QDMNodeContentWidget
from NodeEditor.nodeeditor.node_graphics_node import QDMGraphicsNode
from NodeEditor.nodeeditor.node_socket import (
    LEFT_TOP,
    LEFT_CENTER,
    LEFT_BOTTOM,
    RIGHT_TOP,
    RIGHT_CENTER,
    RIGHT_BOTTOM,
)
from NodeEditor.nodeeditor.utils import dumpException
from ThermodynamicCycles.saisie import (  # noqa: F401  (repris par les nœuds)
    SaisieIllisible, lire_liste, lire_nombre, verifier_courbe)

DEBUG_NODE_RUNTIME = False
#: mémoire d'évaluation à lectures identiques (`CalcNode.MEMO_EVAL`) ; `ESM_MEMO_EVAL=0` la coupe
MEMO_EVAL_ENABLED = os.environ.get("ESM_MEMO_EVAL", "1") != "0"
#: memoire d'UNE recherche de pression aval (downstream_imposed_pressure_bar)
_PROPAG_CACHE = {}
runtime_logger = logging.getLogger("energysystemmodels.pyqtsimulator")
# Trace des modifications de parametres (ex-``print`` « [PORT-MOD] ») : DEBUG.
_PORT_LOG = logging.getLogger("energysystemmodels.pyqtsimulator.params")


def dialog_may_eval(node):
    """Un dialogue de parametres peut-il RECALCULER le noeud a son ouverture ?

    Non dans une fenetre de calcul dont la saisie ne lance pas de simulation
    (defaut depuis le 16/11/2026) : le noeud d'une scene ouverte sans calcul
    est « a recalculer », et son `eval()` tirait, par le moteur historique,
    tout l'amont puis tout l'aval de la scene -- l'application se figeait a
    l'ouverture du dialogue d'un coude sur un reseau de 300 noeuds. Le
    dialogue affiche alors les derniers resultats publies, sans calcul.
    Hors fenetre (scene nue, scripts) : comportement historique (oui)."""
    request = getattr(getattr(node, "scene", None), "_request_async_recalc", None)
    window = getattr(request, "__self__", None)
    auto = getattr(window, "autoRecalcOnEdit", None)
    if not callable(auto):
        return True
    try:
        return bool(auto())
    except Exception:
        return False
# Contour des symboles, par (icone, taille, date du fichier) : voir
# CalcNode._build_legacy_symbol_geometry.
_SYMBOL_GEOMETRY_CACHE = {}


#: Pixels par unité de scène imposés aux icônes raster pendant un export imprimé
#: (posé/rétabli par ``scene_export.export_scene_svg``). None = comportement par défaut.
EXPORT_RASTER_PPU = None


class UpstreamUnavailable(Exception):
    """Courant amont absent (None) : le noeud amont n'est pas calcule.

    Traitee dans ``CalcNode.eval`` exactement comme toute autre exception
    (noeud invalide, message en infobulle), SAUF qu'aucune trace n'est
    imprimee : ce n'est pas un bogue du noeud aval, la cause est en amont.
    """


class CalcGraphicsNode(QDMGraphicsNode):
    def _custom_symbol_highlight_path(self):
        """Path de surbrillance spécifique fourni par le nœud, si disponible."""
        node = getattr(self, "node", None)
        if node is None:
            return None
        provider = getattr(node, "get_symbol_highlight_path", None)
        if not callable(provider):
            return None
        try:
            path = provider()
        except Exception:
            return None
        if isinstance(path, QPainterPath) and not path.isEmpty():
            return path
        return None

    def _custom_symbol_hit_path(self):
        """Path de hit-test spécifique fourni par le nœud, si disponible.

        Permet de dissocier la facilité de sélection (hitbox) de la
        surbrillance visuelle (highlight)."""
        node = getattr(self, "node", None)
        if node is None:
            return None
        provider = getattr(node, "get_symbol_hit_path", None)
        if not callable(provider):
            return None
        try:
            path = provider()
        except Exception:
            return None
        if isinstance(path, QPainterPath) and not path.isEmpty():
            return path
        return None

    def _sync_compact_symbol_geometry_runtime(self):
        """Resynchronise la shape compacte sur la géométrie réelle de l'icône.

        Evite les décalages lorsque le layout du contenu bouge (badge résultat,
        redimensionnement du node compact, etc.).
        """
        node = getattr(self, "node", None)
        if node is None or not bool(getattr(node.__class__, "COMPACT_UI", False)):
            return
        content = getattr(node, "content", None) if node is not None else None
        icon_lbl = getattr(content, "_compact_icon_label", None) if content is not None else None
        if not isinstance(icon_lbl, QLabel):
            return

        try:
            pix = icon_lbl.pixmap()
        except Exception:
            pix = None
        if pix is None or pix.isNull():
            return

        icon_geo = icon_lbl.geometry()
        if not icon_geo.isValid() or icon_geo.width() <= 0 or icon_geo.height() <= 0:
            return

        img = pix.toImage().convertToFormat(QImage.Format_ARGB32)
        if img.isNull() or img.width() <= 0 or img.height() <= 0:
            return

        off_x = float(icon_geo.x()) + max(0.0, (float(icon_geo.width()) - float(img.width())) * 0.5)
        off_y = float(icon_geo.y()) + max(0.0, (float(icon_geo.height()) - float(img.height())) * 0.5)

        cache_key = (
            round(off_x, 3),
            round(off_y, 3),
            int(img.width()),
            int(img.height()),
            int(pix.cacheKey()) if hasattr(pix, "cacheKey") else 0,
        )
        if getattr(node, "_compact_shape_cache_key", None) == cache_key:
            return

        path = QPainterPath()
        for yy in range(img.height()):
            run_start = -1
            for xx in range(img.width()):
                alpha = QColor.fromRgba(img.pixel(xx, yy)).alpha()
                if alpha > 32 and run_start < 0:
                    run_start = xx
                elif alpha <= 32 and run_start >= 0:
                    path.addRect(off_x + float(run_start), off_y + float(yy), float(xx - run_start), 1.0)
                    run_start = -1
            if run_start >= 0:
                path.addRect(off_x + float(run_start), off_y + float(yy), float(img.width() - run_start), 1.0)

        path = path.simplified()
        if path.isEmpty():
            return

        node._compact_shape_cache_key = cache_key
        node._compact_symbol_shape_path = path
        node._compact_symbol_bounds = path.boundingRect()
        node._node_symbol_shape_path = path
        node._node_symbol_bounds = path.boundingRect()
        node._node_symbol_draw_rect = QRectF(off_x, off_y, float(img.width()), float(img.height()))
        node._node_symbol_pixmap = pix

    def _symbol_visual_rect(self):
        """Rect visuel du symbole utilise pour hover/selection/hit-test."""
        self._sync_compact_symbol_geometry_runtime()
        rect = getattr(self.node, "_node_symbol_draw_rect", None)
        if isinstance(rect, QRectF) and rect.isValid() and not rect.isEmpty():
            return QRectF(rect)

        content = getattr(self.node, "content", None)
        icon_lbl = getattr(content, "_compact_icon_label", None) if content is not None else None
        if isinstance(icon_lbl, QLabel):
            try:
                g = icon_lbl.geometry()
                if g.isValid() and g.width() > 1 and g.height() > 1:
                    return QRectF(float(g.x()), float(g.y()), float(g.width()), float(g.height()))
            except Exception:
                pass

        return QRectF(0.0, 0.0, float(getattr(self, "width", 0.0) or 0.0), float(getattr(self, "height", 0.0) or 0.0))

    def _symbol_reference_rect(self):
        return self._symbol_visual_rect()

    def _apply_symbol_transform_on_painter(self, painter, reference_rect=None):
        angle = float(getattr(self.node, "_rotation", 0.0) or 0.0)
        mirror = bool(getattr(self.node, "_mirror", False))
        if not angle and not mirror:
            return

        rect = reference_rect
        if not (isinstance(rect, QRectF) and rect.isValid() and not rect.isEmpty()):
            rect = self._symbol_reference_rect()
        if not (isinstance(rect, QRectF) and rect.isValid() and not rect.isEmpty()):
            return

        center = rect.center()
        painter.translate(center)
        if mirror:
            painter.scale(-1.0, 1.0)
        painter.rotate(angle)
        painter.translate(-center)

    def _transform_symbol_path(self, path, reference_rect=None):
        """Applique la meme transformation que le symbole rendu (miroir + rotation)."""
        if not isinstance(path, QPainterPath) or path.isEmpty():
            return path

        angle = float(getattr(self.node, "_rotation", 0.0) or 0.0)
        mirror = bool(getattr(self.node, "_mirror", False))
        if not angle and not mirror:
            return path

        rect = reference_rect
        if not (isinstance(rect, QRectF) and rect.isValid() and not rect.isEmpty()):
            rect = path.boundingRect()
        if not (isinstance(rect, QRectF) and rect.isValid() and not rect.isEmpty()):
            return path

        center = rect.center()
        tr = QTransform()
        tr.translate(center.x(), center.y())
        if mirror:
            tr.scale(-1.0, 1.0)
        tr.rotate(angle)
        tr.translate(-center.x(), -center.y())
        return tr.map(path)

    #: Etiquette d'equipement (23/11/2026) : texte sobre, sans fond, toujours
    #: DROIT et lisible quelle que soit la rotation ou le miroir du symbole,
    #: pose contre le CONTOUR REEL du dessin transforme (dessous pour un
    #: symbole horizontal, a droite pour un symbole vertical).
    EQUIPMENT_NAME_GAP = 3.0
    #: decalage (px) du nom par rapport a une liaison qui descend du milieu du symbole
    EQUIPMENT_NAME_SHIFT = 7.0
    EQUIPMENT_NAME_COLOR = (60, 60, 60)

    def _symbol_drawn_bounds(self):
        """Rect englobant du dessin TEL QU'AFFICHE (rotation et miroir appliques),
        au plus pres du trace : le cadre du symbole est souvent carre alors que le
        dessin (un tuyau) n'en occupe qu'une bande."""
        ref = self._symbol_reference_rect()
        shape = getattr(self.node, "_node_symbol_shape_path", None)
        if isinstance(shape, QPainterPath) and not shape.isEmpty():
            draw_rect = getattr(self.node, "_node_symbol_draw_rect", None)
            tight = self._transform_symbol_path(shape, draw_rect).boundingRect()
            if tight.isValid() and not tight.isEmpty():
                return tight
        return self._transform_symbol_path_rect(ref, ref)

    def _equipment_name_layout(self):
        """Geometrie de l'etiquette : (drawn_rect, text_rect, font, lines, line_h,
        align), ou None si elle n'est pas affichee. Partagee par le trace et par
        `boundingRect` : l'etiquette fait partie de l'element (un cadrage serre ne
        la coupe pas)."""
        node = getattr(self, "node", None)
        if node is None:
            return None
        try:
            if not bool(node.is_equipment_name_visible()):
                return None
            name = str(node.get_display_name_text() or "").strip()
        except Exception:
            return None
        if not name:
            return None

        ref_rect = self._symbol_reference_rect()
        if float(ref_rect.width() or 0.0) <= 2.0 or float(ref_rect.height() or 0.0) <= 2.0:
            return None
        drawn = self._symbol_drawn_bounds()

        font = QFont("Segoe UI", 7)
        metrics = QFontMetrics(font)
        max_w = float(getattr(node, "EQUIPMENT_NAME_MAX_WIDTH", 150.0) or 150.0)
        text_max_w = max(1, int(max_w))

        # Wrap par mots, avec repli caractere par caractere si un mot est trop long.
        lines, current = [], ""
        for word in name.split():
            candidate = (current + " " + word).strip() if current else word
            if metrics.horizontalAdvance(candidate) <= text_max_w:
                current = candidate
                continue
            if current:
                lines.append(current)
                current = ""
            fragment = ""
            for ch in word:
                if metrics.horizontalAdvance(fragment + ch) <= text_max_w:
                    fragment += ch
                else:
                    if fragment:
                        lines.append(fragment)
                    fragment = ch
            current = fragment
        if current:
            lines.append(current)
        if not lines:
            lines = [name]
        if len(lines) > 3:
            lines = lines[:3]
            lines[-1] = metrics.elidedText(lines[-1], Qt.ElideRight, text_max_w)

        line_h = int(max(10, metrics.height()))
        text_w = float(max(metrics.horizontalAdvance(l) for l in lines)) + 2.0
        text_h = float(len(lines) * line_h)
        gap = float(getattr(node, "EQUIPMENT_NAME_GAP", self.EQUIPMENT_NAME_GAP))

        # A droite seulement pour un dessin nettement VERTICAL (tuyau tourne d'un
        # quart de tour) ; un symbole compact tourne (coude) garde l'etiquette
        # dessous, ou elle ne tombe pas sur sa sortie.
        dessous = node.liaison_dessous()
        if dessous and drawn.height() <= 1.5 * drawn.width() and node.liaison_a_droite():
            # liaisons vers le bas ET vers la droite (echangeur a quatre prises) : a droite, le nom
            # serait barre par la liaison de droite. Sous le symbole, a droite de la liaison qui descend.
            text_rect = QRectF(drawn.center().x() + self.EQUIPMENT_NAME_SHIFT, drawn.bottom() + gap,
                               text_w, text_h)
            align = Qt.AlignLeft | Qt.AlignVCenter
        elif drawn.height() > 1.5 * drawn.width() or dessous:
            # symbole vertical : a droite, centre en hauteur
            text_rect = QRectF(drawn.right() + gap, drawn.center().y() - text_h * 0.5,
                               text_w, text_h)
            align = Qt.AlignLeft | Qt.AlignVCenter
        else:
            text_rect = QRectF(drawn.center().x() - text_w * 0.5, drawn.bottom() + gap,
                               text_w, text_h)
            align = Qt.AlignHCenter | Qt.AlignVCenter
        return drawn, text_rect, font, lines, line_h, align

    def boundingRect(self):
        rect = super().boundingRect()
        try:
            layout = self._equipment_name_layout()
        except Exception:
            layout = None
        if layout is not None:
            rect = rect.united(layout[1])
        return rect

    def _transform_symbol_path_rect(self, rect, ref_rect):
        """Rect englobant de `rect` après rotation/miroir du symbole."""
        path = QPainterPath()
        path.addRect(rect)
        return self._transform_symbol_path(path, ref_rect).boundingRect()

    def _draw_equipment_name(self, painter):
        """Texte seul, gris fonce, jamais tourne ni retourne."""
        layout = self._equipment_name_layout()
        if layout is None:
            return
        _drawn, text_rect, font, lines, line_h, align = layout
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setRenderHint(QPainter.TextAntialiasing, True)
        painter.setFont(font)
        painter.setPen(QColor(*self.EQUIPMENT_NAME_COLOR))
        painter.setBrush(Qt.NoBrush)
        y = float(text_rect.y())
        for line in lines:
            painter.drawText(QRectF(float(text_rect.x()), y, float(text_rect.width()),
                                    float(line_h)), align, line)
            y += float(line_h)
        painter.restore()

    @staticmethod
    def _fit_rect_keep_aspect(target: QRectF, src_w: float, src_h: float) -> QRectF:
        """Retourne un rect centré dans `target` en conservant le ratio source."""
        if src_w <= 0.0 or src_h <= 0.0:
            return QRectF(target)
        tw, th = float(target.width()), float(target.height())
        if tw <= 0.0 or th <= 0.0:
            return QRectF(target)
        scale = min(tw / float(src_w), th / float(src_h))
        rw = float(src_w) * scale
        rh = float(src_h) * scale
        x = float(target.x()) + (tw - rw) * 0.5
        y = float(target.y()) + (th - rh) * 0.5
        return QRectF(x, y, rw, rh)

    @staticmethod
    def _effective_render_scale(painter: QPainter) -> float:
        """Estime l'echelle device effective (zoom vue * DPR) pour suréchantillonner.

        Evite le flou sur symboles SVG lors des zooms forts dans la QGraphicsView.
        """
        dpr = 1.0
        device = painter.device()
        if hasattr(device, "devicePixelRatioF"):
            dpr = float(device.devicePixelRatioF() or 1.0)

        zoom = 1.0
        try:
            t = painter.worldTransform()
            # Robustesse en cas de rotation/cisaillement : prend la norme locale.
            sx = math.hypot(float(t.m11()), float(t.m21()))
            sy = math.hypot(float(t.m12()), float(t.m22()))
            zoom = max(sx, sy, 1.0)
        except Exception:
            zoom = 1.0

        # Cap raisonnable pour contenir le coût CPU/memoire.
        scale = max(1.0, min(6.0, dpr * zoom))
        # Export imprimé (scene_export.export_scene_svg) : plancher de pixels par
        # unité de scène pour les icônes raster. None = comportement historique.
        if EXPORT_RASTER_PPU:
            scale = max(scale, min(8.0, float(EXPORT_RASTER_PPU)))
        return scale

    def shape(self):
        symbol_only = bool(getattr(self.node, "is_symbol_only_mode", lambda: False)())
        if symbol_only:
            path = self._custom_symbol_hit_path()
            if path is None:
                path = self._custom_symbol_highlight_path()
            if path is None:
                path = getattr(self.node, "_node_symbol_shape_path", None)
            full_surface_hit = bool(getattr(self.node.__class__, "SYMBOL_CLICK_FULL_SURFACE", True))

            # Mode strict: hit-test limite au contour réel du symbole.
            rect = path.boundingRect() if isinstance(path, QPainterPath) and not path.isEmpty() else self._symbol_visual_rect()
            if not (isinstance(rect, QRectF) and rect.isValid() and not rect.isEmpty()):
                bounds = getattr(self.node, "_node_symbol_bounds", None)
                if isinstance(bounds, QRectF) and bounds.isValid() and not bounds.isEmpty():
                    rect = QRectF(bounds)

            tpath = self._transform_symbol_path(path, rect)
            if not full_surface_hit and isinstance(tpath, QPainterPath) and not tpath.isEmpty():
                return tpath

            # Hit-test: en mode symbole, le contour SVG peut être fin/creux.
            # On rend TOUTE la surface du symbole cliquable pour faciliter
            # sélection, drag et double-clic même si l'intérieur est transparent.
            if isinstance(tpath, QPainterPath) and not tpath.isEmpty() and rect is not None:
                area = QPainterPath()
                area.addRoundedRect(rect, 3.0, 3.0)
                area = self._transform_symbol_path(area, rect)
                return area.united(tpath)

            if rect is not None:
                area = QPainterPath()
                area.addRoundedRect(rect, 3.0, 3.0)
                return self._transform_symbol_path(area, rect)
        return super().shape()

    def initSizes(self):
        super().initSizes()
        self.width = 160
        self.height = 84
        self.edge_roundness = 6
        self.edge_padding = 0
        self.title_horizontal_padding = 8
        self.title_vertical_padding = 10

    def initAssets(self):
        super().initAssets()
        base_dir = os.path.dirname(__file__)
        status_icon_candidates = [
            os.path.join(base_dir, "icons", "status_icons.png"),
            os.path.join(base_dir, "nodes", "icons", "status_icons.png"),
        ]
        icon_path = next((p for p in status_icon_candidates if os.path.exists(p)), status_icon_candidates[0])
        self.icons = QImage(icon_path)

    def paint(self, painter, QStyleOptionGraphicsItem, widget=None):
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setRenderHint(QPainter.SmoothPixmapTransform, True)
        symbol_only = bool(getattr(self.node, "is_symbol_only_mode", lambda: False)())

        if symbol_only:
            # Draw selection/hover around the symbol contour itself (not a rectangular card).
            # Some compact nodes (e.g. value display/sensors) may not expose a
            # usable SVG contour at hover time: fallback to their visible rect so
            # hover/selection feedback is always present.
            highlight_path = self._custom_symbol_highlight_path()
            symbol_path = getattr(self.node, "_node_symbol_shape_path", None)
            if isinstance(symbol_path, QPainterPath) and not symbol_path.isEmpty():
                if highlight_path is None:
                    highlight_path = symbol_path
            else:
                rect = self._symbol_visual_rect()
                if isinstance(rect, QRectF) and rect.isValid() and not rect.isEmpty():
                    highlight_path = QPainterPath()
                    highlight_path.addRoundedRect(rect, 3.0, 3.0)

            if isinstance(highlight_path, QPainterPath) and not highlight_path.isEmpty():
                rect = getattr(self.node, "_node_symbol_draw_rect", None)
                highlight_path = self._transform_symbol_path(highlight_path, rect)
                painter.setBrush(Qt.NoBrush)
                if self.hovered:
                    painter.setPen(self._pen_hovered)
                    painter.drawPath(highlight_path)
                    painter.setPen(self._pen_default)
                    painter.drawPath(highlight_path)
                elif self.isSelected():
                    painter.setPen(self._pen_selected)
                    painter.drawPath(highlight_path)
        else:
            super().paint(painter, QStyleOptionGraphicsItem, widget)

        # Mode compact legacy: affiche le symbole SVG central (rendu schéma).
        # Sa TEINTE reflète l'état de simulation : rouge = erreur, orange = à
        # recalculer, aucune teinte = valide (vert). L'info portée jadis par la
        # petite icône d'état est aussi disponible dans le modal de configuration.
        if getattr(self.node, "_legacy_compact", False):
            symbol_rect = getattr(self.node, "_node_symbol_draw_rect", None)
            symbol_pix = getattr(self.node, "_node_symbol_pixmap", None)
            symbol_icon_path = str(getattr(self.node, "_node_symbol_icon_path", "") or "")
            if isinstance(symbol_rect, QRectF):
                rendered_svg = False
                if symbol_icon_path.lower().endswith(".svg"):
                    rendered_svg = self._draw_symbol_svg(painter, symbol_rect, symbol_icon_path)

                if (not rendered_svg) and isinstance(symbol_pix, QPixmap) and not symbol_pix.isNull():
                    pix = self._apply_state_tint(symbol_pix)
                    self._draw_symbol_pixmap(painter, symbol_rect, pix)
            else:
                icon_path = getattr(self.node, "icon", "") or ""
                if isinstance(icon_path, str) and icon_path:
                    normalized = icon_path.replace("\\", os.sep).replace("/", os.sep)
                    if os.path.isabs(normalized):
                        resolved = normalized
                    else:
                        resolved = os.path.normpath(
                            os.path.join(os.path.dirname(__file__), "nodes", normalized)
                        )
                    pix = QPixmap(resolved)
                    side = 52
                    x = int((self.width - side) / 2)
                    y = int((self.height - self.title_height - side) / 2 + self.title_height)
                    rect = QRectF(x, y, side, side)
                    rendered_svg = False
                    if resolved.lower().endswith(".svg"):
                        rendered_svg = self._draw_symbol_svg(painter, rect, resolved)
                    if (not rendered_svg) and not pix.isNull():
                        pix = self._apply_state_tint(pix)
                        self._draw_symbol_pixmap(painter, rect, pix)

        # Petite icône d'état, uniquement hors symbol-only (les nœuds symbole
        # portent l'état par leur teinte ; l'icône ferait doublon et déborderait).
        if not symbol_only:
            offset = 24.0
            if self.node.isDirty(): offset = 0.0
            if self.node.isInvalid(): offset = 48.0

            icon_rect = QRectF(-10.0, -10.0, 24.0, 24.0)
            if hasattr(self.node, "get_status_icon_rect"):
                try:
                    custom_rect = self.node.get_status_icon_rect(default_rect=icon_rect)
                    if isinstance(custom_rect, QRectF):
                        icon_rect = custom_rect
                except Exception:
                    pass

            painter.drawImage(icon_rect, self.icons, QRectF(offset, 0, 24.0, 24.0))

        self._draw_equipment_name(painter)

    def _draw_symbol_pixmap(self, painter, rect, pix):
        """Dessine le symbole dans `rect`, tourné de la rotation du nœud (autour
        du centre de `rect`). Le grNode n'est PAS transformé (ses sockets/arêtes
        restent gérés en coordonnées via getSocketPosition)."""
        src = QRectF(0, 0, pix.width(), pix.height())
        draw_rect = self._fit_rect_keep_aspect(rect, float(pix.width()), float(pix.height()))
        angle = float(getattr(self.node, "_rotation", 0.0) or 0.0)
        mirror = bool(getattr(self.node, "_mirror", False))
        if not angle and not mirror:
            painter.drawPixmap(draw_rect, pix, src)
            return
        painter.save()
        self._apply_symbol_transform_on_painter(painter, draw_rect)
        painter.drawPixmap(draw_rect, pix, src)
        painter.restore()

    def _state_tint(self):
        """Couleur de teinte du symbole selon l'état de simulation du nœud.

        Rouge si erreur (invalide), orange si « à recalculer » (dirty), None si
        valide (on laisse le SVG dans ses couleurs d'origine — le « vert »)."""
        node = self.node
        try:
            if node.isInvalid():
                return QColor(210, 45, 45, 155)    # rouge : erreur de simulation
            if node.isDirty():
                return QColor(240, 150, 20, 135)   # orange : à recalculer
            # En thème clair, noircit les symboles (souvent blancs) pour conserver
            # un contraste net sur fond de scène blanc.
            return QColor(0, 0, 0, 255)
        except Exception:
            return None
        return QColor(0, 0, 0, 255)

    def _draw_symbol_svg(self, painter, rect: QRectF, svg_path: str) -> bool:
        """Rendu vectoriel SVG, teinté selon l'état pour éviter le gris/flou."""
        if QSvgRenderer is None or not svg_path:
            return False
        try:
            renderer = QSvgRenderer(svg_path)
            if not renderer.isValid():
                return False

            default_size = renderer.defaultSize()
            src_w = float(default_size.width()) if default_size.width() > 0 else float(rect.width())
            src_h = float(default_size.height()) if default_size.height() > 0 else float(rect.height())
            fitted_rect = self._fit_rect_keep_aspect(rect, src_w, src_h)

            render_scale = self._effective_render_scale(painter)

            w = max(2, int(round(fitted_rect.width() * render_scale)))
            h = max(2, int(round(fitted_rect.height() * render_scale)))
            image = QImage(w, h, QImage.Format_ARGB32_Premultiplied)
            image.fill(Qt.transparent)

            ip = QPainter(image)
            ip.setRenderHint(QPainter.Antialiasing, True)
            ip.setRenderHint(QPainter.SmoothPixmapTransform, True)
            renderer.render(ip, QRectF(0.0, 0.0, float(w), float(h)))

            tint = self._state_tint()
            if tint is not None:
                # Screen : le trait noir prend la teinte, un fond blanc reste blanc (SourceIn en
                # faisait un carré plein) ; DestinationIn rend la transparence du dessin.
                original = QImage(image)
                ip.setCompositionMode(QPainter.CompositionMode_Screen)
                ip.fillRect(image.rect(), tint)
                ip.setCompositionMode(QPainter.CompositionMode_DestinationIn)
                ip.drawImage(0, 0, original)
            ip.end()

            pix = QPixmap.fromImage(image)
            pix.setDevicePixelRatio(render_scale)
            self._draw_symbol_pixmap(painter, fitted_rect, pix)
            return True
        except Exception:
            return False

    def _apply_state_tint(self, pix):
        """Renvoie une copie du symbole teintée selon l'état, ou le pixmap tel
        quel si l'état est valide. La teinte (SourceAtop sur un calque
        transparent) ne touche que les pixels du symbole, pas le fond.
        Un fond blanc du dessin reste blanc (mode Screen)."""
        tint = self._state_tint()
        if tint is None or pix is None or pix.isNull():
            return pix
        tinted = QPixmap(pix.size())
        tinted.fill(Qt.transparent)
        p = QPainter(tinted)
        p.drawPixmap(0, 0, pix)
        p.setCompositionMode(QPainter.CompositionMode_Screen)
        p.fillRect(tinted.rect(), tint)
        p.setCompositionMode(QPainter.CompositionMode_DestinationIn)
        p.drawPixmap(0, 0, pix)
        p.end()
        return tinted


class CalcContent(QDMNodeContentWidget):
    def initUI(self):
        lbl = QLabel(self.node.content_label, self)
        lbl.setObjectName(self.node.content_label_objname)



class GenericNodeConfigDialog(QDialog):
    """Dialogue générique basé sur le contenu sérialisé du nœud."""

    def __init__(self, node, data, field_specs=None, result_specs=None, allow_raw_fallback=True, parent=None):
        super().__init__(parent)
        self.node = node
        self._widgets = {}
        self._widget_kinds = {}
        self._original_data = data or {}
        self._bindings = []
        self._field_specs = field_specs or {}
        self._result_specs = result_specs or []
        self._result_labels = {}
        self._allow_raw_fallback = bool(allow_raw_fallback)
        self._display_name_edit = None
        self._show_name_checkbox = None

        self.setWindowTitle(f"{node.op_title} - Configuration")
        self.resize(620, 700)

        root = QVBoxLayout(self)
        tabs = QTabWidget(self)
        root.addWidget(tabs)

        results_tab = QWidget(self)
        results_layout = QVBoxLayout(results_tab)
        results_layout.setContentsMargins(8, 8, 8, 8)
        results_layout.setSpacing(8)

        sep_results = QLabel("Résultats", results_tab)
        sep_results.setStyleSheet("font-weight: bold;")
        results_layout.addWidget(sep_results)

        self._results_text = QTextEdit(results_tab)
        self._results_text.setReadOnly(True)
        self._results_text.setLineWrapMode(QTextEdit.NoWrap)
        self._results_text.setMinimumHeight(280)
        self._results_text.setPlaceholderText("Les résultats du nœud apparaîtront ici.")
        results_layout.addWidget(self._results_text)

        results_layout.addStretch(1)

        config_tab = QWidget(self)
        config_layout = QVBoxLayout(config_tab)
        config_layout.setContentsMargins(8, 8, 8, 8)
        config_layout.setSpacing(8)

        form = QFormLayout()

        entries = self._flatten_for_edit(self._original_data)
        for path, label, value, editor in entries:
            key = tuple(path)
            kind = str(editor.get("kind", "line"))

            if kind == "combo":
                widget = QComboBox(self)
                for opt in editor.get("options", []):
                    widget.addItem(str(opt))
                current = str(value)
                if widget.findText(current) < 0 and current:
                    widget.addItem(current)
                widget.setCurrentText(current)
            else:
                widget = QLineEdit(str(value), self)

            self._widgets[key] = widget
            self._widget_kinds[key] = kind
            self._bindings.append((path, key))
            form.addRow(label, widget)

        if self._result_specs:
            for spec in self._result_specs:
                out = QLabel("-", self)
                out.setTextInteractionFlags(Qt.TextSelectableByMouse)
                attr = str(spec.get("attr", ""))
                if attr:
                    self._result_labels[attr] = out
                form.addRow(str(spec.get("label", "Résultat")), out)

        sep = QLabel("Affichage du nœud", self)
        sep.setStyleSheet("font-weight: bold;")
        form.addRow(sep)

        self._display_name_edit = QLineEdit(str(node.get_custom_display_name() or ""), self)
        self._display_name_edit.setPlaceholderText(str(getattr(node, "op_title", "") or ""))
        form.addRow("Nom du nœud", self._display_name_edit)

        self._show_name_checkbox = QCheckBox("Afficher le nom de l'équipement en bas du nœud", self)
        self._show_name_checkbox.setChecked(bool(node.is_equipment_name_visible()))
        form.addRow("Affichage du nom", self._show_name_checkbox)

        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        host = QWidget(self)
        host.setLayout(form)
        scroll.setWidget(host)
        config_layout.addWidget(scroll)

        tabs.addTab(results_tab, "Résultats")
        tabs.addTab(config_tab, "Configuration")
        tabs.setCurrentIndex(0)

        buttons = QDialogButtonBox(
            QDialogButtonBox.Ok | QDialogButtonBox.Cancel | QDialogButtonBox.Apply,
            parent=self,
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        buttons.button(QDialogButtonBox.Apply).clicked.connect(self._apply_only)
        root.addWidget(buttons)

        self.refresh_results()

    def values(self):
        # Retourne les valeurs dans la même structure que le serialize() d'origine.
        data = self._clone_shape(self._original_data)
        for path, key in self._bindings:
            widget = self._widgets[key]
            if self._widget_kinds.get(key) == "combo":
                value = widget.currentText()
            else:
                value = widget.text()
            self._set_at_path(data, path, value)
        return data

    def _apply_only(self):
        self.node.applySerializedConfig(self.values())
        self.apply_node_display_options()
        self.refresh_results()

    def apply_node_display_options(self):
        if self._display_name_edit is None or self._show_name_checkbox is None:
            return
        self.node.set_node_display_options(
            display_name=self._display_name_edit.text(),
            show_name=self._show_name_checkbox.isChecked(),
        )

    def refresh_results(self):
        try:
            if dialog_may_eval(self.node):
                self.node.eval()
        except Exception:
            pass

        content = getattr(self.node, "content", None)
        lines = []

        if content is not None and self._result_labels:
            for attr, out_lbl in self._result_labels.items():
                source = getattr(content, attr, None)
                if isinstance(source, QLabel):
                    txt = (source.text() or "").strip()
                    out_lbl.setText(txt if txt else "-")
                    label = next((str(spec.get("label", attr)) for spec in self._result_specs if str(spec.get("attr", "")) == attr), attr)
                    if txt:
                        lines.append(f"{label:<34} {txt}")
                else:
                    out_lbl.setText("-")

        if hasattr(self, "_results_text") and self._results_text is not None:
            self._results_text.setPlainText("\n".join(lines) if lines else "-")

    def _flatten_for_edit(self, data):
        entries = []

        def walk(obj, path):
            if isinstance(obj, dict):
                for k, v in obj.items():
                    walk(v, path + [("dict", k)])
                return
            if isinstance(obj, (list, tuple)):
                for i, v in enumerate(obj):
                    walk(v, path + [("idx", i)])
                return

            spec = self._spec_for_path(path)
            label = spec.get("label", self._path_to_label(path))
            editor = spec.get("editor", {"kind": "line"})
            entries.append((path, label, obj, editor))

        walk(data, [])

        # fallback minimal si la structure est vide/non standard
        if (not entries) and self._allow_raw_fallback:
            entries.append(([('raw', None)], "value", data))
        return entries

    def _spec_for_path(self, path):
        key = tuple(path)
        if key in self._field_specs:
            return self._field_specs[key]
        return {
            "label": self._path_to_label(path),
            "editor": {"kind": "line"},
        }

    @staticmethod
    def _path_to_label(path):
        parts = []
        for kind, token in path:
            if kind == "dict":
                parts.append(str(token))
            elif kind == "idx":
                parts.append(f"[{token}]")
        return ".".join(parts) if parts else "value"

    def _clone_shape(self, data):
        if isinstance(data, dict):
            return {k: self._clone_shape(v) for k, v in data.items()}
        if isinstance(data, list):
            return [self._clone_shape(v) for v in data]
        if isinstance(data, tuple):
            return [self._clone_shape(v) for v in data]
        return data

    def _set_at_path(self, data, path, value):
        if path == [("raw", None)]:
            return

        cur = data
        for i, (kind, token) in enumerate(path):
            last = i == len(path) - 1
            if kind == "dict":
                if last:
                    cur[token] = value
                else:
                    cur = cur[token]
            elif kind == "idx":
                if last:
                    cur[token] = value
                else:
                    cur = cur[token]


class CalcNode(Node):
    icon = ""
    op_code = 0
    op_title = "Undefined"
    content_label = ""
    content_label_objname = "calc_node_bg"

    # --- Rendu unifié : TOUT nœud s'affiche comme la forme de son symbole SVG ---
    # (contour = silhouette du SVG, sans carte rectangulaire ni étiquette sombre).
    # Ces trois familles de knobs sont surchargeables dans CHAQUE classe de nœud,
    # pour caler l'apparence sur la forme réelle du SVG :
    #   - SYMBOL_SIZE        : taille du symbole SVG en pixels
    #   - SOCKET_POS_INPUTS  : position des sockets d'entrée (cf. plus bas)
    #   - SOCKET_POS_OUTPUTS : position des sockets de sortie
    #   - STATUS_ICON_POS    : position de l'icône d'information (état)
    #   - STATUS_ICON_SIZE   : taille de l'icône d'information
    SYMBOL_ONLY_UI = True     # rendu par défaut = forme du SVG (mettre False = carte)

    # --- Choix à SÉLECTION MULTIPLE (cases à cocher du dialogue de paramètres) ---
    #   MULTI_CHOICES = [(clé, libellé, options, défaut)]   défaut = liste d'options
    # L'état vit dans le nœud (`_multi_choices`, liste ORDONNÉE : une option nouvellement
    # cochée s'ajoute à la fin), jamais dans un widget : `multi_choice(clé)`,
    # `set_multi_choice(clé, liste)`, clé JSON « multi_<clé> ».
    #   MULTI_CHOICE_UNITS = {clé: {option: [unités]}}   une unité PAR option cochée (la
    #       première est le défaut) : `multi_choice_unit(clé, option)`. Le JSON porte alors
    #       des couples [option, unité] ; sans table d'unités, une liste d'options.
    #   MULTI_CHOICE_ALIASES = {clé: {texte hérité: [options]}}   anciens choix combinés
    #   MULTI_CHOICE_NON_PRINCIPAL = {clé: [options]}   options jamais principales (textes)
    # Option principale : la première option cochée qui n'est pas « non principale » ; à
    # défaut, le défaut de la CHOICE de même clé (sinon la première option cochée).
    # Vues simples, pour les scènes héritées, le solveur nodal et les versions précédentes :
    # une clé aussi déclarée dans CHOICES n'a plus de liste déroulante ; `choice(clé)` et
    # « choice_<clé> » rendent l'option principale, `set_choice_text(clé, texte)` pose la
    # sélection équivalente (alias compris).
    #   MULTI_CHOICE_UNIT_CHOICE = {clé: clé de CHOICES}   ancienne liste « unité » : elle
    #       n'est plus dans le dialogue, vaut l'unité de l'option principale, et reste lue.
    MULTI_CHOICES = []
    MULTI_CHOICE_UNITS = {}
    MULTI_CHOICE_ALIASES = {}
    MULTI_CHOICE_NON_PRINCIPAL = {}
    MULTI_CHOICE_UNIT_CHOICE = {}
    SYMBOL_SIZE = 72          # taille du symbole SVG (px), par nœud
    _rotation = 0.0           # rotation du nœud en degrés (persistée dans le JSON)
    _mirror = False           # effet miroir horizontal (persisté dans le JSON)

    # Alias historiques (compat) — pilotent le même moteur symbol-only.
    LEGACY_COMPACT_UI = True
    LEGACY_SYMBOL_ONLY = True
    LEGACY_AUTO_SIZE_TO_SYMBOL = True
    LEGACY_ICON_SIZE = 100
    LEGACY_COMPACT_WIDTH = 180
    LEGACY_COMPACT_HEIGHT = 120

    # Generic per-node positioning overrides (easy tuning in each node class)
    # ----------------------------------------------------------------------
    # SOCKET_POS_INPUTS / SOCKET_POS_OUTPUTS: list indexed by socket index
    # accepted spec formats:
    #   1) y only
    #      - 0.0..1.0  -> ratio of node height
    #      - 1..100    -> percent of node height
    #      - >100      -> pixels
    #   2) (side, y)
    #      - side in {"left", "right"}
    #      - y format as above
    #   3) {"side": "left|right", "y": value}
    #
    # Examples:
    #   SOCKET_POS_INPUTS  = [("left", 22), ("left", 78)]
    #   SOCKET_POS_OUTPUTS = [0.5, {"side": "right", "y": 84}]
    #
    # STATUS_ICON_POS:
    #   - tuple/list (x, y)
    #   - or dict {"x": val, "y": val, "unit": "px|ratio|percent"}
    # STATUS_ICON_SIZE:
    #   - icon size in pixels
    SOCKET_POS_INPUTS = None
    SOCKET_POS_OUTPUTS = None

    # Optional info icon placement. Accepts tuple/list (x, y) in px,
    # or dict with x/y and optional unit in {"px", "ratio", "percent"}.
    STATUS_ICON_POS = None
    STATUS_ICON_SIZE = 24

    GraphicsNode_class = CalcGraphicsNode
    NodeContent_class = CalcContent

    def __init__(self, scene, inputs=None, outputs=None):
        if inputs is None or outputs is None:
            if self._is_declarative_node_class():
                inputs = list(getattr(self.__class__, "INPUTS", [2]))
                outputs = list(getattr(self.__class__, "OUTPUTS", [1]))
            else:
                if inputs is None:
                    inputs = [2, 2]
                if outputs is None:
                    outputs = [1]

        if self._is_declarative_node_class():
            self._params = {}
            self._choices = {}
            self._multi_choices = {}
            self._multi_units = {}
            self._result_values = {}

        # SOCKET DE SIGNAL generique (bidirectionnelle, couleur distincte) : ajoutee
        # a la fin des sorties de TOUS les noeuds, sauf ceux qui l'excluent
        # (HAS_SIGNAL_SOCKET = False). Les grandeurs transportables sont propres a
        # chaque modele (introspection cote bus de signaux).
        # (voir les proprietes `material_inputs` / `material_outputs` plus bas :
        #  elles ecartent cette socket de signal des sockets MATIERE)
        self.SIGNAL_SOCKET_INDEX = None
        if getattr(self.__class__, "HAS_SIGNAL_SOCKET", True):
            outputs = list(outputs) + [5]        # 5 = type de socket 'signal'
            self.SIGNAL_SOCKET_INDEX = len(outputs) - 1

        super().__init__(scene, self.__class__.op_title, inputs, outputs)

        self._display_name = ""
        #: nom affiché dès la pose (demande de Zoheir du 24/12/2026), sauf capteurs et afficheurs
        self._show_equipment_name = not getattr(type(self), "LAYOUT_SATELLITE", False)

        self.value = None

        # SOCKET DE SIGNAL : meme taille que les autres sockets (rayon par defaut),
        # avec une infobulle explicative.
        if self.SIGNAL_SOCKET_INDEX is not None:
            try:
                sig = self.outputs[self.SIGNAL_SOCKET_INDEX]
                if getattr(sig, "grSocket", None) is not None:
                    sig.grSocket.setToolTip(
                        "Socket de SIGNAL : relie a une autre socket de signal pour "
                        "transferer une grandeur (parametre ou resultat) entre modeles."
                    )
                    sig.grSocket.update()
            except Exception:
                pass

        # it's really important to mark all nodes Dirty by default
        self.markDirty()

        # Migration globale non-ESM: rendu compact type schéma pour tous les nœuds legacy.
        self._legacy_compact = False
        if self._should_use_legacy_compact_mode():
            self._apply_legacy_compact_mode()

        if self._is_declarative_node_class():
            self._init_param_state()
            self.eval()

    @classmethod
    def _is_declarative_node_class(cls):
        # Un nœud déclaratif fournit sa topologie métier via INPUTS/OUTPUTS
        # ET réutilise le moteur générique de CalcNode (pas un initInnerClasses custom).
        has_declarative_io = ("INPUTS" in cls.__dict__) and ("OUTPUTS" in cls.__dict__)
        uses_generic_inner = getattr(cls, "initInnerClasses", None) is CalcNode.initInnerClasses
        return has_declarative_io and uses_generic_inner

    def _should_use_legacy_compact_mode(self):
        # Les nœuds à cadran/afficheur sur la face (COMPACT_UI, ou qui affichent
        # des résultats via COMPACT_SHOW_RESULTS) gèrent leur propre rendu et sont
        # la seule exception au symbol-only.
        if (bool(getattr(self.__class__, "COMPACT_UI", False))
                or bool(getattr(self.__class__, "COMPACT_SHOW_RESULTS", False))):
            return False
        # Tous les autres nœuds — legacy ET déclaratifs — partagent le rendu
        # « symbol-only » : le contour du nœud EST la forme du SVG.
        return bool(getattr(self.__class__, "SYMBOL_ONLY_UI",
                            getattr(self.__class__, "LEGACY_COMPACT_UI", True)))

    def _init_param_state(self):
        for key, _, default in getattr(self.__class__, "FIELDS", []):
            self._params.setdefault(key, str(default))
        for key, _, _, default in getattr(self.__class__, "CHOICES", []):
            self._choices.setdefault(key, str(default))
        for key, _, _, default in getattr(self.__class__, "MULTI_CHOICES", []):
            self._multi_choices.setdefault(key, self._multi_normalise(key, default))
            self._multi_units.setdefault(key, {})

    # ------------------------------------------------------------------ #
    # Choix à sélection multiple (voir MULTI_CHOICES)
    # ------------------------------------------------------------------ #
    @classmethod
    def _multi_spec(cls, key):
        for spec in getattr(cls, "MULTI_CHOICES", None) or []:
            if spec[0] == key:
                return spec
        return None

    @classmethod
    def _multi_linked_default(cls, key):
        """Défaut de la CHOICE de même clé (vue simple), ou None si la clé n'est que multiple."""
        for spec in getattr(cls, "CHOICES", None) or []:
            if spec[0] == key:
                return str(spec[3])
        return None

    @classmethod
    def _multi_unit_owner(cls, choice_key):
        """Clé du choix multiple dont `choice_key` est l'ancienne liste d'unités, ou None."""
        for key, unit_key in (getattr(cls, "MULTI_CHOICE_UNIT_CHOICE", None) or {}).items():
            if unit_key == choice_key and cls._multi_spec(key) is not None:
                return key
        return None

    @classmethod
    def _multi_split(cls, key, selection):
        """(options, {option: unité}) d'une sélection : textes ou couples [option, unité],
        alias développés, sans doublon, ordre conservé."""
        aliases = (getattr(cls, "MULTI_CHOICE_ALIASES", None) or {}).get(key, {})
        if selection is None:
            selection = []
        elif isinstance(selection, str):
            selection = [selection]
        options, units = [], {}
        for item in selection:
            unit = None
            if isinstance(item, (list, tuple)):
                unit = str(item[1]) if len(item) > 1 and item[1] is not None else None
                item = item[0] if item else ""
            for option in aliases.get(str(item), [str(item)]):
                if str(option) not in options:
                    options.append(str(option))
            if unit is not None and str(item) not in aliases:
                units[str(item)] = unit
        return options, units

    @classmethod
    def _multi_normalise(cls, key, selection):
        return cls._multi_split(key, selection)[0]

    @classmethod
    def multi_choice_principal(cls, key, selection):
        """Option principale d'une sélection (voir MULTI_CHOICES)."""
        selection = cls._multi_normalise(key, selection)
        exclus = (getattr(cls, "MULTI_CHOICE_NON_PRINCIPAL", None) or {}).get(key, ())
        for option in selection:
            if option not in exclus:
                return option
        linked = cls._multi_linked_default(key)
        if linked is not None:
            return linked
        return selection[0] if selection else ""

    @classmethod
    def multi_choice_unit_options(cls, key, option):
        """Unités proposées pour une option (liste vide : pas d'unité)."""
        table = (getattr(cls, "MULTI_CHOICE_UNITS", None) or {}).get(key) or {}
        return [str(u) for u in table.get(option) or []]

    def multi_choice(self, key, default=None):
        """Sélection courante (copie de la liste ordonnée) du choix multiple `key`."""
        if key in self._multi_choices:
            return list(self._multi_choices[key])
        if default is None:
            spec = self._multi_spec(key)
            default = spec[3] if spec is not None else []
        return self._multi_normalise(key, default)

    def multi_choice_unit(self, key, option):
        """Unité de l'option : celle posée pour elle si elle est admise ; pour l'option
        principale, à défaut, l'ancienne liste d'unités (`MULTI_CHOICE_UNIT_CHOICE`) si elle
        est admise ; sinon la première unité de l'option ('' sans unité)."""
        units = self.multi_choice_unit_options(key, option)
        if not units:
            return ""
        explicit = self._multi_units.get(key, {}).get(option)
        if explicit in units:
            return explicit
        legacy = (getattr(self.__class__, "MULTI_CHOICE_UNIT_CHOICE", None) or {}).get(key)
        if legacy and option == self.multi_choice_principal(key, self.multi_choice(key)):
            if self._choices.get(legacy) in units:
                return self._choices[legacy]
        return units[0]

    def multi_choice_units(self, key):
        """{option cochée: unité} dans l'ordre de la sélection."""
        return OrderedDict((option, self.multi_choice_unit(key, option)) for option in self.multi_choice(key))

    def set_multi_choice(self, key, selection, units=None):
        """Pose la sélection du choix multiple `key`, sans relancer le calcul.

        `selection` : liste ordonnée d'options ou de couples [option, unité] ; `units` :
        {option: unité} en complément. Une option gardée conserve son unité si rien n'est
        dit pour elle. Sélection vide d'un choix lié à une CHOICE : défaut de cette CHOICE."""
        new, given = self._multi_split(key, selection)
        given.update({str(k): str(v) for k, v in (units or {}).items()})
        if not new and self._multi_linked_default(key) is not None:
            new = self._multi_normalise(key, self._multi_linked_default(key))
        old = self._multi_choices.get(key)
        kept = {o: u for o, u in self._multi_units.get(key, {}).items() if o in new}
        kept.update({o: u for o, u in given.items() if o in new})
        self._multi_choices[key] = new
        self._multi_units[key] = kept
        if self._multi_linked_default(key) is not None:
            self._choices[key] = self.multi_choice_principal(key, new)
        _PORT_LOG.debug(
            "[PORT-MOD] node=%s id=%s multi=%s old=%r new=%r units=%r",
            self.__class__.__name__, getattr(self, "id", "?"), str(key), old, new, kept)

    def set_multi_choice_unit(self, key, option, unit):
        """Pose l'unité d'une option du choix multiple `key`, sans relancer le calcul."""
        self._multi_units.setdefault(key, {})[str(option)] = str(unit)

    def set_multi_choice_value(self, key, selection, units=None):
        """Pose la sélection du choix multiple `key` et déclenche le recalcul."""
        self.set_multi_choice(key, selection, units)
        self.onInputChanged()

    def initInnerClasses(self):
        if self._is_declarative_node_class():
            from PyqtSimulator.nodes.esm_node_helpers import ParamContent

            self.content = ParamContent(self)
            self.grNode = CalcGraphicsNode(self)

            # Défaut aligné sur ParamContent : hors cadran/afficheur, le nœud est
            # rendu en symbol-only par _apply_legacy_compact_mode ci-dessous.
            compact_ui = (bool(getattr(self.__class__, "COMPACT_UI", False))
                          or bool(getattr(self.__class__, "COMPACT_SHOW_RESULTS", False)))
            if compact_ui:
                compact_results = list(getattr(self.__class__, "RESULTS", []))
                show_results = bool(getattr(self.__class__, "COMPACT_SHOW_RESULTS", False))
                max_results = int(getattr(self.__class__, "COMPACT_RESULT_COUNT", 0))
                shown = min(len(compact_results), max_results) if show_results and max_results > 0 else 0

                if bool(getattr(self.__class__, "COMPACT_SYMBOL_ONLY", True)):
                    self.grNode.title_item.setVisible(False)
                    self.grNode.title_height = 0
                    self.grNode.title_vertical_padding = 0
                    self.grNode.title_horizontal_padding = 0
                    self.grNode.edge_padding = 0

                rows = 1 + (shown * 2)
                min_h = 62 + rows * 24
                self.grNode.height = max(int(getattr(self.__class__, "COMPACT_HEIGHT", 110)), min_h)
                self.grNode.width = int(getattr(self.__class__, "COMPACT_WIDTH", 220))

                if bool(getattr(self.__class__, "COMPACT_SYMBOL_ONLY", True)):
                    self.content.adjustSize()
                    hint = self.content.sizeHint()
                    fit_w = max(1, int(hint.width()))
                    fit_h = max(1, int(hint.height()))

                    symbol_bounds = getattr(self, "_compact_symbol_bounds", None)
                    if symbol_bounds is not None and symbol_bounds.isValid():
                        fit_w = max(fit_w, int(symbol_bounds.width()))
                        fit_h = max(fit_h, int(symbol_bounds.height()))

                    self.grNode.width = fit_w
                    self.grNode.height = fit_h
                    self.content.setGeometry(0, 0, fit_w, fit_h)
            else:
                self.grNode.height = int(getattr(self.__class__, "HEIGHT", 320))
                self.grNode.width = int(getattr(self.__class__, "WIDTH", 220))

            for edit in self.content.edits.values():
                edit.textChanged.connect(self.onInputChanged)
            for combo in self.content.combos.values():
                combo.currentIndexChanged.connect(self.onInputChanged)
            return

        super().initInnerClasses()

    def get_param_text(self, key, default=""):
        return self._params.get(key, str(default))

    def get_choice_text(self, key, default=""):
        if key in getattr(self, "_multi_choices", ()) and self._multi_linked_default(key) is not None:
            # vue simple d'un choix multiple : son option principale
            return self.multi_choice_principal(key, self._multi_choices[key])
        owner = self._multi_unit_owner(key)
        if owner is not None and owner in getattr(self, "_multi_choices", ()):
            # ancienne liste d'unités : l'unité de l'option principale
            principal = self.multi_choice_principal(owner, self._multi_choices[owner])
            if self.multi_choice_unit_options(owner, principal):
                return self.multi_choice_unit(owner, principal)
        return self._choices.get(key, str(default))

    def set_param_text(self, key, value):
        old = self._params.get(key, None)
        new = str(value)
        self._params[key] = new
        # Trace de debogage, au niveau DEBUG (16/11/2026) : un ``print`` par
        # parametre ecrivait des dizaines de milliers de lignes a l'ouverture
        # d'une grande scene -- lent dans une console Windows.
        _PORT_LOG.debug(
            "[PORT-MOD] node=%s id=%s param=%s old=%r new=%r",
            self.__class__.__name__, getattr(self, "id", "?"), str(key), old, new)

    def set_choice_text(self, key, value):
        old = self._choices.get(key, None)
        new = str(value)
        self._choices[key] = new
        if self._multi_spec(key) is not None:
            # choix multiple écrit par sa vue simple (scène héritée, générateur) : sélection
            # équivalente, unités remises à leur défaut (l'ancienne liste d'unités s'applique)
            self._multi_choices[key] = self._multi_normalise(key, new)
            self._multi_units[key] = {}
        owner = self._multi_unit_owner(key)
        if owner is not None:
            # ancienne liste d'unités : elle reprend la main sur l'unité de l'option principale
            principal = self.multi_choice_principal(owner, self.multi_choice(owner))
            self._multi_units.setdefault(owner, {}).pop(principal, None)
        _PORT_LOG.debug(
            "[PORT-MOD] node=%s id=%s choice=%s old=%r new=%r",
            self.__class__.__name__, getattr(self, "id", "?"), str(key), old, new)

    def serialize_param_state(self):
        data = OrderedDict()
        for key, _, default in getattr(self.__class__, "FIELDS", []):
            data[key] = self.get_param_text(key, default)
        for key, _, _, default in getattr(self.__class__, "CHOICES", []):
            data["choice_" + key] = self.get_choice_text(key, default)
        for key, _, _, default in getattr(self.__class__, "MULTI_CHOICES", []):
            # Toujours écrite : c'est elle qui fait foi. « choice_<clé> » (option principale) et
            # l'ancienne liste d'unités restent écrites à côté pour le solveur nodal et pour
            # qu'une version précédente rouvre la scène avec la bonne grandeur principale.
            selection = self.multi_choice(key, default)
            if (getattr(self.__class__, "MULTI_CHOICE_UNITS", None) or {}).get(key):
                data["multi_" + key] = [[o, self.multi_choice_unit(key, o)] for o in selection]
            else:
                data["multi_" + key] = list(selection)
        return data

    def deserialize_param_state(self, data):
        for key, _, default in getattr(self.__class__, "FIELDS", []):
            if key in data:
                self.set_param_text(key, data[key])
            else:
                self.set_param_text(key, self.get_param_text(key, default))
        for key, _, _, default in getattr(self.__class__, "CHOICES", []):
            packed = "choice_" + key
            if packed in data:
                self.set_choice_text(key, data[packed])
            elif self._multi_spec(key) is None and self._multi_unit_owner(key) is None:
                self.set_choice_text(key, self.get_choice_text(key, default))
        for key, _, _, default in getattr(self.__class__, "MULTI_CHOICES", []):
            packed = data.get("multi_" + key)
            linked = self._multi_linked_default(key) is not None
            if isinstance(packed, (list, tuple)) and packed:
                # Liée à une CHOICE, la liste ne vaut que si son option principale est celle de
                # « choice_<clé> » : sinon ce choix a été réécrit après coup par un outil qui
                # ignore la liste, et c'est lui qui est suivi.
                if (not linked or "choice_" + key not in data
                        or self.multi_choice_principal(key, packed)
                        == self.multi_choice_principal(key, str(data["choice_" + key]))):
                    self.set_multi_choice(key, packed)
                    # même règle pour l'ancienne liste d'unités, quand elle contredit la liste
                    legacy = (getattr(self.__class__, "MULTI_CHOICE_UNIT_CHOICE", None) or {}).get(key)
                    principal = self.multi_choice_principal(key, self.multi_choice(key))
                    if (legacy and "choice_" + legacy in data
                            and str(data["choice_" + legacy]) in self.multi_choice_unit_options(key, principal)):
                        self._multi_units.get(key, {}).pop(principal, None) if (
                            str(data["choice_" + legacy]) != self._multi_units.get(key, {}).get(principal)) else None
            elif not linked:
                self.set_multi_choice(key, self.multi_choice(key, default))

    def openParametersDialog(self):
        from PyqtSimulator.nodes.esm_node_helpers import ParamDialog
        dlg = ParamDialog(self)
        dlg.exec_()

    def get_custom_display_name(self):
        return str(getattr(self, "_display_name", "") or "")

    def get_display_name_text(self):
        custom = self.get_custom_display_name().strip()
        if custom:
            return custom
        return str(getattr(self, "op_title", "") or "")

    def is_equipment_name_visible(self):
        return bool(getattr(self, "_show_equipment_name", False))

    def liaison_dessous(self):
        """Une liaison de fluide part-elle vers le bas ? Le nom s'écrit alors à droite, pas dessus."""
        dessin = self.grNode._symbol_drawn_bounds()
        for sock in list(self.inputs) + list(self.outputs):
            if not sock.edges or sock.socket_type in (5, 7):
                continue
            x, y = self.getSocketPosition(sock.index, sock.position, sock.count_on_this_node_side)[:2]
            if y >= dessin.bottom() - 4.0 and dessin.left() + 4.0 < x < dessin.right() - 4.0:
                return True
        return False

    def liaison_a_droite(self):
        """Une liaison de fluide part-elle vers la droite ? Avec une liaison dessous, le nom passe sous le symbole."""
        dessin = self.grNode._symbol_drawn_bounds()
        for sock in list(self.inputs) + list(self.outputs):
            if not sock.edges or sock.socket_type in (5, 7):
                continue
            x, y = self.getSocketPosition(sock.index, sock.position, sock.count_on_this_node_side)[:2]
            if x >= dessin.right() - 4.0 and dessin.top() + 4.0 < y < dessin.bottom() - 4.0:
                return True
        return False

    def set_node_display_options(self, display_name=None, show_name=None):
        if display_name is not None:
            self._display_name = str(display_name)
        if show_name is not None:
            self._show_equipment_name = bool(show_name)

        self._autosize_compact_node_width()

        content = getattr(self, "content", None)
        if content is not None and hasattr(content, "refreshCompactIcon"):
            try:
                content.refreshCompactIcon()
            except Exception:
                pass

        if getattr(self, "grNode", None) is not None:
            try:
                self.grNode.prepareGeometryChange()      # la légende fait partie du cadre
                self.grNode.update()
            except Exception:
                pass

    def _autosize_compact_node_width(self):
        """Ajuste la largeur du node compact pour contenir l'afficheur."""
        compact_ui = bool(getattr(self.__class__, "COMPACT_UI", False) or getattr(self, "_legacy_compact", False))
        if not compact_ui:
            return
        if not bool(getattr(self.__class__, "COMPACT_AUTO_WIDTH", True)):
            return

        content = getattr(self, "content", None)
        gr = getattr(self, "grNode", None)
        if content is None or gr is None:
            return

        current_w = float(getattr(gr, "width", 0.0) or 0.0)
        if current_w <= 1.0:
            return

        desired_w = current_w
        base_w = float(getattr(self.__class__, "COMPACT_WIDTH", 0.0) or 0.0)
        if base_w > 0.0:
            desired_w = max(desired_w, base_w)

        # Largeur minimale pour contenir le badge 'display' (si present).
        try:
            result_labels = getattr(content, "result_labels", {})
            display_lbl = result_labels.get("display") if isinstance(result_labels, dict) else None
            if isinstance(display_lbl, QLabel):
                display_lbl.adjustSize()
                badge_w = float(max(display_lbl.width(), display_lbl.sizeHint().width()))
                if badge_w > 0.0:
                    desired_w = max(desired_w, badge_w + 18.0)
        except Exception:
            pass

        # Le nom est dessine HORS du nœud (`_draw_equipment_name`) : l'elargir pour lui decalait
        # les raccords du symbole des que le nom etait long (24/12/2026).

        target_w = int(math.ceil(desired_w))
        if target_w <= 0 or abs(current_w - target_w) < 0.5:
            return

        try:
            gr.prepareGeometryChange()
        except Exception:
            pass
        gr.width = float(target_w)
        try:
            content.setGeometry(0, 0, int(gr.width), int(getattr(gr, "height", 0.0) or 0.0))
        except Exception:
            pass

        try:
            self._relayout_sockets()
        except Exception:
            pass

    def fit_compact_dial(self, line_count, unchanged_up_to=2):
        """Adapte la hauteur d'un nœud à cadran au nombre de lignes de son afficheur.

        Jusqu'à `unchanged_up_to` lignes, rien n'est touché (géométrie historique : le
        contenu s'étire seul, la hauteur déclarée du nœud ne bouge pas). Au-delà, le
        contenu prend la hauteur que demande le cadran, le nœud suit, et les raccords
        sont replacés sur le symbole, qui descend sous le cadran sans être recouvert.
        Un retour à peu de lignes rend la hauteur d'origine."""
        gr = getattr(self, "grNode", None)
        content = getattr(self, "content", None)
        base = getattr(self, "_compact_base_height", None)
        if gr is None or content is None or (line_count <= unchanged_up_to and base is None):
            return
        try:
            if base is None:
                base = self._compact_base_height = float(gr.height)
            content.layout.activate()
            hint = content.sizeHint()
            needed_w, needed_h = int(hint.width()), int(hint.height())
            target = base if line_count <= unchanged_up_to else max(base, float(needed_h))
            if abs(float(gr.height) - target) > 0.5:
                gr.prepareGeometryChange()
                gr.height = target
            content.setGeometry(0, 0, needed_w, needed_h)
            self._relayout_sockets()
        except Exception:
            pass        # substitut de Qt (site) : pas de géométrie à tenir

    def set_param(self, key, value):
        """Fixe un paramètre FIELDS et déclenche le recalcul (API programmatique
        unifiée, remplace l'accès direct aux widgets `content.*_edit`)."""
        self.set_param_text(key, str(value))
        self.onInputChanged()

    def set_choice_value(self, key, value):
        """Fixe une liste déroulante CHOICES et déclenche le recalcul."""
        self.set_choice_text(key, str(value))
        self.onInputChanged()

    def num(self, key, default=0.0):
        """Nombre saisi dans le champ `key` : « 7,5 » et « 7.5 » se valent, un
        champ vide rend `default`, un texte illisible lève `SaisieIllisible`
        (il valait `default`, sans message, jusqu'au 10/12/2026)."""
        if hasattr(self, "content") and key in self.content.edits:
            self._params[key] = self.content.edits[key].text()
        return lire_nombre(self.get_param_text(key, default), default, self._libelle_champ(key))

    def _libelle_champ(self, key):
        for cle, libelle, _ in getattr(self.__class__, "FIELDS", []):
            if cle == key:
                return libelle
        return key

    def verifier_saisies(self):
        """Refuse le calcul si un champ numérique contient un texte illisible.

        Appelé par `eval` AVANT tout calcul : plusieurs nœuds lisent leurs champs
        dans un `try` large, qui masquerait l'erreur. Un champ est numérique si
        son défaut déclaré l'est ; les champs imposés par le réseau sont ignorés."""
        if not hasattr(self, "_params"):
            return                      # contenu propre au nœud (météo 180) : il lit ses champs lui-même
        for key, _, default in getattr(self.__class__, "FIELDS", []):
            if isinstance(default, bool) or not isinstance(default, (int, float)):
                continue
            try:
                self.num(key, default)
            except SaisieIllisible:
                if key not in self.network_locked_fields():
                    raise

    def choice(self, key, default=None):
        if hasattr(self, "content") and key in self.content.combos:
            self._choices[key] = self.content.combos[key].currentText()
        return self.get_choice_text(key, default)

    def get_result_text(self, key, default="-"):
        return str(self._result_values.get(key, default))

    def show_result(self, key, text):
        self._result_values[key] = text
        if hasattr(self, "content"):
            lbl = self.content.result_labels.get(key)
            if lbl is not None:
                lbl.setText(text)
        if key == "display":
            self._autosize_compact_node_width()

    def is_symbol_only_mode(self):
        if getattr(self, "_legacy_compact", False):
            return bool(getattr(self.__class__, "LEGACY_SYMBOL_ONLY", True))
        if hasattr(self.__class__, "COMPACT_UI"):
            return bool(getattr(self.__class__, "COMPACT_UI", False) and getattr(self.__class__, "COMPACT_SYMBOL_ONLY", False))
        return False

    def _resolve_legacy_icon_path(self):
        raw = str(getattr(self, "icon", "") or "")
        if not raw:
            return ""

        normalized = raw.replace("\\", os.sep).replace("/", os.sep)
        if os.path.isabs(normalized) and os.path.exists(normalized):
            return normalized

        base = os.path.join(os.path.dirname(__file__), "nodes")
        candidate1 = os.path.normpath(os.path.join(base, normalized))
        if os.path.exists(candidate1):
            return candidate1

        candidate2 = os.path.normpath(os.path.join(base, "icons", os.path.basename(normalized)))
        if os.path.exists(candidate2):
            return candidate2

        return ""

    def _render_icon_pixmap(self, icon_path, side_px):
        """Rend un symbole en pixmap pour calcul de contour/backup.

        Pour les SVG, on utilise exclusivement QSvgRenderer (pas QIcon.pixmap)
        afin d'eviter les rendus flous/gris issus d'une rasterisation indirecte.
        """
        side = max(16, int(side_px))
        if not icon_path:
            return QPixmap()

        if icon_path.lower().endswith(".svg"):
            if QSvgRenderer is None:
                return QPixmap()
            try:
                renderer = QSvgRenderer(icon_path)
                if not renderer.isValid():
                    return QPixmap()
                canvas = QPixmap(side, side)
                canvas.fill(Qt.transparent)
                p = QPainter(canvas)
                p.setRenderHint(QPainter.Antialiasing, True)
                p.setRenderHint(QPainter.SmoothPixmapTransform, True)
                default_size = renderer.defaultSize()
                src_w = float(default_size.width()) if default_size.width() > 0 else float(side)
                src_h = float(default_size.height()) if default_size.height() > 0 else float(side)
                target = CalcGraphicsNode._fit_rect_keep_aspect(QRectF(0.0, 0.0, float(side), float(side)), src_w, src_h)
                renderer.render(p, target)
                p.end()
                return canvas
            except Exception:
                return QPixmap()

        return QIcon(icon_path).pixmap(side, side)

    def _build_legacy_symbol_geometry(self, side_px):
        icon_path = self._resolve_legacy_icon_path()
        if not icon_path:
            return None, None, None
        # Cache par icone (16/11/2026) : le contour se calculait en lisant
        # l'icone PIXEL par pixel pour CHAQUE noeud (1,76 million d'appels, 65 %
        # des 7,2 s d'ouverture d'une scene de 338 noeuds), alors que tous les
        # noeuds d'un meme type partagent la meme icone. Cle : chemin, taille,
        # date du fichier (une icone modifiee est relue). On rend des COPIES.
        try:
            mtime = os.path.getmtime(icon_path)
        except OSError:
            mtime = None
        key = (icon_path, int(side_px), mtime)
        hit = _SYMBOL_GEOMETRY_CACHE.get(key)
        if hit is None:
            hit = self._compute_legacy_symbol_geometry(icon_path, side_px)
            _SYMBOL_GEOMETRY_CACHE[key] = hit
        pix, path, bounds = hit
        if pix is None:
            return None, None, None
        return QPixmap(pix), QPainterPath(path), QRectF(bounds)

    def _compute_legacy_symbol_geometry(self, icon_path, side_px):
        pix = self._render_icon_pixmap(icon_path, side_px)
        if pix.isNull():
            return None, None, None

        path = QPainterPath()
        img = pix.toImage().convertToFormat(QImage.Format_ARGB32)
        for yy in range(img.height()):
            run_start = -1
            for xx in range(img.width()):
                alpha = QColor.fromRgba(img.pixel(xx, yy)).alpha()
                if alpha > 32 and run_start < 0:
                    run_start = xx
                elif alpha <= 10 and run_start >= 0:
                    path.addRect(run_start, yy, xx - run_start, 1)
                    run_start = -1
            if run_start >= 0:
                path.addRect(run_start, yy, img.width() - run_start, 1)

        path = path.simplified()
        bounds = path.boundingRect() if not path.isEmpty() else QRectF(0, 0, side_px, side_px)
        return pix, path, bounds

    #: échelle propre du symbole (1 = taille du tableau `icon_sizes`), sauvegardée
    #: dans la scène seulement si elle diffère de 1.
    icon_scale = 1.0

    def symbol_side(self):
        """Côté (px) de la boîte du symbole : tableau `icon_sizes` × `icon_scale`."""
        from PyqtSimulator import icon_sizes
        cls = self.__class__
        explicit = getattr(cls, "SYMBOL_SIZE", None) or getattr(cls, "LEGACY_ICON_SIZE", None)
        return icon_sizes.symbol_side(getattr(cls, "op_code", -1), explicit, self.icon_scale)

    def set_icon_scale(self, scale):
        """Change l'échelle du symbole ; les sockets suivent (dessin et décalages)."""
        scale = float(scale)
        if scale <= 0:
            raise ValueError("icon_scale doit être > 0 (reçu %r)" % scale)
        self.icon_scale = scale
        if getattr(self, "_legacy_compact", False):
            self._apply_legacy_compact_mode()
            try:
                self.updateConnectedEdges()
            except Exception:
                pass

    def _offset_factor(self):
        """Facteur des décalages px de sockets (écrits pour une boîte de 72 px)."""
        side = getattr(self, "_symbol_side_px", None)
        return (float(side) / 72.0) if side else 1.0

    def _apply_legacy_compact_mode(self):
        self._legacy_compact = True
        self._node_symbol_icon_path = self._resolve_legacy_icon_path()

        if hasattr(self, "grNode") and self.grNode is not None:
            self.grNode.width = float(getattr(self.__class__, "LEGACY_COMPACT_WIDTH", 180))
            self.grNode.height = float(getattr(self.__class__, "LEGACY_COMPACT_HEIGHT", 120))

            symbol_only = bool(getattr(self.__class__, "LEGACY_SYMBOL_ONLY", True))
            if symbol_only:
                try:
                    self.grNode.title_item.setVisible(False)
                except Exception:
                    pass
                self.grNode.title_height = 0
                self.grNode.title_vertical_padding = 0
                self.grNode.title_horizontal_padding = 0
                self.grNode.edge_padding = 0

                side = self.symbol_side()
                self._symbol_side_px = side

                pix, shape_path, bounds = self._build_legacy_symbol_geometry(side)
                if pix is not None:
                    self._legacy_symbol_pixmap = pix
                    self._legacy_symbol_shape_path = shape_path
                    self._legacy_symbol_draw_rect = QRectF(0, 0, float(pix.width()), float(pix.height()))
                    self._node_symbol_pixmap = pix
                    self._node_symbol_shape_path = shape_path
                    self._node_symbol_draw_rect = QRectF(0, 0, float(pix.width()), float(pix.height()))

                    auto_size = bool(getattr(self.__class__, "LEGACY_AUTO_SIZE_TO_SYMBOL", True))
                    if auto_size and isinstance(bounds, QRectF) and bounds.isValid():
                        self.grNode.width = max(float(side), float(bounds.width()))
                        self.grNode.height = max(float(side), float(bounds.height()))
                    else:
                        self.grNode.width = float(side)
                        self.grNode.height = float(side)

            # Recalcule la largeur du titre après redimensionnement.
            try:
                self.grNode.title_item.setTextWidth(
                    self.grNode.width - 2 * self.grNode.title_horizontal_padding
                )
            except Exception:
                pass

            # Cache les widgets inline legacy pour un vrai rendu schéma.
            if hasattr(self.grNode, "grContent") and self.grNode.grContent is not None:
                self.grNode.grContent.setVisible(False)

        # Repositionne les sockets après redimensionnement pour éviter le décalage.
        for socket in (self.inputs + self.outputs):
            try:
                socket.setSocketPosition()
            except Exception:
                pass

        # Rafraîchit les arêtes déjà connectées.
        try:
            self.updateConnectedEdges()
        except Exception:
            pass



    #: Type de socket porte par la socket de SIGNAL (grandeur transportee entre
    #: modeles). Il est deja filtre par `adapters/legacy_pyqt` : une liaison de
    #: signal ne doit jamais devenir une dependance hydraulique.
    SIGNAL_SOCKET_TYPE = 5

    @property
    def material_inputs(self):
        """Sockets d'entree MATIERE : la socket de signal en est exclue."""
        return [s for s in self.inputs
                if getattr(s, 'socket_type', None) not in (self.SIGNAL_SOCKET_TYPE, 7)]

    @property
    def material_outputs(self):
        """Sockets de sortie MATIERE : la socket de signal en est exclue.

        Elle est ajoutee a la fin des sorties de TOUS les noeuds (sauf
        `HAS_SIGNAL_SOCKET = False`) : compter `len(node.outputs)` compte donc
        une socket de plus que ce que le modele echange reellement.
        """
        return [s for s in self.outputs
                if getattr(s, 'socket_type', None) not in (self.SIGNAL_SOCKET_TYPE, 7)]

    def initSettings(self):
        super().initSettings()
        self.input_socket_position = LEFT_CENTER
        self.output_socket_position = RIGHT_CENTER

    def _normalize_y_value(self, y_spec):
        h = float(getattr(self.grNode, "height", 0.0) or 0.0)
        if h <= 0:
            return None

        try:
            v = float(y_spec)
        except (TypeError, ValueError):
            return None

        if 0.0 <= v <= 1.0:
            return v * h
        if 1.0 < v <= 100.0:
            return (v / 100.0) * h
        return v

    def _socket_reference_rect(self):
        """Rect de reference pour placer les sockets.

        En mode symbole, on privilegie la zone de dessin reelle du SVG pour que
        les sockets restent colles au symbole (et paraissent bien suivre la
        rotation), y compris quand le SVG est letterboxe dans le nœud.
        """
        # Les noeuds compacts (capteurs/afficheurs) peuvent finaliser la position
        # de l'icone apres la phase initiale de layout. On resynchronise ici la
        # geometrie symbole pour que les SOCKET_POS "center" ciblent bien le
        # centre visuel reel, et non un rect stale (souvent decalé a gauche).
        try:
            sync_geom = getattr(self.grNode, "_sync_compact_symbol_geometry_runtime", None)
            if callable(sync_geom):
                sync_geom()
        except Exception:
            pass

        rect = getattr(self, "_node_symbol_draw_rect", None)
        if isinstance(rect, QRectF) and rect.isValid() and not rect.isEmpty():
            return QRectF(rect)
        w = float(getattr(self.grNode, "width", 0.0) or 0.0)
        h = float(getattr(self.grNode, "height", 0.0) or 0.0)
        return QRectF(0.0, 0.0, w, h)

    def _socket_spec_to_xy(self, spec, default_side):
        # Position de BASE du socket (côté + y), AVANT rotation. Le décalage fin
        # dx/dy est appliqué séparément en pixels écran (cf. _socket_spec_offset
        # + getSocketPosition) pour rester intuitif même quand le nœud est tourné.
        side = default_side
        y_spec = spec

        if isinstance(spec, dict):
            side = str(spec.get("side", default_side)).strip().lower() or default_side
            y_spec = spec.get("y", None)
        elif isinstance(spec, (tuple, list)) and len(spec) >= 2:
            side = str(spec[0]).strip().lower()
            y_spec = spec[1]

        if side not in ("left", "right", "center", "top", "bottom"):
            raise ValueError("raccord : côté %r inconnu (left, right, center, top ou bottom)" % side)
        ref = self._socket_reference_rect()
        h = float(ref.height() or 0.0)
        if h <= 0.0:
            return None

        if side in ("top", "bottom"):
            # Bord haut ou bas : la valeur est la position HORIZONTALE (0-1, ou % de la largeur).
            try:
                v = float(y_spec)
            except (TypeError, ValueError):
                return None
            w = float(ref.width())
            x = v * w if 0.0 <= v <= 1.0 else (v / 100.0 * w if 1.0 < v <= 100.0 else v)
            return [float(ref.x()) + x, float(ref.y()) + (0.0 if side == "top" else h)]

        # Y interprete relativement au rect de reference (symbole si dispo).
        try:
            v = float(y_spec)
        except (TypeError, ValueError):
            return None

        if 0.0 <= v <= 1.0:
            y = float(ref.y()) + (v * h)
        elif 1.0 < v <= 100.0:
            y = float(ref.y()) + ((v / 100.0) * h)
        else:
            y = float(ref.y()) + v

        if y is None:
            return None

        x_left = float(ref.x())
        x_right = float(ref.x() + ref.width())
        x_center = float(ref.x() + (ref.width() / 2.0))
        if side == "center":
            # Centre horizontal : robuste à la rotation (le centre est invariant).
            x = x_center
        elif side == "right":
            x = x_right
        else:
            x = x_left
        return [x, y]

    def _socket_spec_offset(self, spec):
        """Décalage FIN du socket en pixels ÉCRAN, appliqué APRÈS rotation (donc
        prévisible quelle que soit la rotation du nœud) :
          - dx : horizontal, + = vers la droite, − = vers la gauche
          - dy : vertical,   + = vers le bas,    − = vers le haut
        Formes : ("side", y, dx[, dy])  ou  {"side", "y", "dx", "dy"}."""
        dx = dy = 0.0
        if isinstance(spec, dict):
            try:
                dx = float(spec.get("dx", 0.0) or 0.0)
            except (TypeError, ValueError):
                dx = 0.0
            try:
                dy = float(spec.get("dy", 0.0) or 0.0)
            except (TypeError, ValueError):
                dy = 0.0
        elif isinstance(spec, (tuple, list)):
            if len(spec) >= 3:
                try:
                    dx = float(spec[2])
                except (TypeError, ValueError):
                    dx = 0.0
            if len(spec) >= 4:
                try:
                    dy = float(spec[3])
                except (TypeError, ValueError):
                    dy = 0.0
        k = self._offset_factor()
        return dx * k, dy * k

    def _maybe_mirror(self, xy):
        """Applique l'effet MIROIR (reflexion horizontale autour du centre) a une
        position de socket, APRES rotation — cohérent avec le symbole retourné
        (painter.scale(-1,1)). x -> largeur - x."""
        if xy is None or not getattr(self, "_mirror", False):
            return xy
        cx, _cy = self._symbol_pivot()
        return [2.0 * cx - xy[0], xy[1]]

    def _symbol_pivot(self):
        """Centre autour duquel tournent (et se retournent) les sockets.

        Nœud classique : le centre du nœud, comme avant. Nœud COMPACT (capteur,
        afficheur) : le centre du SYMBOLE — son icône est décalée vers le bas
        par l'afficheur posé au-dessus, et tourne autour de son propre centre
        (`RotatingIconLabel`). Faire pivoter les sockets autour du centre du
        nœud les détachait du symbole (10/11/2026).
        """
        if bool(getattr(self.__class__, "COMPACT_UI", False)):
            content = getattr(self, "content", None)
            icon_lbl = getattr(content, "_compact_icon_label", None)
            if icon_lbl is not None:
                try:
                    g = icon_lbl.geometry()
                    if g.isValid() and g.width() > 1 and g.height() > 1:
                        return (float(g.x()) + g.width() / 2.0,
                                float(g.y()) + g.height() / 2.0)
                except Exception:
                    pass
        return (float(getattr(self.grNode, "width", 0.0) or 0.0) / 2.0,
                float(getattr(self.grNode, "height", 0.0) or 0.0) / 2.0)

    def _rotate_socket_xy(self, xy):
        """Applique la rotation du nœud à une coordonnée locale de socket, autour
        du centre du symbole. Ainsi les cercles de socket ET les arêtes (qui font
        grNode.pos() + getSocketPosition(), cf. Edge.updatePositions) suivent la
        rotation, de façon cohérente avec le symbole tourné dans paint()."""
        angle = float(getattr(self, "_rotation", 0.0) or 0.0)
        if not angle or xy is None:
            return xy
        import math
        cx, cy = self._symbol_pivot()
        a = math.radians(angle)
        ca, sa = math.cos(a), math.sin(a)
        dx, dy = xy[0] - cx, xy[1] - cy
        return [cx + dx * ca - dy * sa, cy + dx * sa + dy * ca]

    def set_rotation(self, angle_deg):
        """Fixe la rotation du nœud (degrés) : tourne le symbole et repositionne
        les sockets ; les arêtes connectées suivent. Persistée dans le JSON."""
        self._rotation = float(angle_deg) % 360.0
        for socket in (self.inputs + self.outputs):
            try:
                socket.setSocketPosition()
            except Exception:
                pass
        try:
            self.updateConnectedEdges()
        except Exception:
            pass
        if getattr(self, "grNode", None) is not None:
            self.grNode.prepareGeometryChange()     # l'etiquette change de place
            self.grNode.update()
        self._repaint_compact_icon()

    def _repaint_compact_icon(self):
        """Redessine l'icône compacte (elle porte rotation et miroir)."""
        icon_lbl = getattr(getattr(self, "content", None),
                           "_compact_icon_label", None)
        if icon_lbl is not None:
            try:
                icon_lbl.update()
            except Exception:
                pass

    def rotate_by(self, delta_deg):
        self.set_rotation(float(getattr(self, "_rotation", 0.0) or 0.0) + float(delta_deg))

    def _relayout_sockets(self):
        """Repositionne les sockets et les arêtes, puis rafraîchit le rendu."""
        for socket in (self.inputs + self.outputs):
            try:
                socket.setSocketPosition()
            except Exception:
                pass
        try:
            self.updateConnectedEdges()
        except Exception:
            pass
        if getattr(self, "grNode", None) is not None:
            self.grNode.prepareGeometryChange()     # l'etiquette change de place
            self.grNode.update()

    def set_mirror(self, mirrored):
        """Active/désactive l'effet MIROIR (symbole retourné horizontalement) ;
        repositionne les sockets et les arêtes. Persisté dans le JSON."""
        self._mirror = bool(mirrored)
        self._relayout_sockets()
        self._repaint_compact_icon()

    def toggle_mirror(self):
        self.set_mirror(not bool(getattr(self, "_mirror", False)))

    def _pid_position_comprimee(self, spec, cote, tight, k):
        """Position (avant rotation) d'un raccord latéral plaqué sur le bord du
        symbole P&ID et comprimé verticalement (facteur k)."""
        base = self._socket_spec_to_xy(spec, cote)
        if base is None:
            return None
        y = base[1] + self._socket_spec_offset(spec)[1]
        y = tight.center().y() + (y - tight.center().y()) * k
        return (tight.left() - 1.0 if cote == "left" else tight.right() + 1.0, y)

    def _pid_affectation_ports(self, tight):
        """(côté, index) -> (x, y) d'un port du symbole P&ID, port libre le plus
        proche de la position comprimée ; ports lus dans ``icons/pid/catalogue.json``
        (coordonnées du symbole w × h ramenées sur la boîte serrée du dessin)."""
        from PyqtSimulator.pid_symboles import ports_symbole
        ports = ports_symbole(getattr(self.__class__, "icon", ""))
        if not ports:
            return {}
        (w, h), coords = ports
        libres = [(tight.left() + px / w * tight.width(), tight.top() + py / h * tight.height())
                  for px, py in coords]
        k = self._pid_compression_verticale(tight)
        affectation = {}
        sig = getattr(self, "SIGNAL_SOCKET_INDEX", None)
        voulus = []
        for specs, cote in ((getattr(self.__class__, "SOCKET_POS_INPUTS", None), "left"),
                            (getattr(self.__class__, "SOCKET_POS_OUTPUTS", None), "right")):
            sockets = list(getattr(self, "inputs" if cote == "left" else "outputs", None) or [])
            n = max(len(specs) if isinstance(specs, (list, tuple)) else 0, len(sockets))
            for i in range(n):
                if cote == "right" and i == sig:
                    continue
                spec = specs[i] if isinstance(specs, (list, tuple)) and i < len(specs) else None
                voulu = self._pid_position_comprimee(spec, cote, tight, k) if spec is not None else None
                if voulu is None and i < len(sockets):
                    # raccord sans position déclarée : position du NodeEditor, plaquée
                    # sur le bord du dessin du côté correspondant
                    so = sockets[i]
                    bx, by = Node.getSocketPosition(self, so.index, so.position,
                                                    so.count_on_this_node_side)
                    by = tight.center().y() + (by - tight.center().y()) * k
                    voulu = (tight.left() - 1.0 if cote == "left" else tight.right() + 1.0, by)
                if voulu is not None:
                    voulus.append((cote, i, voulu))
        # plus de raccords que de ports : aucun n'est posé sur un port (un raccord
        # resté sur le bord pourrait tomber sur un port déjà pris).
        if len(voulus) > len(libres):
            return {}
        for cote, i, voulu in voulus:
            j = min(range(len(libres)), key=lambda n: (libres[n][0] - voulu[0]) ** 2
                    + (libres[n][1] - voulu[1]) ** 2)
            affectation[(cote, i)] = libres.pop(j)
        return affectation

    def _pid_compression_verticale(self, tight):
        """Facteur (≤ 1) qui ramène dans la hauteur du symbole P&ID l'ensemble des
        raccords latéraux du nœud, en gardant leur ordre et leurs écarts relatifs."""
        demi = max(tight.height() / 2.0 - 1.0, 0.0)
        ecart = 0.0
        for specs, cote in ((getattr(self.__class__, "SOCKET_POS_INPUTS", None), "left"),
                            (getattr(self.__class__, "SOCKET_POS_OUTPUTS", None), "right")):
            if not isinstance(specs, (list, tuple)):
                continue
            for i, spec in enumerate(specs):
                if cote == "right" and i == getattr(self, "SIGNAL_SOCKET_INDEX", None):
                    continue
                base = self._socket_spec_to_xy(spec, cote)
                if base is None:
                    continue
                ecart = max(ecart, abs(base[1] + self._socket_spec_offset(spec)[1]
                                       - tight.center().y()))
        return 1.0 if ecart <= demi or ecart == 0.0 else demi / ecart

    def getSocketPosition(self, index, position, num_out_of=1):
        left_positions = (LEFT_TOP, LEFT_CENTER, LEFT_BOTTOM)
        right_positions = (RIGHT_TOP, RIGHT_CENTER, RIGHT_BOTTOM)

        # Socket de SIGNAL. Position PERSONNALISABLE comme les autres sockets :
        #   - SIGNAL_SOCKET_POS : meme format que SOCKET_POS_OUTPUTS, ex.
        #       ("center", 50, dx, dy) ou ("right", 50, -55) ou {"side":..,"y":..} ;
        #   - a defaut : au MILIEU du noeud (centre horizontal ET vertical), avec
        #       raccourci SIGNAL_SOCKET_DY (px, + = vers le bas).
        sig_idx = getattr(self, "SIGNAL_SOCKET_INDEX", None)
        if sig_idx is not None and position in right_positions and index == sig_idx:
            spec = getattr(self.__class__, "SIGNAL_SOCKET_POS", None)
            if spec is not None:
                base = self._socket_spec_to_xy(spec, "center")
                if base is not None:
                    off_x, off_y = self._socket_spec_offset(spec)
                    # Rotationner TOUTE la position (base + offset) puis appliquer le
                    # miroir : la socket suit rotation ET effet miroir du noeud.
                    return self._maybe_mirror(
                        self._rotate_socket_xy([base[0] + off_x, base[1] + off_y]))
            w = float(getattr(self.grNode, "width", 0.0) or 0.0)
            h = float(getattr(self.grNode, "height", 0.0) or 0.0)
            dy = float(getattr(self.__class__, "SIGNAL_SOCKET_DY", 0.0) or 0.0)
            return [w / 2.0, h / 2.0 + dy]

        specs = None
        default_side = "left"
        if position in left_positions:
            specs = getattr(self.__class__, "SOCKET_POS_INPUTS", None)
            default_side = "left"
        elif position in right_positions:
            specs = getattr(self.__class__, "SOCKET_POS_OUTPUTS", None)
            default_side = "right"

        base = None
        dx = dy = 0.0
        if isinstance(specs, (list, tuple)) and 0 <= index < len(specs):
            base = self._socket_spec_to_xy(specs[index], default_side)
            dx, dy = self._socket_spec_offset(specs[index])
        if base is None:
            base = super().getSocketPosition(index, position, num_out_of)

        x = base[0] + dx
        # Symbole redimensionné (tableau `icon_sizes` ou `icon_scale`) : les décalages
        # sont écrits pour une boîte de 72 px et laissent ~10 px entre le tuyau et le
        # dessin ; mis à l'échelle ils en laissent davantage. Une socket latérale
        # trop éloignée est ramenée au bord réel du dessin (jamais repoussée).
        if abs(self._offset_factor() - 1.0) > 1e-6 and (
                position in left_positions or position in right_positions):
            shape = getattr(self, "_node_symbol_shape_path", None)
            if isinstance(shape, QPainterPath) and not shape.isEmpty():
                tight = shape.boundingRect()
                if position in left_positions:
                    x = max(x, tight.left() - 1.0)
                else:
                    x = min(x, tight.right() + 1.0)
        # VB116 : symbole P&ID de la plateforme (option ESM_SYMBOLES_PID) — les
        # décalages ont été écrits pour l'ancienne icône ; une socket latérale est
        # plaquée sur le bord réel du nouveau dessin, qu'elle flotte au dehors ou
        # tombe à l'intérieur. Sans l'option, rien ne change.
        if str(getattr(self.__class__, "icon", "")).startswith("icons/pid/") and (
                position in left_positions or position in right_positions):
            shape = getattr(self, "_node_symbol_shape_path", None)
            if isinstance(shape, QPainterPath) and not shape.isEmpty():
                tight = shape.boundingRect()
                x = tight.left() - 1.0 if position in left_positions else tight.right() + 1.0
                # hauteurs comprimées proportionnellement autour du centre du dessin,
                # pour que TOUS les raccords latéraux du nœud tiennent dans sa boîte
                # (symbole plus court que l'ancienne icône) sans se superposer.
                k = self._pid_compression_verticale(tight)
                y_abs = base[1] + dy
                dy += (tight.center().y() + (y_abs - tight.center().y()) * k) - y_abs
                # puis le raccord est posé sur un PORT du symbole (catalogue de la
                # plateforme) : le port libre le plus proche, raccords pris dans
                # l'ordre entrées puis sorties ; sans port libre, position ci-dessus.
                cote = "left" if position in left_positions else "right"
                port = self._pid_affectation_ports(tight).get((cote, index))
                if port is not None:
                    x = port[0]
                    dy = port[1] - base[1]
        # Rotationner TOUTE la position (base + offset) autour du centre, puis
        # appliquer le miroir : la socket (et l'arete) suit rotation ET miroir.
        return self._maybe_mirror(self._rotate_socket_xy([x, base[1] + dy]))

    def get_status_icon_rect(self, default_rect=QRectF(-10.0, -10.0, 24.0, 24.0)):
        spec = getattr(self.__class__, "STATUS_ICON_POS", None)
        size = float(getattr(self.__class__, "STATUS_ICON_SIZE", 24) or 24)
        if size <= 0:
            size = 24.0

        if spec is None:
            return QRectF(default_rect.x(), default_rect.y(), size, size)

        x = None
        y = None
        unit = "px"

        if isinstance(spec, dict):
            x = spec.get("x", None)
            y = spec.get("y", None)
            unit = str(spec.get("unit", "px")).strip().lower()
        elif isinstance(spec, (tuple, list)) and len(spec) >= 2:
            x = spec[0]
            y = spec[1]

        try:
            x = float(x)
            y = float(y)
        except (TypeError, ValueError):
            return QRectF(default_rect.x(), default_rect.y(), size, size)

        if unit == "ratio":
            w = float(getattr(self.grNode, "width", 0.0) or 0.0)
            h = float(getattr(self.grNode, "height", 0.0) or 0.0)
            x = x * w
            y = y * h
        elif unit == "percent":
            w = float(getattr(self.grNode, "width", 0.0) or 0.0)
            h = float(getattr(self.grNode, "height", 0.0) or 0.0)
            x = (x / 100.0) * w
            y = (y / 100.0) * h

        return QRectF(x, y, size, size)

    def evalOperation(self, input1, input2):
        return 123

    def getOutputValue(self, index=0):
        """Retourne la valeur portée par le socket de sortie `index`.

        Rétrocompatible : pour un nœud à une seule sortie, ``self.value`` est le
        tableau plat ``[fluid, F, P, h]`` et l'index est ignoré. Pour un nœud à
        plusieurs sorties, ``self.value`` est une liste de tableaux, un par
        socket de sortie, et l'on renvoie l'élément `index`.
        """
        if self.value is None:
            return None
        # La socket de SIGNAL ne porte pas de flux (sa donnee passe par le bus de
        # signaux, pas par la valeur de sortie).
        if index == getattr(self, "SIGNAL_SOCKET_INDEX", None):
            return None
        v = self.value
        # Valeur "plate" d'un flux unique : [fluid, F, P, h] (fluid = str ou dict
        # humide) -> renvoyee pour le socket 0, None pour les autres.
        if isinstance(v, (list, tuple)) and v and not isinstance(v[0], (list, tuple)):
            return v if index == 0 else None
        # Sinon : liste-de-tableaux (un flux par socket de sortie).
        if isinstance(v, (list, tuple)):
            try:
                return v[index]
            except (IndexError, TypeError, KeyError):
                return None
        return v if index == 0 else None

    # ------------------------------------------------------------------ #
    # Mémoire d'évaluation à lectures identiques (25/12/2026)
    #
    # Une passe de calcul réévalue le même nœud des dizaines de fois (chaque
    # terminal retire tout son amont, et chaque nœud calculé re-marque son aval
    # « à recalculer ») : sur une scène bouclée, 870 évaluations par passe pour
    # 28 nœuds. L'ordre et le nombre des évaluations ne sont PAS changés ici :
    # seul le CALCUL d'un nœud est épargné quand tout ce qu'il lit est identique
    # à sa dernière évaluation réussie. Sont comparés, au flottant près
    # (``repr``) : les courants d'entrée, tous les champs et choix du nœud
    # (champs reçus par signal compris), chaque signal reçu, l'horloge de la
    # scène, et les lectures propres à la classe (`memo_eval_extra`). Le nœud
    # doit de plus être resté dans l'état où ce calcul l'a laissé (même modèle,
    # mêmes résultats affichés). Alors refaire le calcul rendrait les mêmes
    # nombres : on rend la valeur mémorisée (copie) et le modèle déjà calculé.
    #
    # RÉSERVÉ aux classes qui le déclarent (`MEMO_EVAL = True`), après lecture
    # de leur calcul : il ne lit rien d'autre que ce qui est comparé, et ne
    # garde aucun état d'un calcul au suivant. Un calcul refusé ou en erreur
    # n'est jamais mémorisé. `ESM_MEMO_EVAL=0` (ou `MEMO_EVAL_ENABLED = False`)
    # rétablit le calcul systématique.
    # ------------------------------------------------------------------ #
    #: la classe accepte la mémoire d'évaluation (voir ci-dessus)
    MEMO_EVAL = False

    def memo_eval_extra(self):
        """Lectures propres à la classe, ajoutées à la clé (hachable) ; ``None`` = ce calcul ne
        peut pas être épargné (état gardé d'un pas au suivant, lecture d'un autre nœud...)."""
        return ()

    def memo_eval_rejoue(self):
        """Effets du calcul sur l'état du nœud, à refaire quand le calcul est épargné."""

    def _memo_eval_active(self):
        """Vrai si la mémoire s'applique : déclarée par la classe MÊME du nœud (une sous-classe, dont le
        calcul peut lire autre chose, doit la redéclarer) et non coupée."""
        return MEMO_EVAL_ENABLED and bool(type(self).__dict__.get("MEMO_EVAL"))

    def _memo_eval_cle(self, entrees):
        """Clé de tout ce que lit le calcul, ou ``None`` si la mémoire ne s'applique pas."""
        if not self._memo_eval_active() or "_result_values" not in self.__dict__:
            return None
        try:
            extra = self.memo_eval_extra()
            if extra is None:
                return None
            scene = getattr(self, "scene", None)
            recus = []
            liens = getattr(scene, "_signal_links", None) or ()
            if liens:
                from PyqtSimulator.nodes.signal_bus import _resolve_node_ref, read_emitted
                for lien in liens:
                    if _resolve_node_ref(scene, lien.get("tgt")) is not self:
                        continue
                    src = _resolve_node_ref(scene, lien.get("src"))
                    v = None
                    if src is not None:
                        if src.__dict__.get("_model") is None and hasattr(type(src), "_signal_model"):
                            return None          # grandeur calculée à la lecture : jamais lue en avance
                        v = read_emitted(src, lien.get("src_attr"))
                    if not (v is None or isinstance(v, (bool, int, float, str))):
                        return None              # série, tableau : pas de comparaison bon marché
                    recus.append((id(src), lien.get("src_attr"), lien.get("tgt_attr"),
                                  repr(v), type(v).__name__))
            contenu = getattr(self, "content", None)
            saisis = (tuple((k, e.text()) for k, e in (getattr(contenu, "edits", None) or {}).items()),
                      tuple((k, c.currentText()) for k, c in (getattr(contenu, "combos", None) or {}).items()))
            return (repr(entrees), repr((self._params, self._choices, self._multi_choices, self._multi_units)),
                    saisis, tuple(recus), repr(getattr(scene, "_signal_clock_s", None)),
                    getattr(scene, "_signal_clock_hold", None), extra)
        except Exception:
            return None

    def _memo_eval_lue(self, cle):
        """Mémoire valable pour `cle` (nœud resté dans l'état du calcul mémorisé), sinon ``None``."""
        memo = self.__dict__.get("_memo_eval")
        if (cle is not None and memo is not None and memo[0] == cle
                and self.__dict__.get("_model") is memo[1] and self._result_values == memo[2]):
            return memo
        return None

    def _memo_eval_ecrite(self, cle, valeur):
        """Mémorise le calcul qui vient de réussir (jamais un nœud marqué invalide)."""
        self._memo_eval = None
        if cle is not None and not self.isInvalid():
            import copy
            self._memo_eval = (cle, self.__dict__.get("_model"), dict(self._result_values),
                               copy.deepcopy(valeur))

    def _evalOperationMemo(self, *entrees):
        """`evalOperation(*entrees)`, épargné à lectures identiques (voir ci-dessus)."""
        cle = self._memo_eval_cle(entrees)
        memo = self._memo_eval_lue(cle)
        if memo is not None:
            import copy
            self.value = copy.deepcopy(memo[3])
            self.memo_eval_rejoue()
            return self.value
        self._memo_eval = None
        valeur = self.evalOperation(*entrees)
        self._memo_eval_ecrite(cle, valeur)
        return valeur

    def evalImplementation(self):

        # On récupère les nœuds amont AVEC l'index de leur socket de sortie, afin
        # que le routage fonctionne quand l'amont possède plusieurs sorties.
        node0, out_idx0 = self.getInputWithSocketIndex(0)
        node1, out_idx1 = self.getInputWithSocketIndex(1)

        if node0 is None: # or node1 is None:
            self.markInvalid()
            self.markDescendantsDirty()
            self.grNode.setToolTip("Connect all inputs")
            return None

        else:
            if node1 is not None:
                val = self._evalOperationMemo(node0.eval(out_idx0), node1.eval(out_idx1))

            elif len(self.inputs) > 1:
                 # Seconde entrée non reliée : ``None``, jamais le premier courant
                 # recopié (un mélangeur ou un té le comptait deux fois, un échangeur
                 # échangeait avec lui-même ; 24/12/2026, VB165-VB166). Un nœud qui
                 # peut s'en passer la traite ; les autres le disent.
                 try:
                     val = self._evalOperationMemo(node0.eval(out_idx0), None)
                 except (TypeError, UpstreamUnavailable) as exc:
                     if node0.value is None or (isinstance(exc, TypeError)
                                                and "NoneType" not in str(exc)):
                         raise
                     raise UpstreamUnavailable("Entrée 2 non reliée : ce nœud a besoin de ses deux courants.") from exc

            else:
                 val = self._evalOperationMemo(node0.eval(out_idx0), node0.eval(out_idx0))

            self.value = val
            self.markDirty(False)
            self.markInvalid(False)
            self.grNode.setToolTip("")

            self.markDescendantsDirty()
            self.evalChildren()

            return val

    @contextmanager
    def _champs_recus_par_signal(self):
        """Le temps du calcul, un champ relié à un signal vaut la valeur reçue ; la valeur
        saisie n'est pas modifiée."""
        from PyqtSimulator.nodes.signal_bus import valeurs_des_champs
        recus = valeurs_des_champs(self)
        if not recus:                                # cas courant ; les anciens nœuds n'ont pas de `_params`
            yield
            return
        saisis = {k: self._params.get(k) for k in recus}
        self._params.update({k: repr(v) for k, v in recus.items()})
        try:
            yield
        finally:
            for k, v in saisis.items():
                if v is None:
                    self._params.pop(k, None)
                else:
                    self._params[k] = v

    #: evaluations d'un meme noeud ouvertes l'une dans l'autre avant de conclure
    #: a une boucle sans depart ; une scene correcte n'en ouvre qu'une.
    MAX_EVAL_IMBRIQUEES = 8

    def eval(self, index=0):
        def _has_data_outputs():
            for sock in getattr(self, "outputs", []) or []:
                if getattr(sock, "socket_type", None) not in (5, 7):   # ni signal ni chaleur
                    return True
            return False

        if not self.isDirty() and not self.isInvalid():
            runtime_logger.info(
                "node_eval_cached node_id=%s node_type=%s index=%s",
                getattr(self, "id", "?"),
                self.__class__.__name__,
                index,
            )
            if DEBUG_NODE_RUNTIME:
                print(" _> returning cached %s value:" % self.__class__.__name__, self.value)
            if _has_data_outputs():
                return self.getOutputValue(index)
            return self.value

        scene = getattr(self, "scene", None)
        depth_name = "_pull_eval_depth"
        # Boucle fermee que rien ne coupe : la remontee repasse par le meme noeud
        # sans fin, et chaque melangeur ou echangeur la dedouble (scene d'absorption
        # sans Bouclage mais avec capteurs : jamais finie, 24/12/2026).
        imbrique = getattr(self, "_eval_imbriquees", 0)
        if scene is not None and (getattr(scene, "_boucle_sans_depart", False)
                                  or imbrique >= self.MAX_EVAL_IMBRIQUEES):
            scene._boucle_sans_depart = scene._boucle_vue = True
            self.markInvalid()
            self.grNode.setToolTip("Boucle fermée sans nœud « Bouclage » : le calcul "
                                   "ne sait pas où l'entamer.")
            return None
        self._eval_imbriquees = imbrique + 1
        if scene is not None:
            setattr(scene, depth_name, getattr(scene, depth_name, 0) + 1)
        try:
            runtime_logger.info(
                "node_eval_start node_id=%s node_type=%s index=%s dirty=%s invalid=%s",
                getattr(self, "id", "?"),
                self.__class__.__name__,
                index,
                bool(self.isDirty()),
                bool(self.isInvalid()),
            )
            with self._champs_recus_par_signal():
                self.verifier_saisies()
                val = self.evalImplementation()
            # Les nœuds à sorties renseignent self.value : on route alors par socket.
            # Les nœuds terminaux (Output) ne renseignent pas self.value : on
            # renvoie directement la valeur produite.
            if self.value is not None:
                if _has_data_outputs():
                    return self.getOutputValue(index)
                return self.value
            return val
        except ValueError as e:
            self.markInvalid()
            self.grNode.setToolTip(str(e))
            self.markDescendantsDirty()
        except UpstreamUnavailable as e:
            self.markInvalid()
            self.grNode.setToolTip(str(e))
        except Exception as e:
            self.markInvalid()
            self.grNode.setToolTip(str(e))
            dumpException(e)
        finally:
            self._journaliser_erreur()
            if scene is not None:
                depth = getattr(scene, depth_name, 1)
                setattr(scene, depth_name, max(0, depth - 1))
                if depth <= 1:
                    scene._boucle_sans_depart = False
            self._eval_imbriquees = imbrique



    def _journaliser_erreur(self):
        """Ecrit dans le journal l'erreur affichee dans l'infobulle du noeud.

        Une seule ligne par message : un solveur re-evalue le meme noeud des
        centaines de fois. Un calcul reussi remet le compteur a zero.
        """
        if getattr(getattr(self, "scene", None), "en_chargement", False):
            return
        message = ""
        if self.isInvalid():
            message = str(self.grNode.toolTip() or "").strip() or "erreur sans message"
        if message and message != getattr(self, "_erreur_journalisee", ""):
            # un noeud tout juste pose, sans aucune liaison, n'est pas une erreur
            relie = any(s.edges for s in list(self.inputs) + list(self.outputs))
            runtime_logger.log(
                logging.ERROR if relie else logging.INFO,
                "node_error node_id=%s node_type=%s nom=%r message=%s",
                getattr(self, "id", "?"), self.__class__.__name__,
                getattr(self, "title", ""), " / ".join(message.splitlines()))
        self._erreur_journalisee = message

    def onInputChanged(self, socket=None):
        if DEBUG_NODE_RUNTIME:
            print("%s::__onInputChanged" % self.__class__.__name__)
        self.markDirty()
        request_recalc = getattr(getattr(self, "scene", None),
                                 "_request_async_recalc", None)
        _PORT_LOG.debug(
            "[RECALC] node=%s id=%s socket=%s deferred_scene_recalc=%s"
            % (
                self.__class__.__name__,
                getattr(self, "id", "?"),
                getattr(socket, "index", None),
                bool(callable(request_recalc)),
            )
        )
        if callable(request_recalc):
            request_recalc()
        else:
            self.eval()

    def getChildrenNodes(self):
        """Noeuds enfants pour la propagation d'evaluation/dirty -- en EXCLUANT les
        sockets de SIGNAL (type 5). Une liaison de signal n'est PAS un flux de
        donnees du graphe d'eval : la traiter comme tel rend deux noeuds relies par
        un signal mutuellement 'enfants' -> evaluation recursive infinie
        (RecursionError, UI qui rame). Le transfert de signal est fait explicitement
        par le bus (inject_incoming), pas par la propagation aval."""
        if not self.outputs:
            return []
        others = []
        for sock in self.outputs:
            if getattr(sock, "socket_type", None) in (5, 7):  # signal / chaleur : hors graphe d'eval
                continue
            for edge in sock.edges:
                other = edge.getOtherSocket(sock)
                if other is not None and getattr(other, "socket_type", None) in (5, 7):
                    continue
                if other is not None:
                    others.append(other.node)
        return others

    # ------------------------------------------------------------------
    # Propagation ARRIÈRE de pression (couplage hydraulique) — GÉNÉRIQUE.
    # L'évaluation du graphe est « pull » avant-only ; ces deux méthodes
    # permettent à un nœud amont (pompe, mais aussi tout modèle hydraulique)
    # de VOIR une pression imposée par le réseau en aval, au lieu de l'imposer.
    # ------------------------------------------------------------------
    def imposed_pressure_bar(self):
        """Pression (bar) que ce nœud impose à son AMONT (condition limite réseau),
        ou None. Défaut : None. À surcharger par :
          - un nœud terminal imposant une pression (ex. Sortie avec sa consigne) ;
          - un élément hydraulique à perte de charge, qui renvoie alors la pression
            imposée en aval AUGMENTÉE de sa propre ΔP (composition le long du réseau,
            via `self.downstream_imposed_pressure_bar()`).

        Les éléments passifs de `calc_conf.PASSIVE_HYDRAULIC_OPS` le font ici,
        une fois pour tous (2026-11-09) : seuls le tuyau et la vanne
        d'équilibrage le faisaient, les 22 autres perdaient leur Δp.
        """
        from PyqtSimulator.calc_conf import PASSIVE_HYDRAULIC_OPS
        if getattr(self, "op_code", None) not in PASSIVE_HYDRAULIC_OPS:
            return None
        down = self.downstream_imposed_pressure_bar()
        if down is None:
            return None
        return float(down) + self._applied_pressure_drop_bar()

    def _applied_pressure_drop_bar(self):
        """Chute de pression STATIQUE (bar, amont - aval) que le modèle applique.

        Les quatre changements de section (brusques et coniques) publient
        ``delta_P_static = P_aval - P_amont`` : la chute est son opposé, et elle
        est NÉGATIVE pour un élargissement, où la pression statique remonte.
        Les autres éléments publient leur perte ``delta_P`` (Pa, positive).
        On ne lit PAS la différence des ports : la remontée de pression du
        puits réécrit ``Outlet.P`` au moment même où l'on pose la question."""
        model = getattr(self, "_model", None)
        try:
            static = getattr(model, "delta_P_static", None)
            if static is not None:
                return -float(static) / 1e5
            return float(getattr(model, "delta_P", 0.0) or 0.0) / 1e5
        except (TypeError, ValueError):
            return 0.0

    def network_locked_fields(self):
        """Clés de champs (FIELDS) à GRISER/désactiver dans le dialogue parce que
        leur valeur est imposée par le RÉSEAU (propagation) et non saisissable.
        Défaut : aucun. Ex. : la Source verrouille son champ « Pression » quand une
        sortie aval impose la pression (voir input.py)."""
        return ()

    def downstream_imposed_pressure_bar(self, max_depth=64):
        """1re pression imposée (bar) trouvée EN AVAL dans le graphe d'évaluation
        (nœuds déclarant `imposed_pressure_bar()`), sinon None. Générique et
        réutilisable par tout modèle hydraulique amont. LECTURE SEULE : ne déclenche
        aucune évaluation, on ne lit qu'un champ déjà saisi.

        Mémorisation (usine maillée, 2026-09-24) : `imposed_pressure_bar()` d'un
        tube ou d'une vanne rappelle cette méthode, qui interroge à nouveau tout
        son aval. Sans mémoire, le coût croissait comme 2^N le long d'une chaîne
        de N éléments : la scène « Usine - réseau industriel maillé » ne finissait
        pas son recalcul et inondait la console de [PROPAG]. Pendant UNE
        recherche (appel le plus externe), la valeur de chaque nœud est calculée
        une seule fois ; elle est jetée à la fin (aucun calcul n'a lieu pendant
        la recherche, les valeurs ne peuvent donc pas changer). Résultat
        identique, coût linéaire."""
        cache = _PROPAG_CACHE.get("values")
        outermost = cache is None
        if outermost:
            cache = _PROPAG_CACHE["values"] = {}
        try:
            return self._downstream_imposed_pressure_bar(cache, max_depth)
        finally:
            if outermost:
                _PROPAG_CACHE.pop("values", None)

    def _downstream_imposed_pressure_bar(self, cache, max_depth):
        try:
            queue = list(self.getChildrenNodes())
        except Exception:
            return None
        seen = set()
        depth = 0
        candidates = []
        while queue and depth < max_depth:
            nxt = []
            for n in queue:
                if id(n) in seen:
                    continue
                seen.add(id(n))
                getter = getattr(n, "imposed_pressure_bar", None)
                if callable(getter):
                    if id(n) in cache:
                        val = cache[id(n)]
                    else:
                        cache[id(n)] = None          # garde contre un cycle
                        try:
                            val = getter()
                        except Exception:
                            val = None
                        cache[id(n)] = val
                    if val is not None and val > 0:
                        if DEBUG_NODE_RUNTIME:
                            print(
                                "[PROPAG] from=%s id=%s downstream=%s id=%s imposed_pressure_bar=%.6g"
                                % (
                                    self.__class__.__name__,
                                    getattr(self, "id", "?"),
                                    n.__class__.__name__,
                                    getattr(n, "id", "?"),
                                    float(val),
                                )
                            )
                        candidates.append(float(val))
                        # Ce nœud a deja compose TOUT son aval (sa pression
                        # imposee inclut celle de ses descendants) : ne pas
                        # descendre plus loin. Avant (2026-11-09), le puits
                        # au-dela etait aussi candidat et `max` l'emportait des
                        # qu'un element FAIT REMONTER la pression statique
                        # (elargissement) : sa remontee etait perdue.
                        continue
                try:
                    nxt.extend(n.getChildrenNodes())
                except Exception:
                    pass
            queue = nxt
            depth += 1
        result = max(candidates) if candidates else None
        if DEBUG_NODE_RUNTIME:
            print(
                "[PROPAG] from=%s id=%s selected_downstream_pressure_bar=%s"
                % (self.__class__.__name__, getattr(self, "id", "?"), result)
            )
        return result

    def onEdgeConnectionChanged(self, new_edge=None):
        """Quand une arete est (dé)connectee. Si c'est une liaison SIGNAL entre
        deux sockets de signal (type 5), ouvrir le menu de mapping du signal :
        l'utilisateur choisit quelle grandeur transiter et dans quel sens."""
        super().onEdgeConnectionChanged(new_edge)
        self._maybe_open_signal_mapping(new_edge)

    def _maybe_open_signal_mapping(self, edge):
        if edge is None:
            return
        ss = getattr(edge, "start_socket", None)
        es = getattr(edge, "end_socket", None)
        if ss is None or es is None:
            return
        if getattr(ss, "socket_type", None) != 5 or getattr(es, "socket_type", None) != 5:
            return
        # Ne s'ouvrir qu'UNE fois : cote noeud ou l'on a relache l'arete (end_socket).
        if getattr(es, "node", None) is not self:
            return
        try:
            from PyqtSimulator.nodes.signal_dialog import configure_signal_edge
            configure_signal_edge(edge)
        except Exception as e:
            dumpException(e)

    def applySerializedConfig(self, data):
        """Applique une configuration sérialisée au contenu du nœud."""
        if not hasattr(self, "content"):
            return
        try:
            self.content.deserialize(data, {})
        except TypeError:
            self.content.deserialize(data)
        self.onInputChanged()

    def onDoubleClicked(self, event):
        """Ouvre un éditeur de configuration du nœud."""
        if self._is_declarative_node_class():
            self.openParametersDialog()
            return
        if self.__class__.__name__.startswith("CalcNode_") and hasattr(self, "openParametersDialog"):
            return

        if not hasattr(self, "content") or not hasattr(self.content, "serialize"):
            return
        try:
            data = self.content.serialize() or {}
        except Exception:
            data = {}

        field_specs = self._build_legacy_field_specs(data)
        result_specs = self._collect_inline_result_specs()
        if (not data) and (not result_specs):
            return

        dlg = GenericNodeConfigDialog(
            self,
            data,
            field_specs=field_specs,
            result_specs=result_specs,
            allow_raw_fallback=bool(data),
        )
        if dlg.exec_():
            self.applySerializedConfig(dlg.values())
            dlg.apply_node_display_options()

    @staticmethod
    def _humanize_key(key):
        txt = str(key or "").strip()
        if not txt:
            return txt
        txt = txt.replace("_", " ")
        return txt[0].upper() + txt[1:]

    @staticmethod
    def _normalize_key(text):
        return "".join(ch.lower() for ch in str(text or "") if ch.isalnum())

    def _collect_inline_param_specs(self):
        specs = {}
        ordered_specs = []
        content = getattr(self, "content", None)
        if content is None:
            return specs, ordered_specs

        # 1) Mapping robuste par noms d'attributs (ex: fluid <-> fluid_lbl).
        labels_by_stem = {}
        for attr_name, widget in vars(content).items():
            if isinstance(widget, QLabel) and attr_name.endswith("_lbl"):
                stem = attr_name[:-4]
                txt = (widget.text() or "").strip()
                if txt:
                    labels_by_stem[stem] = txt

        for attr_name, widget in vars(content).items():
            editor = None
            stem = None

            if isinstance(widget, QLineEdit) and attr_name.endswith("_edit"):
                stem = attr_name[:-5]
                editor = {"kind": "line"}
            elif isinstance(widget, QComboBox):
                stem = attr_name
                options = [widget.itemText(j) for j in range(widget.count())]
                editor = {"kind": "combo", "options": options}

            if stem is None or editor is None:
                continue

            label = labels_by_stem.get(stem, self._humanize_key(stem))
            spec_payload = {
                "label": label,
                "editor": editor,
            }

            # Ordre de déclaration des *_edit / QComboBox = ordre logique de sérialisation legacy.
            ordered_specs.append(spec_payload)

            aliases = {self._normalize_key(stem), self._normalize_key(label)}
            tokens = [t for t in str(stem).replace("-", "_").split("_") if t]
            if tokens:
                aliases.add(self._normalize_key(tokens[0]))

            for alias in aliases:
                if alias:
                    specs[alias] = spec_payload

        layout = getattr(content, "layout", None)
        if layout is None:
            return specs, ordered_specs

        # 2) Fallback par lecture du layout (quand les stems ne sont pas exploitables).
        use_layout_order = not ordered_specs
        for i in range(max(0, layout.count() - 1)):
            item = layout.itemAt(i)
            next_item = layout.itemAt(i + 1)
            if item is None or next_item is None:
                continue

            lbl_widget = item.widget()
            editor_widget = next_item.widget()
            if isinstance(lbl_widget, QLabel) and isinstance(editor_widget, (QLineEdit, QComboBox)):
                text = (lbl_widget.text() or "").strip()
                if text:
                    editor = {"kind": "line"}
                    if isinstance(editor_widget, QComboBox):
                        options = [editor_widget.itemText(j) for j in range(editor_widget.count())]
                        editor = {"kind": "combo", "options": options}

                    if use_layout_order:
                        ordered_specs.append({
                            "label": text,
                            "editor": editor,
                        })

                    key = self._normalize_key(text)
                    if key not in specs:
                        specs[key] = {
                            "label": text,
                            "editor": editor,
                        }

        return specs, ordered_specs

    def _collect_inline_result_specs(self):
        """Détecte les résultats affichables dans la modale legacy."""
        specs = []
        content = getattr(self, "content", None)
        if content is None:
            return specs

        param_stems = set()
        for attr_name, widget in vars(content).items():
            if isinstance(widget, QLineEdit) and attr_name.endswith("_edit"):
                param_stems.add(attr_name[:-5])
            elif isinstance(widget, QComboBox):
                param_stems.add(attr_name)

        used_value_attrs = set()

        for attr_name, widget in vars(content).items():
            if not (isinstance(widget, QLabel) and attr_name.endswith("_lbl_title")):
                continue

            stem = attr_name[:-10]
            if stem in param_stems:
                continue

            value_attr = f"{stem}_lbl"
            value_widget = getattr(content, value_attr, None)
            if not isinstance(value_widget, QLabel):
                continue

            title = (widget.text() or "").strip() or self._humanize_key(stem)
            specs.append({"label": title, "attr": value_attr})
            used_value_attrs.add(value_attr)

        for attr_name, widget in vars(content).items():
            if not (isinstance(widget, QLabel) and attr_name.endswith("_lbl")):
                continue
            if attr_name in used_value_attrs:
                continue

            stem = attr_name[:-4]
            if stem in param_stems:
                continue
            if hasattr(content, f"{stem}_lbl_title"):
                continue

            specs.append({"label": self._humanize_key(stem), "attr": attr_name})

        return specs

    def _build_legacy_field_specs(self, data):
        """Construit un mapping path->(label, type) lisible pour la modale legacy."""
        path_specs = {}
        inline_specs, ordered_specs = self._collect_inline_param_specs()
        ordered_idx = 0

        def next_ordered_spec(default_label, default_editor):
            nonlocal ordered_idx
            if ordered_idx < len(ordered_specs):
                spec = ordered_specs[ordered_idx]
                ordered_idx += 1
                return spec
            return {
                "label": default_label,
                "editor": default_editor,
            }

        def editor_from_label(label_text):
            spec = inline_specs.get(self._normalize_key(label_text), {})
            return spec.get("editor", {"kind": "line"})

        def fallback_by_path(path, seq_no):
            if path and path[-1][0] == "dict":
                key = str(path[-1][1])
                generic_key = key.startswith("value") or key in {"val", "x", "y", "z"}
                if generic_key:
                    return f"Parametre {seq_no}"
                return self._humanize_key(key)
            return f"Parametre {seq_no}"

        seq = 1

        def walk(obj, path):
            nonlocal seq
            if isinstance(obj, dict):
                for k, v in obj.items():
                    walk(v, path + [("dict", k)])
                return

            if isinstance(obj, (list, tuple)):
                for i, v in enumerate(obj):
                    walk(v, path + [("idx", i)])
                return

            if path and path[-1][0] == "dict":
                key = str(path[-1][1])
                norm = self._normalize_key(key)
                generic_key = key.startswith("value") or key in {"val", "x", "y", "z"}
                if norm in inline_specs:
                    label = inline_specs[norm]["label"]
                    editor = inline_specs[norm].get("editor", {"kind": "line"})
                elif generic_key:
                    default_label = fallback_by_path(path, seq)
                    ordered = next_ordered_spec(default_label, {"kind": "line"})
                    label = ordered["label"]
                    editor = ordered.get("editor", {"kind": "line"})
                else:
                    label = fallback_by_path(path, seq)
                    editor = editor_from_label(label)
            else:
                label = fallback_by_path(path, seq)
                editor = editor_from_label(label)

            path_specs[tuple(path)] = {
                "label": label,
                "editor": editor,
            }
            seq += 1

        walk(data, [])
        return path_specs


    def serialize(self):
        res = super().serialize()
        res['op_code'] = self.__class__.op_code
        # Rotation persistée pour restituer le schéma tel qu'enregistré (la
        # position est déjà sauvegardée par la classe de base Node).
        res['rotation'] = float(getattr(self, "_rotation", 0.0) or 0.0)
        if float(getattr(self, "icon_scale", 1.0) or 1.0) != 1.0:
            res['icon_scale'] = float(self.icon_scale)      # absent = 1 : scènes existantes inchangées
        res['mirror'] = bool(getattr(self, "_mirror", False))
        res['display_name'] = self.get_custom_display_name()
        res['show_equipment_name'] = bool(self.is_equipment_name_visible())
        return res

    def _raccord_de_signal_a_sa_place(self, data):
        """Scène enregistrée avant l'ajout de sorties de fluide à ce nœud : le raccord de signal y
        portait un autre rang. Le remettre au rang actuel, sinon ses liaisons passent sur un fluide."""
        rang = getattr(self, "SIGNAL_SOCKET_INDEX", None)
        sorties = data.get('outputs') or []
        if rang is None or len(sorties) >= len(self.outputs):
            return data
        signaux = [s for s in sorties if s.get('socket_type') == 5]
        if len(signaux) != 1 or signaux[0]['index'] == rang:
            return data
        return dict(data, outputs=[dict(s, index=rang) if s is signaux[0] else s for s in sorties])

    def deserialize(self, data, hashmap={}, restore_id=True):
        data = self._raccord_de_signal_a_sa_place(data)
        res = super().deserialize(data, hashmap, restore_id)
        try:
            if float(data.get('icon_scale', 1.0) or 1.0) != 1.0:
                self.set_icon_scale(float(data['icon_scale']))
        except Exception:
            pass
        try:
            # Défaut = rotation de classe (ex. AirOutput = 180°) si absente du JSON.
            self.set_rotation(float(data.get('rotation', getattr(self, "_rotation", 0.0)) or 0.0))
        except Exception:
            pass
        try:
            self.set_mirror(bool(data.get('mirror', getattr(self, "_mirror", False))))
        except Exception:
            pass
        self.set_node_display_options(
            display_name=data.get('display_name', getattr(self, "_display_name", "")),
            show_name=data.get('show_equipment_name', False),
        )
        if DEBUG_NODE_RUNTIME:
            print("Deserialized CalcNode '%s'" % self.__class__.__name__, "res:", res)
        return res
