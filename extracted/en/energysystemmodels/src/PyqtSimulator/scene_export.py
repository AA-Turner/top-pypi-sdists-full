# -*- coding: utf-8 -*-
"""Export SVG d'une scène PyqtSimulator, net à l'impression, avec rapport.

Problème (figure 1.7 du handbook) : le SVG exporté embarque les icônes de nœuds
en PNG à **1 pixel par unité de scène** (elles sont teintées selon l'état puis
dessinées comme pixmap). Une scène de 781 unités imprimée sur 12,7 cm donne
≈ 156 dpi pour les tracés — vectoriels, donc nets — mais moins pour les icônes,
qui sortent floues. Texte et traits sont vectoriels, seules les icônes sont raster.

Cette fonction n'y change rien par défaut (``raster_ppu=1``, pas de taille
finale : le fichier produit est celui de l'export historique). Deux options :

* ``raster_ppu`` : pixels par unité de scène des éléments raster (icônes). ≥ 4
  donne ≈ 600 dpi à 12,7 cm. Les icônes restent teintées comme à l'écran.
* ``width_cm``  : taille finale. Fixe ``width``/``height`` du SVG en mm (le
  ``viewBox`` ne change pas : rien n'est re-dessiné, les polices ne bougent pas) et
  alimente le rapport.

* ``label_scale`` : multiplie la police des badges, capteurs et afficheurs
  (multi-signaux compris) **à l'export seulement** — les nœuds ne bougent pas,
  seul leur cadre s'agrandit autour du texte. ``min_font_pt`` du rapport est
  mesuré APRÈS ce facteur ; ``min_label_scale`` donne le facteur minimal pour
  atteindre ``target_font_pt`` (défaut 5,5 pt) à la taille finale.

Rapport rendu (``dict``) : ``width_units``, ``height_units``, ``scale_mm_per_unit``
(None sans ``width_cm``), ``min_font_pt`` (plus petite police lisible, à cette
taille ; cible ≥ 6 pt), ``min_raster_dpi`` (plus petit dpi d'un élément raster, mesuré
sur le fichier écrit ; cible ≥ 300), ``n_images``, ``min_px_per_unit``, ``label_scale`` (appliqué), ``min_label_scale``
(None sans ``width_cm``).
"""
import base64
import re

from PyQt5.QtCore import QRect, QRectF, QSize, Qt
from PyQt5.QtGui import QImage, QPainter

_PT_PER_MM = 72.0 / 25.4
_IMAGE = re.compile(r"<image\b[^>]*>", re.S)


def _attr(tag, name):
    m = re.search(r'\b%s="([^"]*)"' % name, tag)
    return m.group(1) if m else None


def measure_images(svg_text):
    """[(largeur_unités, hauteur_unités, px_par_unité)] de chaque ``<image>`` PNG
    incorporée : le suréchantillonnage réellement présent dans le fichier."""
    out = []
    for tag in _IMAGE.findall(svg_text):
        href = _attr(tag, "xlink:href") or _attr(tag, "href") or ""
        m = re.match(r"data:image/[a-z]+;base64,(.*)", href, re.S)
        if not m:
            continue
        img = QImage.fromData(base64.b64decode(m.group(1)))
        try:
            w, h = float(_attr(tag, "width")), float(_attr(tag, "height"))
        except (TypeError, ValueError):
            continue
        if img.isNull() or w <= 0 or h <= 0:
            continue
        out.append((w, h, min(img.width() / w, img.height() / h)))
    return out


def smallest_font_px(gr_scene):
    """Plus petite police (en pixels de scène) des textes visibles, ou None."""
    from PyQt5.QtWidgets import QGraphicsProxyWidget, QGraphicsTextItem, QLabel
    sizes = []

    def px(font, dpi_y=96.0):
        if font.pixelSize() > 0:
            return float(font.pixelSize())
        if font.pointSizeF() > 0:
            return font.pointSizeF() * dpi_y / 72.0
        return None

    for it in gr_scene.items():
        if not it.isVisible() or it.opacity() == 0:
            continue
        if isinstance(it, QGraphicsTextItem) and it.toPlainText().strip():
            v = px(it.font())
            if v:
                sizes.append(v)
        elif isinstance(it, QGraphicsProxyWidget) and it.widget() is not None:
            for lbl in it.widget().findChildren(QLabel):
                if lbl.isVisibleTo(it.widget()) and lbl.text().strip():
                    v = px(lbl.font())
                    if v:
                        sizes.append(v)
    return min(sizes) if sizes else None


def _label_widgets(gr_scene):
    """[(nœud, QLabel)] des étiquettes de texte des nœuds compacts (badges,
    capteurs, afficheurs) — pas l'icône, qui porte un pixmap."""
    from PyQt5.QtWidgets import QLabel
    out = []
    for it in gr_scene.items():
        node = getattr(it, "node", None)
        content = getattr(node, "content", None)
        if content is None or not it.isVisible():
            continue
        for lbl in content.findChildren(QLabel):
            pm = lbl.pixmap()
            if (pm is None or pm.isNull()) and lbl.text().strip():
                out.append((node, lbl))
    return out


def _repolish(lbl):
    """Force la feuille de style à s'appliquer tout de suite (la police du widget
    n'est sinon relue qu'au prochain passage de la boucle d'événements)."""
    st = lbl.style()
    st.unpolish(lbl)
    st.polish(lbl)
    lbl.adjustSize()


def _apply_label_scale(gr_scene, factor):
    """Agrandit la police des étiquettes de ``factor`` ; rend l'état à restaurer."""
    saved, nodes = [], []
    for node, lbl in _label_widgets(gr_scene):
        lbl.ensurePolished()
        px = lbl.font().pixelSize()
        if px <= 0:
            px = int(round(lbl.font().pointSizeF() * 96.0 / 72.0))
        if px <= 0:
            continue
        saved.append((lbl, lbl.styleSheet()))
        css = lbl.styleSheet()
        if re.search(r"font-size\s*:\s*[\d.]+px", css):
            css = re.sub(r"font-size\s*:\s*[\d.]+px", "font-size: %dpx" % max(1, round(px * factor)), css)
        else:
            css += " QLabel { font-size: %dpx; }" % max(1, round(px * factor))
        lbl.setStyleSheet(css)
        _repolish(lbl)
        if node not in nodes:
            nodes.append(node)
    _refit(nodes)
    return saved, nodes


def _refit(nodes):
    for node in nodes:
        fit = getattr(node, "_fit_to_badge_text", None)
        if callable(fit):
            fit()


def _restore_labels(saved, nodes):
    for lbl, style in saved:
        lbl.setStyleSheet(style)
        _repolish(lbl)
    _refit(nodes)


def _set_physical_size(path, width_mm, height_mm):
    """Remplace width/height de l'élément <svg> racine par des mm (viewBox inchangé)."""
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()
    m = re.search(r"<svg\b[^>]*>", text)
    if not m:
        return
    head = m.group(0)
    new = re.sub(r'\bwidth="[^"]*"', 'width="%.3fmm"' % width_mm, head, count=1)
    new = re.sub(r'\bheight="[^"]*"', 'height="%.3fmm"' % height_mm, new, count=1)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text.replace(head, new, 1))


def export_scene_svg(gr_scene, path, width_cm=None, raster_ppu=1.0, margin=24,
                     source=None, transparent_background=True, label_scale=1.0,
                     target_font_pt=5.5):
    """Écrit ``gr_scene`` en SVG dans ``path`` et rend le rapport (voir le module).

    ``source`` : rectangle de scène à exporter (défaut : tous les éléments + marge).
    """
    from PyQt5.QtSvg import QSvgGenerator
    from PyqtSimulator import calc_node_base

    base_font_px = smallest_font_px(gr_scene)
    label_state = None
    if label_scale and float(label_scale) != 1.0:
        label_state = _apply_label_scale(gr_scene, float(label_scale))
    try:
        return _export(gr_scene, path, width_cm, raster_ppu, margin, source,
                       transparent_background, float(label_scale or 1.0),
                       target_font_pt, base_font_px)
    finally:
        if label_state is not None:
            _restore_labels(*label_state)


def _export(gr_scene, path, width_cm, raster_ppu, margin, source,
            transparent_background, label_scale, target_font_pt, base_font_px):
    from PyQt5.QtSvg import QSvgGenerator
    from PyqtSimulator import calc_node_base

    if source is None:
        source = gr_scene.itemsBoundingRect()
        if not source.isValid() or source.isNull():
            source = gr_scene.sceneRect()
        source = source.adjusted(-margin, -margin, margin, margin)
    size = source.size().toSize()
    width, height = max(1, size.width()), max(1, size.height())

    gen = QSvgGenerator()
    gen.setFileName(str(path))
    gen.setSize(QSize(width, height))
    gen.setViewBox(QRect(0, 0, width, height))
    gen.setTitle("PyqtSimulator Scene")
    gen.setDescription("Export vectoriel du schéma de simulation")

    painter = QPainter(gen)
    painter.setRenderHint(QPainter.Antialiasing, True)
    old_bg = bool(getattr(gr_scene, "_suppress_background", False))
    old_ppu = calc_node_base.EXPORT_RASTER_PPU
    if transparent_background:
        gr_scene._suppress_background = True
    calc_node_base.EXPORT_RASTER_PPU = float(raster_ppu) if raster_ppu and raster_ppu > 1.0 else None
    try:
        gr_scene.render(painter, QRectF(0, 0, width, height), source, Qt.KeepAspectRatio)
    finally:
        calc_node_base.EXPORT_RASTER_PPU = old_ppu
        gr_scene._suppress_background = old_bg
        painter.end()

    mm_per_unit = None
    if width_cm:
        mm_per_unit = float(width_cm) * 10.0 / width
        _set_physical_size(path, width * mm_per_unit, height * mm_per_unit)

    with open(path, "r", encoding="utf-8") as f:
        images = measure_images(f.read())
    min_ppu = min((i[2] for i in images), default=None)
    font_px = smallest_font_px(gr_scene)
    return {
        "width_units": width,
        "height_units": height,
        "scale_mm_per_unit": mm_per_unit,
        "min_font_pt": (font_px * mm_per_unit * _PT_PER_MM) if (font_px and mm_per_unit) else None,
        "min_raster_dpi": (min_ppu * 25.4 / mm_per_unit) if (min_ppu and mm_per_unit) else None,
        "n_images": len(images),
        "min_px_per_unit": min_ppu,
        "label_scale": label_scale,
        # facteur minimal (sur la police d'origine) pour atteindre target_font_pt
        "min_label_scale": ((target_font_pt / (base_font_px * mm_per_unit * _PT_PER_MM))
                            if (base_font_px and mm_per_unit) else None),
    }
