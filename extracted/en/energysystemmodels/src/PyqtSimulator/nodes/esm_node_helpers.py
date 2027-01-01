# -*- coding: utf-8 -*-
"""
Briques communes pour les nœuds enveloppant les modèles EnergySystemModels.

Objectif : éviter de dupliquer, dans chaque fichier de nœud, la construction de
l'IHM (champs de saisie + libellés de résultat), la (dé)sérialisation et la
conversion des ports fluides/air. Un nœud se décrit alors de façon déclarative :

    @register_node(OP_NODE_XXX)
    class CalcNode_Xxx(CalcNode):
        op_code = OP_NODE_XXX
        op_title = "Titre"
        icon = "icons/iso_enveloppe.svg"
        content_label_objname = "calc_node_xxx"
        INPUTS = [2]          # sockets d'entrée (le type sert à la couleur)
        OUTPUTS = [1]         # sockets de sortie
        FIELDS = [("hp", "Pression (bar)", 15.0)]     # QLineEdit numériques
        CHOICES = [("loc", "Position", ["a", "b"], "a")]  # QComboBox
        MULTI_CHOICES = [("mes", "Grandeurs", ["T", "P"], ["T"])]  # cases à cocher (liste ordonnée)
        RESULTS = [("q", "Puissance (kW)")]           # QLabel lecture seule
        def evalOperation(self, input1, input2):
            ...

Convention de données entre nœuds :
  - fluides thermodynamiques : [fluid_str, F(kg/s), P(bar), h(kJ/kg)]
  - air humide (AHU)         : [w(g/kg_as), F(kg/s), P(bar), h(kJ/kg_as)]
"""

from collections import OrderedDict
import os
import math

try:
    import pandas as pd
except Exception:  # pragma: no cover
    pd = None

from PyQt5.QtCore import Qt, QEvent, QTimer, QRect, QRectF, QPointF
from PyQt5.QtWidgets import (
    QLabel,
    QLineEdit,
    QComboBox,
    QTextEdit,
    QTabWidget,
    QVBoxLayout,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QScrollArea,
    QWidget,
    QPushButton,
    QCheckBox,
    QHBoxLayout,
    QFileDialog,
    QApplication,
    QToolTip,
    QTableWidget,
    QTableWidgetItem,
)
from PyQt5.QtGui import QIcon, QPixmap, QPainter, QColor, QFont, QImage, QPainterPath
try:
    from PyQt5.QtSvg import QSvgRenderer
except Exception:
    QSvgRenderer = None

from PyqtSimulator.calc_node_base import CalcNode, CalcGraphicsNode, UpstreamUnavailable
from NodeEditor.nodeeditor.node_content_widget import QDMNodeContentWidget
from NodeEditor.nodeeditor.utils import dumpException


GLOBAL_COMPACT_SHOW_NAME_LABEL = True

# Compatibilite retroactive: certains scripts externes importent encore
# `ESMNode` depuis ce module, alors que la classe de base unifiee est
# `CalcNode`.
ESMNode = CalcNode


class RotatingIconLabel(QLabel):
    """Icône d'un nœud COMPACT (capteur, afficheur) qui SUIT la rotation et
    le miroir du nœud (10/11/2026).

    L'icône compacte est un QLabel : la transformation que `paint()` applique
    au symbole des nœuds classiques ne l'atteignait pas. Un capteur tourné
    gardait donc son symbole droit pendant que ses sockets pivotaient.

    Le pixmap du label reste celui d'ORIGINE (`pixmap()` inchangé) : la forme
    de survol et le rectangle de référence des sockets en sont déduits et ne
    doivent pas être tournés une seconde fois. Seul le DESSIN est transformé,
    autour du centre du label — même ordre que `paint()` : miroir, puis
    rotation.
    """

    def __init__(self, node, parent=None):
        super().__init__(parent)
        self._node = node

    def _export_pixmap(self, pix):
        """Export imprimé (``calc_node_base.EXPORT_RASTER_PPU``) : pixmap re-rendu
        depuis le SVG du nœud à ``ppu`` pixels par unité, même taille logique que
        ``pix`` (ratio de pixels de l'appareil = ppu). ``None`` si hors export ou
        si l'icône n'est pas un SVG lisible : on garde alors le pixmap d'origine."""
        from PyqtSimulator import calc_node_base
        ppu = calc_node_base.EXPORT_RASTER_PPU
        if not ppu or ppu <= 1.0 or QSvgRenderer is None:
            return None
        resolver = getattr(self._node, "_resolve_legacy_icon_path", None)
        path = resolver() if callable(resolver) else ""
        if not path or not path.lower().endswith(".svg"):
            return None
        renderer = QSvgRenderer(path)
        if not renderer.isValid():
            return None
        ppu = min(8.0, float(ppu))
        w = max(2, int(round(pix.width() / pix.devicePixelRatio() * ppu)))
        h = max(2, int(round(pix.height() / pix.devicePixelRatio() * ppu)))
        hires = QPixmap(w, h)
        hires.fill(Qt.transparent)
        p = QPainter(hires)
        p.setRenderHint(QPainter.Antialiasing, True)
        renderer.render(p, QRectF(0.0, 0.0, float(w), float(h)))
        p.end()
        hires.setDevicePixelRatio(ppu)
        return hires

    def paintEvent(self, event):
        angle = float(getattr(self._node, "_rotation", 0.0) or 0.0)
        mirror = bool(getattr(self._node, "_mirror", False))
        pix = self.pixmap()
        if pix is not None and not pix.isNull():
            hires = self._export_pixmap(pix)
            if hires is not None:
                pix = hires
                painter = QPainter(self)
                painter.setRenderHint(QPainter.SmoothPixmapTransform)
                cx, cy = self.width() / 2.0, self.height() / 2.0
                painter.translate(cx, cy)
                if mirror:
                    painter.scale(-1.0, 1.0)
                painter.rotate(angle)
                painter.drawPixmap(QPointF(-pix.width() / pix.devicePixelRatio() / 2.0,
                                           -pix.height() / pix.devicePixelRatio() / 2.0), pix)
                painter.end()
                return
        if (not angle and not mirror) or pix is None or pix.isNull():
            super().paintEvent(event)
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)
        cx, cy = self.width() / 2.0, self.height() / 2.0
        painter.translate(cx, cy)
        if mirror:
            painter.scale(-1.0, 1.0)
        painter.rotate(angle)
        painter.drawPixmap(QPointF(-pix.width() / 2.0, -pix.height() / 2.0), pix)
        painter.end()


class ConfigCurvePreviewWidget(QWidget):
    """Mini-graphe Qt pour afficher des courbes de prévisualisation.

    Deux formes de données :

    * `{"curves": [...], "markers": [...], "x_ref": ...}` : UN graphique,
      toutes les courbes sur la même échelle verticale (forme historique) ;
    * `{"panels": [ {"title", "curves", "markers", "empty_text"}, ... ],
      "x_ref": ..., "x_label": ..., "x_name": ...}` : PLUSIEURS graphiques
      empilés, chacun avec sa propre échelle verticale, tous sur la MÊME
      échelle horizontale (10/11/2026 — courbes de pompe HMT / NPSH / P, dont
      les ordres de grandeur n'ont rien de commun).
    """

    PANEL_HEIGHT = 170

    def __init__(self, parent=None):
        super().__init__(parent)
        self._plot_data = None
        self._screen_points = []
        self._hover_index = -1
        self.setMinimumHeight(180)
        self.setMouseTracking(True)

    def set_plot_data(self, plot_data):
        self._plot_data = plot_data or None
        self._screen_points = []
        self._hover_index = -1
        panels = self._panels()
        self.setMinimumHeight(
            self.PANEL_HEIGHT * len(panels) if panels else 180)
        self.update()

    def _panels(self):
        data = self._plot_data
        if isinstance(data, dict) and data.get("panels"):
            return list(data["panels"])
        return []

    @staticmethod
    def _finite_points(curves):
        points = []
        for curve in curves:
            for x, y in curve.get("points", []):
                if x is None or y is None:
                    continue
                if not (math.isfinite(float(x)) and math.isfinite(float(y))):
                    continue
                points.append((float(x), float(y)))
        return points

    def mouseMoveEvent(self, event):
        super().mouseMoveEvent(event)
        if not self._screen_points:
            self._hover_index = -1
            QToolTip.hideText()
            return

        ex = event.pos().x()
        ey = event.pos().y()
        best_idx = -1
        best_d2 = None
        for i, pt in enumerate(self._screen_points):
            dx = pt["sx"] - ex
            dy = pt["sy"] - ey
            d2 = dx * dx + dy * dy
            if best_d2 is None or d2 < best_d2:
                best_d2 = d2
                best_idx = i

        if best_d2 is not None and best_d2 <= 100.0:  # 10 px radius
            self._hover_index = best_idx
            pt = self._screen_points[best_idx]
            QToolTip.showText(
                event.globalPos(),
                f"{pt['curve']}\n{pt.get('xname', 't')}={pt['x']:.4f}\nval={pt['y']:.6f}",
                self,
            )
        else:
            self._hover_index = -1
            QToolTip.hideText()

        self.update()

    def leaveEvent(self, event):
        super().leaveEvent(event)
        self._hover_index = -1
        QToolTip.hideText()
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        outer = self.rect().adjusted(6, 6, -6, -6)
        self._screen_points = []

        if not self._plot_data:
            painter.setPen(QColor("#cfd9df"))
            painter.setBrush(QColor("#ffffff"))
            painter.drawRoundedRect(outer, 6, 6)
            painter.setPen(QColor("#75838f"))
            painter.drawText(outer, Qt.AlignCenter, "Aperçu de courbe indisponible")
            painter.end()
            return

        panels = self._panels()
        if panels:
            # MÊME échelle horizontale pour tous les graphiques : l'étendue
            # des débits est prise sur l'ensemble des courbes.
            xs = [p[0] for panel in panels
                  for p in self._finite_points(panel.get("curves", []))]
            x_range = (min(xs), max(xs)) if xs else None
            height = outer.height() / float(len(panels))
            for i, panel in enumerate(panels):
                data = dict(panel)
                for key in ("x_ref", "x_label", "x_name"):
                    data.setdefault(key, self._plot_data.get(key))
                top = outer.top() + int(round(i * height))
                rect = outer.adjusted(0, top - outer.top(), 0, 0)
                rect.setHeight(int(height) - 4)
                self._paint_panel(painter, rect, data, x_range)
        else:
            self._paint_panel(painter, outer, self._plot_data, None)

        if 0 <= self._hover_index < len(self._screen_points):
            hp = self._screen_points[self._hover_index]
            painter.setPen(QColor("#000000"))
            painter.setBrush(QColor("#ffffff"))
            painter.drawEllipse(QPointF(hp["sx"], hp["sy"]), 4.0, 4.0)
            painter.setPen(QColor(hp["color"]))
            painter.setBrush(QColor(hp["color"]))
            painter.drawEllipse(QPointF(hp["sx"], hp["sy"]), 2.5, 2.5)

        painter.end()

    def _paint_panel(self, painter, outer, data, x_range):
        """Trace UN graphique dans `outer`. `x_range` impose l'étendue
        horizontale (graphiques empilés) ; None = celle des courbes."""
        painter.setPen(QColor("#cfd9df"))
        painter.setBrush(QColor("#ffffff"))
        painter.drawRoundedRect(outer, 6, 6)

        curves = list(data.get("curves", []))
        points = self._finite_points(curves)
        title = data.get("title")

        if not points:
            painter.setPen(QColor("#75838f"))
            texte = str(data.get("empty_text") or "Aucun point valide")
            if title:
                texte = "%s — %s" % (title, texte)
            painter.drawText(outer, Qt.AlignCenter, texte)
            return

        x_values = [p[0] for p in points]
        y_values = [p[1] for p in points]
        x_min, x_max = min(x_values), max(x_values)
        if x_range is not None:
            x_min, x_max = x_range
        y_min, y_max = min(y_values), max(y_values)
        if x_min == x_max:
            x_min -= 1.0
            x_max += 1.0
        if y_min == y_max:
            y_min -= 0.1
            y_max += 0.1

        x_pad = (x_max - x_min) * 0.05
        y_pad = (y_max - y_min) * 0.10
        x_min -= x_pad
        x_max += x_pad
        y_min -= y_pad
        y_max += y_pad

        plot = outer.adjusted(40, 16, -12, -28)

        # grille
        grid_pen = QColor("#edf2f6")
        painter.setPen(grid_pen)
        for i in range(1, 5):
            xg = plot.left() + i * (plot.width() / 5.0)
            painter.drawLine(int(xg), plot.top(), int(xg), plot.bottom())
        for i in range(1, 4):
            yg = plot.top() + i * (plot.height() / 4.0)
            painter.drawLine(plot.left(), int(yg), plot.right(), int(yg))

        painter.setPen(QColor("#8ea0ad"))
        painter.drawRect(plot)

        def map_x(x):
            return plot.left() + (x - x_min) * plot.width() / (x_max - x_min)

        def map_y(y):
            return plot.bottom() - (y - y_min) * plot.height() / (y_max - y_min)

        x_ref = data.get("x_ref")
        if x_ref is not None and math.isfinite(float(x_ref)):
            xr = map_x(float(x_ref))
            painter.setPen(QColor("#7f8c8d"))
            painter.drawLine(int(xr), plot.top(), int(xr), plot.bottom())

        markers = []
        for marker in data.get("markers", []) or []:
            try:
                mx = marker.get("x")
                my = marker.get("y")
                if mx is None or my is None:
                    continue
                if not (math.isfinite(float(mx)) and math.isfinite(float(my))):
                    continue
                markers.append(marker)
            except Exception:
                continue

        for curve in curves:
            color = QColor(str(curve.get("color", "#2980b9")))
            painter.setPen(color)
            path = QPainterPath()
            started = False
            painter.setBrush(Qt.NoBrush)       # sinon rempli avec la couleur de la courbe précédente
            local_points = []
            for x, y in curve.get("points", []):
                if x is None or y is None:
                    started = False
                    continue
                if not (math.isfinite(float(x)) and math.isfinite(float(y))):
                    started = False
                    continue
                pt = QPointF(map_x(float(x)), map_y(float(y)))
                if not started:
                    path.moveTo(pt)
                    started = True
                else:
                    path.lineTo(pt)
                local_points.append((pt, float(x), float(y)))
            painter.drawPath(path)

            # Points visibles et exploités au survol.
            painter.setBrush(color)
            for pt, xv, yv in local_points:
                painter.drawEllipse(pt, 2.0, 2.0)
                self._screen_points.append({
                    "xname": str(data.get("x_name") or "t"),
                    "curve": str(curve.get("name", "courbe")),
                    "x": xv,
                    "y": yv,
                    "sx": pt.x(),
                    "sy": pt.y(),
                    "color": color,
                })

        for marker in markers:
            marker_color = QColor(str(marker.get("color", "#e74c3c")))
            mx = map_x(float(marker["x"]))
            my = map_y(float(marker["y"]))
            painter.setPen(QColor("#000000"))
            painter.setBrush(QColor("#ffffff"))
            painter.drawEllipse(QPointF(mx, my), 6.0, 6.0)
            painter.setPen(marker_color)
            painter.setBrush(marker_color)
            painter.drawEllipse(QPointF(mx, my), 4.0, 4.0)
            label = str(marker.get("label", "Point de fonctionnement"))
            painter.setPen(QColor("#2f3d46"))
            painter.drawText(int(mx) + 8, int(my) - 8, label)

        # légende
        legend_x = plot.left() + 6
        legend_y = plot.top() + 6
        for curve in curves:
            color = QColor(str(curve.get("color", "#2980b9")))
            name = str(curve.get("name", "courbe"))
            painter.setPen(color)
            painter.drawLine(legend_x, legend_y + 5, legend_x + 14, legend_y + 5)
            painter.setPen(QColor("#2f3d46"))
            painter.drawText(legend_x + 18, legend_y + 9, name)
            legend_y += 14

        # libellés d'axe (valeurs min/max)
        painter.setPen(QColor("#60707c"))
        painter.drawText(plot.left() - 32, plot.top() + 4, f"{y_max:.2f}")
        painter.drawText(plot.left() - 32, plot.bottom(), f"{y_min:.2f}")
        painter.drawText(plot.left(), plot.bottom() + 16, f"{x_min:.2f}")
        painter.drawText(plot.right() - 28, plot.bottom() + 16, f"{x_max:.2f}")
        x_label = data.get("x_label")
        if x_label:
            painter.drawText(plot.left(), plot.bottom() + 4, plot.width(), 14,
                             Qt.AlignHCenter | Qt.AlignTop, str(x_label))


#: Liste des fluides CoolProp proposés par les nœuds Source (mutualisée pour ne
#: pas la dupliquer dans chaque fichier de nœud). Ordre : les 2 usuels d'abord.
COOLPROP_FLUIDS = [
    "ammonia", "water",
    "1-Butene", "Acetone", "Air", "Ammonia", "Argon", "Benzene", "CarbonDioxide",
    "CarbonMonoxide", "CarbonylSulfide", "CycloHexane", "CycloPropane", "Cyclopentane",
    "D4", "D5", "D6", "Deuterium", "Dichloroethane", "DiethylEther", "DimethylCarbonate",
    "DimethylEther", "Ethane", "Ethanol", "EthylBenzene", "Ethylene", "EthyleneOxide",
    "Fluorine", "HFE143m", "HeavyWater", "Helium", "Hydrogen", "HydrogenChloride",
    "HydrogenSulfide", "IsoButane", "IsoButene", "Isohexane", "Isopentane", "Krypton",
    "MD2M", "MD3M", "MD4M", "MDM", "MM", "Methane", "Methanol", "MethylLinoleate",
    "MethylLinolenate", "MethylOleate", "MethylPalmitate", "MethylStearate", "Neon",
    "Neopentane", "Nitrogen", "NitrousOxide", "Novec649", "OrthoDeuterium",
    "OrthoHydrogen", "Oxygen", "ParaDeuterium", "ParaHydrogen", "Propylene", "Propyne",
    "R11", "R113", "R114", "R115", "R116", "R12", "R123", "R1233zd(E)", "R1234yf",
    "R1234ze(E)", "R1234ze(Z)", "R124", "R125", "R13", "R134a", "R13I1", "R14", "R141b",
    "R142b", "R143a", "R152A", "R161", "R21", "R218", "R22", "R227EA", "R23", "R236EA",
    "R236FA", "R245ca", "R245fa", "R32", "R365MFC", "R40", "R404A", "R407C", "R41",
    "R410A", "R507A", "RC318", "SES36", "SulfurDioxide", "SulfurHexafluoride", "Toluene",
    "Water", "Xenon", "cis-2-Butene", "m-Xylene", "n-Butane", "n-Decane", "n-Dodecane",
    "n-Heptane", "n-Hexane", "n-Nonane", "n-Octane", "n-Pentane", "n-Propane",
    "n-Undecane", "o-Xylene", "p-Xylene", "trans-2-Butene",
]


# ---------------------------------------------------------------------------
# Ports : conversion tableau <-> objet port de la librairie
# ---------------------------------------------------------------------------

def _require_stream(arr):
    """Refuse explicitement un courant amont absent.

    Un tableau ``None`` signifie que le noeud amont n'a pas pu etre calcule
    (en erreur, non connecte, ou pris dans une maille que le moteur historique
    a passe unique ne sait pas resoudre). On leve ``UpstreamUnavailable`` :
    le noeud est marque invalide avec ce message en infobulle, sans trace
    d'exception dans la console (au lieu d'un TypeError « 'NoneType' object is
    not subscriptable » imprime pour chaque noeud aval).
    """
    if arr is None:
        raise UpstreamUnavailable("Entrée amont indisponible : le nœud amont n'est pas calculé "
                         "(erreur en amont, entrée non connectée ou réseau maillé — "
                         "utiliser « Forcer le solveur nodal »).")
    if not isinstance(arr, (list, tuple)) or len(arr) < 4:
        raise UpstreamUnavailable(PAS_UN_COURANT)
    return arr


PAS_UN_COURANT = ("Le raccord amont ne porte pas de courant de fluide (raccord de signal ou nœud "
                  "sans circulation) : relier une sortie de fluide, ou un afficheur pour un signal.")


def courant_relie(node, index=0):
    """Courant ``[fluide, F, P, h]`` reçu sur l'entrée ``index``, ``None`` si rien n'y est relié.

    Pour les nœuds à raccords FACULTATIFS (``OPTIONAL_INPUT_INDICES``) : sans liaison, le nœud
    calcule avec ses champs. Un amont relié mais non calculé lève ``UpstreamUnavailable``."""
    amont, sortie = node.getInputWithSocketIndex(index)
    if amont is None:
        return None
    return _require_stream(amont.eval(sortie))


def port_relie(node, index=0):
    """``FluidPort`` reçu sur l'entrée ``index``, ``None`` si rien n'y est relié."""
    arr = courant_relie(node, index)
    if arr is None:
        return None
    if is_air_payload(arr):
        raise ValueError("Entrée %d : un courant d'air humide arrive, un fluide est attendu." % (index + 1))
    return make_fluid_port(arr)


def make_fluid_port(arr):
    """Construit un FluidPort à partir de [fluid, F(kg/s), P(bar), h(kJ/kg)]."""
    _require_stream(arr)
    from ThermodynamicCycles.FluidPort.FluidPort import FluidPort
    a = FluidPort()
    charge = arr[0]
    if isinstance(charge, dict) and charge.get('backend') == 'composition':
        # Courant MULTI-CONSTITUANTS : la composition voyage dans l'emplacement
        # `fluid` sous forme de dictionnaire, comme le fait deja le melange de
        # gaz humide. Le format historique a quatre elements reste intact : les
        # noeuds qui lisent arr[1..3] ne voient aucune difference.
        a.set_composition(dict(charge.get('composition') or {}),
                          basis=charge.get('basis') or 'mole')
        if charge.get('T') is not None:
            a.T = charge['T']                # K, donnée : aucun modèle ne la déduit de h
    else:
        a.fluid = charge
    a.F = arr[1]
    a.P = arr[2] * 1e5
    a.h = None if arr[3] is None else arr[3] * 1000
    return a


def fluid_out(port):
    """Sérialise un FluidPort de sortie en [fluid, F(kg/s), P(bar), h(kJ/kg)]."""
    fluid = port.fluid
    if (getattr(port, "thermo_backend", None) == "humid_gas_mixture"
            or fluid == "humid_gas_mixture"):
        fluid = {
            "fluid": "humid_gas_mixture",
            "backend": "humid_gas_mixture",
            "composition": dict(getattr(port, "composition", {}) or {}),
        }
    elif (getattr(port, 'thermo_backend', None) == 'composition'
          or fluid == 'composition'):
        fluid = {
            'fluid': 'composition',
            'backend': 'composition',
            'composition': dict(getattr(port, 'composition', {}) or {}),
            'basis': getattr(port, 'composition_basis', None),
        }
        if port.T is not None:
            fluid['T'] = float(port.T)
        return [fluid, port.F, None if port.P is None else port.P / 1e5,
                None if port.h is None else port.h / 1000]
    return [fluid, port.F, port.P / 1e5, port.h / 1000]


def make_air_port(arr):
    """Construit un AirPort à partir de [w(g/kg), F(kg/s), P(bar), h(kJ/kg)]."""
    _require_stream(arr)
    from AHU.AirPort.AirPort import AirPort
    a = AirPort()
    a.w = arr[0]
    a.F = arr[1]
    a.P = arr[2] * 1e5
    a.h = arr[3]
    return a


def air_out(port):
    """Sérialise un AirPort de sortie en [w(g/kg), F(kg/s), P(bar), h(kJ/kg)]."""
    return [port.w, port.F, port.P / 1e5, port.h]


def is_air_payload(value):
    """Vrai si `value` transporte un port d'air humide, faux pour un FluidPort.

    Les deux ports circulent dans les mêmes sockets sous forme de liste à
    4 éléments ; seul le premier les distingue :
      - AirPort   : w, humidité absolue en g/kg-as -> nombre
      - FluidPort : le fluide, nom CoolProp ou dict de composition -> non-nombre
    """
    try:
        head = value[0]
    except (TypeError, IndexError, KeyError):
        return False
    return isinstance(head, (int, float)) and not isinstance(head, bool)


def air_as_fluid_port(arr):
    """FluidPort d'air sec équivalent (mêmes T, P et débit) à un port d'air humide.

    Les modèles aérauliques/hydrauliques de `ThermodynamicCycles` raisonnent sur
    un FluidPort CoolProp : ce pont permet de les alimenter depuis la chaîne CTA
    sans les modifier. Aux conditions CTA (w de 5 à 15 g/kg-as), masse volumique
    et viscosité de l'air humide s'écartent de ~1 % de celles de l'air sec, très
    en dessous de l'incertitude d'un calcul de perte de charge.
    """
    _require_stream(arr)
    from AHU.air_humide import air_humide
    from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI

    port = FluidPort()
    port.fluid = "Air"
    port.F = arr[1]
    port.P = arr[2] * 1e5
    t_db = air_humide.Air_T_db(h=arr[3], w=arr[0])
    port.h = ThermoPropsSI("H", "P", port.P, "T", t_db + 273.15, "Air")
    return port


def make_humid_gas_port(arr):
    """Construit un HumidGasMixturePort à partir d'une liste ou d'un port existant.

    Format recommandé :
      [composition_dict, F(kg/s), P(bar), h(kJ/kg), T(C), T_condensation(C)]
    """
    _require_stream(arr)
    from ThermodynamicCycles.Combustion.NG_Boiler_Efficiency_EN1295X import HumidGasMixturePort

    if hasattr(arr, 'composition') and hasattr(arr, 'F'):
        return arr

    port = HumidGasMixturePort()
    fluid_payload = arr[0] if len(arr) > 0 else None
    if isinstance(fluid_payload, dict) and 'composition' in fluid_payload:
        port.composition = dict(fluid_payload.get('composition') or {})
    elif isinstance(fluid_payload, dict):
        # Rétrocompat: ancien format où arr[0] était directement la composition.
        port.composition = dict(fluid_payload)
    else:
        port.composition = {}
    port.F = arr[1] if len(arr) > 1 else None
    port.P = arr[2] * 1e5 if len(arr) > 2 and arr[2] is not None else port.P
    port.h = arr[3] * 1000 if len(arr) > 3 and arr[3] is not None else None
    if len(arr) > 4 and arr[4] is not None:
        port.T = arr[4] + 273.15
    if len(arr) > 5 and arr[5] is not None:
        port.T_condensation = arr[5]
    return port


def humid_gas_out(port):
    """Sérialise un HumidGasMixturePort en [composition, F, P(bar), h(kJ/kg), T(C), T_condensation(C)]."""
    fluid_payload = {
        'fluid': 'humid_gas_mixture',
        'backend': 'humid_gas_mixture',
        'composition': dict(getattr(port, 'composition', {}) or {}),
    }
    return [
        fluid_payload,
        getattr(port, 'F', None),
        (port.P / 1e5) if getattr(port, 'P', None) is not None else None,
        (port.h / 1000) if getattr(port, 'h', None) is not None else None,
        (port.T - 273.15) if getattr(port, 'T', None) is not None else None,
        getattr(port, 'T_condensation', None),
    ]


# Aliases métier pour compatibilité et lisibilité
make_flue_gas_port = make_humid_gas_port
flue_gas_out = humid_gas_out


def fmt(value, spec="%.3f", scale=1.0):
    """Formatage tolérant aux None : renvoie "-" si la valeur est absente."""
    try:
        return spec % (value * scale)
    except (TypeError, ValueError):
        return "-"


def _compact_label(text, max_len=22):
    """Raccourcit les libellés pour l'affichage dans le nœud compact."""
    if not text:
        return ""
    short = text.split("(")[0].strip()
    if len(short) > max_len:
        return short[: max_len - 1] + "…"
    return short


def _resolve_node_icon_path(node):
    """Résout le chemin d'icône d'un nœud (relatif/absolu) de façon robuste."""
    raw = str(getattr(node, "icon", "") or "")
    if not raw:
        return ""

    normalized = raw.replace("\\", os.sep).replace("/", os.sep)
    if os.path.isabs(normalized) and os.path.exists(normalized):
        return normalized

    # Les icônes sont généralement sous src/PyqtSimulator/nodes/icons
    here = os.path.dirname(__file__)
    candidate1 = os.path.normpath(os.path.join(here, normalized))
    if os.path.exists(candidate1):
        return candidate1

    candidate2 = os.path.normpath(os.path.join(here, "icons", os.path.basename(normalized)))
    if os.path.exists(candidate2):
        return candidate2

    return ""


def _tint_pixmap_for_light_scene(pixmap):
    """Noircit un symbole pour conserver le contraste sur fond de scène blanc.

    Les SVG historiques sont souvent clairs (pensés pour un fond sombre).
    Cette teinte s'applique uniquement à l'aperçu d'icône dans le nœud compact.
    """
    if pixmap is None or pixmap.isNull():
        return pixmap
    tinted = QPixmap(pixmap.size())
    tinted.fill(Qt.transparent)
    p = QPainter(tinted)
    p.drawPixmap(0, 0, pixmap)
    p.setCompositionMode(QPainter.CompositionMode_SourceIn)
    p.fillRect(tinted.rect(), QColor(0, 0, 0, 255))
    p.end()
    return tinted


def _render_symbol_pixmap(icon_path, side):
    """Rendu net d'un symbole, avec voie vectorielle dédiée pour SVG."""
    side = max(16, int(side))
    if icon_path and icon_path.lower().endswith(".svg"):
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
            scale = min(float(side) / src_w, float(side) / src_h) if src_w > 0.0 and src_h > 0.0 else 1.0
            rw = src_w * scale
            rh = src_h * scale
            x = (float(side) - rw) * 0.5
            y = (float(side) - rh) * 0.5
            renderer.render(p, QRectF(x, y, rw, rh))
            p.end()
            return canvas
        except Exception:
            return QPixmap()
    return QIcon(icon_path).pixmap(side, side)


def _build_compact_icon_with_label(node, size=72):
    """Build a compact symbol pixmap with the node label integrated in the same area."""
    canvas = QPixmap(int(size), int(size))
    canvas.fill(Qt.transparent)

    painter = QPainter(canvas)
    painter.setRenderHint(QPainter.Antialiasing)

    # Draw symbol if available, centered in the same visual space.
    icon_path = _resolve_node_icon_path(node)
    symbol_path = QPainterPath()
    if icon_path:
        symbol_side = max(16, int(size))
        symbol = _render_symbol_pixmap(icon_path, symbol_side)
        if not symbol.isNull():
            symbol = _tint_pixmap_for_light_scene(symbol)
            x = int((canvas.width() - symbol.width()) / 2)
            y = int((canvas.height() - symbol.height()) / 2)
            painter.drawPixmap(x, y, symbol)

            # Build a shape path from non-transparent pixels so the node contour follows the symbol.
            img = symbol.toImage().convertToFormat(QImage.Format_ARGB32)
            for yy in range(img.height()):
                run_start = -1
                for xx in range(img.width()):
                    alpha = QColor.fromRgba(img.pixel(xx, yy)).alpha()
                    if alpha > 32 and run_start < 0:
                        run_start = xx
                    elif alpha <= 32 and run_start >= 0:
                        symbol_path.addRect(x + run_start, y + yy, xx - run_start, 1)
                        run_start = -1
                if run_start >= 0:
                    symbol_path.addRect(x + run_start, y + yy, img.width() - run_start, 1)

    # Overlay label within the symbol area to avoid increasing node footprint.
    if hasattr(node, "get_display_name_text"):
        title = str(node.get_display_name_text() or "")
    else:
        title = str(getattr(node, "op_title", "") or "")

    show_name_label = bool(getattr(node, "COMPACT_SHOW_NAME_LABEL", GLOBAL_COMPACT_SHOW_NAME_LABEL))
    if hasattr(node, "is_equipment_name_visible"):
        show_name_label = show_name_label and bool(node.is_equipment_name_visible())
    if title and show_name_label:
        overlay_h = 20
        overlay_rect = QRect(0, canvas.height() - overlay_h, canvas.width(), overlay_h)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(0, 0, 0, 160))
        painter.drawRoundedRect(overlay_rect, 5, 5)

        font = QFont("Segoe UI", 8)
        font.setBold(True)
        painter.setFont(font)
        painter.setPen(QColor("white"))
        painter.drawText(overlay_rect.adjusted(4, 0, -4, 0), Qt.AlignCenter, _compact_label(title, max_len=18))

    painter.end()

    # Expose symbol contour through common attributes shared by all node categories.
    node._compact_symbol_shape_path = symbol_path.simplified()
    node._compact_symbol_bounds = node._compact_symbol_shape_path.boundingRect()
    node._node_symbol_shape_path = node._compact_symbol_shape_path
    node._node_symbol_bounds = node._compact_symbol_bounds
    node._node_symbol_pixmap = canvas
    node._node_symbol_draw_rect = QRectF(0, 0, float(canvas.width()), float(canvas.height()))
    return canvas


class ParamDialog(QDialog):
    """Fenêtre modale de configuration des paramètres d'un nœud ESM."""

    def __init__(self, node, parent=None):
        super().__init__(parent)
        self.node = node
        self.edits = {}
        self.combos = {}
        self.result_labels = {}
        self._df_view = None
        self._config_preview_view = None
        self._config_curve_view = None
        self._pending_recalculation = False
        self._display_name_edit = None
        self._show_name_checkbox = None

        self.setWindowTitle(f"{node.op_title} - Configuration")
        self.resize(620, 700)

        root_layout = QVBoxLayout(self)
        tabs = QTabWidget(self)
        root_layout.addWidget(tabs)

        # Onglet Resultats DEFILANT : tout le contenu (df + sorties FluidPort +
        # courbe de reseau + etat) tient dans un QScrollArea -> un slider apparait
        # des que ca deborde, l'utilisateur voit TOUS les resultats.
        results_tab = QWidget(self)
        results_outer = QVBoxLayout(results_tab)
        results_outer.setContentsMargins(0, 0, 0, 0)
        results_scroll = QScrollArea(results_tab)
        results_scroll.setWidgetResizable(True)
        results_host = QWidget(results_scroll)
        results_layout = QVBoxLayout(results_host)
        results_layout.setContentsMargins(8, 8, 8, 8)
        results_layout.setSpacing(8)

        results_caption = QLabel("Résultats", results_host)
        results_caption.setStyleSheet("font-weight: bold;")
        results_layout.addWidget(results_caption)

        self._df_view = QTextEdit(results_tab)
        self._df_view.setReadOnly(True)
        self._df_view.setLineWrapMode(QTextEdit.NoWrap)
        self._df_view.setMinimumHeight(280)
        self._df_view.setPlaceholderText("Le DataFrame du nœud apparaîtra ici s'il existe.")
        results_layout.addWidget(self._df_view)

        btn_row = QHBoxLayout()
        btn_copy = QPushButton("Copier", results_tab)
        btn_copy.clicked.connect(self._copy_results)
        btn_csv = QPushButton("Exporter CSV", results_tab)
        btn_csv.clicked.connect(self._export_csv)
        btn_row.addWidget(btn_copy)
        btn_row.addWidget(btn_csv)
        btn_row.addStretch()
        results_layout.addLayout(btn_row)

        # Valeurs de sortie du/des FluidPort (Outlet, Outlet_St, Outlet_S...) :
        # toutes les grandeurs calculees du port, en plus du DataFrame .df.
        outlet_caption = QLabel("Ports fluides — Entrées / Sorties", results_tab)
        outlet_caption.setStyleSheet("font-weight: bold;")
        results_layout.addWidget(outlet_caption)
        self._outlet_view = QTextEdit(results_tab)
        self._outlet_view.setReadOnly(True)
        self._outlet_view.setLineWrapMode(QTextEdit.NoWrap)
        self._outlet_view.setMaximumHeight(180)
        self._outlet_view.setPlaceholderText("Les grandeurs des FluidPort d'entrée et de sortie apparaîtront ici.")
        results_layout.addWidget(self._outlet_view)

        # Courbe de reseau embarquee (composants hydrauliques) : le modele expose
        # network_plot_kwargs() -> perte de charge vs debit + point de fonctionnement.
        self._net_canvas = None
        self._net_tick = 0
        self._build_network_curve(results_layout, results_tab)

        # Profil embarque (ex. ballon stratifie : T vs strates) : le noeud expose
        # realtime_profile_data() -> trace temps reel, opt-in (case a cocher).
        self._prof_canvas = None
        self._build_profile_curve(results_layout, results_tab)

        # Table de SELECTION des flux (etude de pincement) : le noeud expose
        # pinch_stream_table() -> une case a cocher par flux releve sur la scene.
        self._pinch_table = None
        self._build_pinch_streams(results_layout, results_tab)

        # Courbe energie vs temps (ex. ballon stratifie : energie stockee/destockee) :
        # le noeud expose realtime_energy_data() -> serie temporelle, opt-in.
        self._egy_canvas = None
        self._build_energy_curve(results_layout, results_tab)

        sep_state = QLabel("État de la simulation", results_tab)
        sep_state.setStyleSheet("font-weight: bold;")
        results_layout.addWidget(sep_state)
        self._status_label = QLabel("-", results_tab)
        results_layout.addWidget(QLabel("État", results_tab))
        results_layout.addWidget(self._status_label)
        self._log_label = QLabel("", results_tab)
        self._log_label.setWordWrap(True)
        self._log_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        results_layout.addWidget(QLabel("Journal", results_host))
        results_layout.addWidget(self._log_label)
        results_layout.addStretch(1)

        results_host.setLayout(results_layout)
        results_scroll.setWidget(results_host)
        results_outer.addWidget(results_scroll)

        config_tab = QWidget(self)
        config_layout = QVBoxLayout(config_tab)
        config_layout.setContentsMargins(8, 8, 8, 8)
        config_layout.setSpacing(8)

        scroll = QScrollArea(config_tab)
        scroll.setWidgetResizable(True)
        scroll_host = QWidget(scroll)
        form = QFormLayout(scroll_host)

        self._form = form
        # Texte d'aide du nœud (`HELP_TEXT`), repris en infobulle dans la palette.
        help_text = getattr(self.node, "HELP_TEXT", "")
        if help_text:
            help_label = QLabel(help_text, config_tab)
            help_label.setWordWrap(True)
            config_layout.addWidget(help_label)
        # Un champ peut porter une CHOICE d'unite SUR LA MEME LIGNE (ex. Source :
        # 'débit' + combo d'unite) via FIELD_UNIT_CHOICE = {field_key: choice_key}.
        unit_map = dict(getattr(self.node, "FIELD_UNIT_CHOICE", {}) or {})
        choices_by_key = {c[0]: c for c in getattr(self.node, "CHOICES", [])}
        consumed_choices = set()
        # FORM_ORDER = [cles] sur le noeud : ordre des lignes, champs et choix meles
        # (ex. CTA : chaque module suivi de ses reglages). Absent : champs puis choix.
        rows = []

        def _make_combo(ck, coptions, cdefault):
            combo = QComboBox(self)
            for opt in coptions:
                combo.addItem(str(opt))
            combo.setCurrentText(self.node.get_choice_text(ck, cdefault))
            self.combos[ck] = combo
            return combo

        for key, label, default in getattr(self.node, "FIELDS", []):
            edit = QLineEdit(self.node.get_param_text(key, default), self)
            self.edits[key] = edit
            # Saisie bornee a N decimales (`FIELD_DECIMALS = {cle: N}` sur le
            # noeud) : le chiffre en trop n'entre pas dans le champ. Virgule
            # ou point acceptes ; le noeud normalise.
            decimals = getattr(self.node, "FIELD_DECIMALS", {}).get(key)
            if decimals is not None:
                from PyQt5.QtCore import QRegularExpression
                from PyQt5.QtGui import QRegularExpressionValidator
                edit.setValidator(QRegularExpressionValidator(QRegularExpression(
                    r"\d*(?:[.,]\d{0,%d})?" % int(decimals)), edit))
                edit.setToolTip("Saisie limitée à %d décimale%s (ex. 6,5)."
                                % (decimals, "s" if decimals > 1 else ""))
            # Aide longue d'un champ (`FIELD_TIPS = {cle: texte}` sur le noeud) :
            # en infobulle, pour garder un libelle court dans le formulaire.
            tip = getattr(self.node, "FIELD_TIPS", {}).get(key)
            if tip:
                edit.setToolTip((edit.toolTip() + "\n" if edit.toolTip() else "") + tip)
            edit.setProperty("esm_base_tip", edit.toolTip())
            unit_ck = unit_map.get(key)
            if unit_ck and unit_ck in choices_by_key and unit_ck not in consumed_choices:
                _, _, coptions, cdefault = choices_by_key[unit_ck]
                combo = _make_combo(unit_ck, coptions, cdefault)
                consumed_choices.add(unit_ck)
                row = QWidget(self)
                h = QHBoxLayout(row)
                h.setContentsMargins(0, 0, 0, 0)
                h.setSpacing(6)
                h.addWidget(edit, 1)     # champ debit prend la place
                h.addWidget(combo, 0)    # combo d'unite a cote
                rows.append((key, label, row))
            else:
                rows.append((key, label, edit))

        # Choix à SÉLECTION MULTIPLE (`MULTI_CHOICES`) : une ligne par option, avec sa case
        # à cocher et, si l'option a des unités (`MULTI_CHOICE_UNITS`), sa liste d'unités,
        # active quand la case est cochée. L'ordre de la sélection est tenu ici
        # (`_multi_orders`) et non lu dans les cases : une option nouvellement cochée
        # s'ajoute à la fin. Remplace la liste déroulante de même clé et l'ancienne liste
        # d'unités (`MULTI_CHOICE_UNIT_CHOICE`).
        self.multi_checks = {}
        self.multi_unit_combos = {}
        self._multi_orders = {}
        multi_keys = {m[0] for m in getattr(self.node, "MULTI_CHOICES", None) or []}
        multi_keys |= {u for k, u in dict(getattr(self.node, "MULTI_CHOICE_UNIT_CHOICE", None) or {}).items()
                       if k in multi_keys}

        for key, label, options, default in getattr(self.node, "CHOICES", []):
            if key in consumed_choices:      # deja placee en ligne avec son champ
                continue
            if key in multi_keys:            # rendue en cases à cocher ci-dessous
                continue
            combo = _make_combo(key, options, default)
            rows.append((key, label, combo))

        for key, label, options, default in getattr(self.node, "MULTI_CHOICES", None) or []:
            selection = self.node.multi_choice(key, default)
            self._multi_orders[key] = list(selection)
            host = QWidget(self)
            box = QVBoxLayout(host)
            box.setContentsMargins(0, 0, 0, 0)
            box.setSpacing(2)
            self.multi_checks[key] = {}
            self.multi_unit_combos[key] = {}
            for opt in list(options) + [o for o in selection if o not in options]:
                opt = str(opt)
                line = QWidget(host)
                h = QHBoxLayout(line)
                h.setContentsMargins(0, 0, 0, 0)
                h.setSpacing(6)
                check = QCheckBox(opt, line)
                check.setChecked(opt in selection)
                check.toggled.connect(
                    lambda checked, k=key, o=opt: self._on_multi_toggled(k, o, checked))
                self.multi_checks[key][opt] = check
                h.addWidget(check, 1)
                units = self.node.multi_choice_unit_options(key, opt)
                if len(units) > 1:
                    unit_combo = QComboBox(line)
                    for unit in units:
                        unit_combo.addItem(unit)
                    unit_combo.setCurrentText(self.node.multi_choice_unit(key, opt))
                    unit_combo.setEnabled(opt in selection)
                    unit_combo.setToolTip("Unité de cette grandeur sur le cadran")
                    self.multi_unit_combos[key][opt] = unit_combo
                    h.addWidget(unit_combo, 0)
                box.addWidget(line)
            rows.append((key, label, host))

        order = {k: i for i, k in enumerate(getattr(self.node, "FORM_ORDER", None) or [])}
        rows.sort(key=lambda ligne: order.get(ligne[0], len(order)))       # tri stable
        for _key, label, widget in rows:
            form.addRow(label, widget)

        sep_display = QLabel("Affichage du nœud", config_tab)
        sep_display.setStyleSheet("font-weight: bold;")
        form.addRow(sep_display)
        self._display_name_edit = QLineEdit(str(self.node.get_custom_display_name() or ""), self)
        self._display_name_edit.setPlaceholderText(str(getattr(self.node, "op_title", "") or ""))
        form.addRow("Nom du nœud", self._display_name_edit)
        self._show_name_checkbox = QCheckBox("Afficher le nom de l'équipement en bas du nœud", self)
        self._show_name_checkbox.setChecked(bool(self.node.is_equipment_name_visible()))
        form.addRow("Affichage du nom", self._show_name_checkbox)

        # Champs CONDITIONNELS : n'afficher que le champ pertinent selon une CHOICE
        # (ex. Heater_Cooler : 'Temp. cible' vs 'Puissance imposee') et VERROUILLER
        # un champ dont la consigne est deja fournie par une liaison de SIGNAL.
        self._field_visibility = dict(getattr(self.node, "FIELD_VISIBILITY", {}) or {})
        self._choice_visibility = dict(getattr(self.node, "CHOICE_VISIBILITY", {}) or {})
        self._field_signal_attr = dict(getattr(self.node, "FIELD_SIGNAL_ATTR", {}) or {})
        self._choice_options_by_choice = dict(getattr(self.node, "CHOICE_OPTIONS_BY_CHOICE", {}) or {})
        self._choice_defaults = {
            key: default for key, _, _, default in getattr(self.node, "CHOICES", [])
        }
        for target_key, rule in self._choice_options_by_choice.items():
            driver_key = rule[0] if isinstance(rule, (list, tuple)) and rule else None
            if driver_key in self.combos:
                self.combos[driver_key].currentTextChanged.connect(self._apply_conditional_choice_options)
        self._apply_conditional_choice_options()

        def _rule_driver_keys(rule):
            if not rule:
                return []
            if isinstance(rule, list):
                keys = []
                for item in rule:
                    if isinstance(item, (list, tuple)) and item:
                        keys.append(item[0])
                return keys
            if isinstance(rule, (list, tuple)) and rule:
                return [rule[0]]
            return []

        visibility_drivers = set()
        for rule in self._field_visibility.values():
            visibility_drivers.update(_rule_driver_keys(rule))
        for rule in self._choice_visibility.values():
            visibility_drivers.update(_rule_driver_keys(rule))
        for choice_key in visibility_drivers:
            if choice_key in self.combos:
                self.combos[choice_key].currentTextChanged.connect(self._apply_conditional_fields)
        self._apply_conditional_fields()

        if hasattr(self.node, "get_config_preview_text"):
            preview_title = QLabel(getattr(self.node, "PREVIEW_TITLE", "Aperçu des rendements"), config_tab)
            preview_title.setStyleSheet("font-weight: bold;")
            form.addRow(preview_title)
            self._config_preview_view = QTextEdit(config_tab)
            self._config_preview_view.setReadOnly(True)
            self._config_preview_view.setLineWrapMode(QTextEdit.NoWrap)
            self._config_preview_view.setMinimumHeight(210)
            form.addRow(self._config_preview_view)

            if hasattr(self.node, "get_config_preview_plot_data"):
                self._config_curve_view = ConfigCurvePreviewWidget(config_tab)
                form.addRow(self._config_curve_view)

            for edit in self.edits.values():
                edit.textChanged.connect(self._sync_config_preview)
            for combo in self.combos.values():
                combo.currentIndexChanged.connect(self._sync_config_preview)

        scroll_host.setLayout(form)
        scroll.setWidget(scroll_host)
        config_layout.addWidget(scroll)

        tabs.addTab(results_tab, "Résultats")
        tabs.addTab(config_tab, "Configuration")
        tabs.setCurrentIndex(0)

        buttons = QDialogButtonBox(
            QDialogButtonBox.Ok | QDialogButtonBox.Cancel | QDialogButtonBox.Apply,
            parent=self,
        )
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)
        buttons.button(QDialogButtonBox.Apply).clicked.connect(self.apply_values)
        root_layout.addWidget(buttons)

        self.refresh_results()
        self._sync_config_preview()
        # Les modèles dynamiques peuvent évoluer pendant que la boîte modale
        # reste ouverte. Cette horloge ne recalcule rien : elle recopie
        # uniquement les dernières valeurs publiées par le nœud.
        self._result_timer = QTimer(self)
        self._result_timer.setInterval(250)
        self._result_timer.timeout.connect(self._sync_result_labels)
        self._result_timer.start()

    def _incoming_signal_attrs(self):
        """Ensemble des attributs de modele du noeud alimentes par une liaison de
        signal entrante (consigne fournie de l'exterieur -> champ a verrouiller)."""
        attrs = set()
        try:
            scene = getattr(self.node, "scene", None)
            from PyqtSimulator.nodes.signal_bus import resolve_signal_target
            for link in getattr(scene, "_signal_links", []) or []:
                tgt = link.get("tgt")
                if tgt is not self.node:
                    try:
                        if int(tgt) != int(getattr(self.node, "id", -1)):
                            continue
                    except Exception:
                        continue
                raw_attr = link.get("tgt_attr")
                if raw_attr is None:
                    continue
                attrs.add(raw_attr)
                resolved_attr, _ = resolve_signal_target(self.node, raw_attr)
                attrs.add(resolved_attr)
        except Exception:
            pass
        return attrs

    def _set_row_visible(self, widget, visible):
        widget.setVisible(visible)
        label = self._form.labelForField(widget) if self._form is not None else None
        if label is not None:
            label.setVisible(visible)

    @staticmethod
    def _rule_is_visible(rule, combos):
        """Évalue une règle de visibilité simple ou combinée.

        Formats supportés:
          - ("choice", "Value")
          - [("choice1", "Value1"), ("choice2", "!Value2")]  -> ET logique
        """
        if not rule:
            return True

        rules = rule if isinstance(rule, list) else [rule]
        for item in rules:
            if not isinstance(item, (list, tuple)) or len(item) < 2:
                continue
            choice_key, needed = item[0], item[1]
            combo = combos.get(choice_key)
            if combo is None:
                return False
            current = combo.currentText()
            needed = str(needed)
            if needed.startswith("!"):
                if current == needed[1:]:
                    return False
            elif current != needed:
                return False
        return True

    def _apply_conditional_fields(self, *args):
        """Affiche uniquement le champ correspondant a la CHOICE active, et desactive
        (grise) tout champ dont la consigne arrive deja par une socket de signal OU
        est imposee par le RESEAU (propagation de pression aval)."""
        incoming = self._incoming_signal_attrs()
        try:
            net_locked = set(self.node.network_locked_fields() or ())
        except Exception:
            net_locked = set()
        for key, edit in self.edits.items():
            # 1) visibilite conditionnelle selon une CHOICE
            rule = self._field_visibility.get(key)
            visible = self._rule_is_visible(rule, self.combos)
            self._set_row_visible(edit, visible)

            # 2) verrou si la consigne vient d'un signal entrant OU du reseau aval
            model_attr = self._field_signal_attr.get(key)
            by_signal = bool(model_attr) and (model_attr in incoming)
            by_network = key in net_locked
            locked = by_signal or by_network
            edit.setEnabled(not locked)
            if by_network:
                edit.setToolTip("Pression imposée par le réseau en aval (propagation) "
                                "— non modifiable ici.")
                edit.setPlaceholderText("↦ pression réseau")
                # Grisé LÉGER (lisible) plutôt que l'aspect désactivé brut.
                edit.setStyleSheet("background-color:#f2f2f2; color:#9a9a9a; font-style:italic;")
            elif by_signal:
                edit.setToolTip("Consigne définie par une liaison de signal entrante "
                                "(non modifiable ici).")
                edit.setPlaceholderText("↦ définie par signal")
                edit.setStyleSheet("")
            else:
                # infobulle de base du champ (decimales, FIELD_TIPS)
                edit.setToolTip(edit.property("esm_base_tip") or "")
                # FIELD_PLACEHOLDERS = {cle: texte} : valeur employee quand le champ est vide
                edit.setPlaceholderText(getattr(self.node, "FIELD_PLACEHOLDERS", {}).get(key, ""))
                edit.setStyleSheet("")

        for key, combo in self.combos.items():
            rule = self._choice_visibility.get(key)
            visible = self._rule_is_visible(rule, self.combos)
            self._set_row_visible(combo, visible)

    def _apply_conditional_choice_options(self, *args):
        """Met a jour dynamiquement les options d'une CHOICE en fonction d'une
        autre CHOICE (ex. unité affichée selon grandeur mesurée)."""
        for target_key, rule in self._choice_options_by_choice.items():
            if target_key not in self.combos:
                continue
            if not isinstance(rule, (list, tuple)) or len(rule) < 2:
                continue

            driver_key, mapping = rule[0], rule[1]
            driver_combo = self.combos.get(driver_key)
            target_combo = self.combos.get(target_key)
            if target_combo is None:
                continue
            if driver_key in self._multi_orders:
                # pilote à sélection multiple : c'est son option PRINCIPALE qui décide
                driver_val = self.node.multi_choice_principal(driver_key, self._multi_orders[driver_key])
            elif driver_combo is None:
                continue
            else:
                driver_val = driver_combo.currentText()
            allowed = list((mapping or {}).get(driver_val, []))
            if not allowed:
                continue

            current = target_combo.currentText()
            target_combo.blockSignals(True)
            target_combo.clear()
            for opt in allowed:
                target_combo.addItem(str(opt))

            if current in allowed:
                target_combo.setCurrentText(current)
            else:
                preferred = self.node.get_choice_text(
                    target_key, self._choice_defaults.get(target_key, allowed[0])
                )
                if preferred in allowed:
                    target_combo.setCurrentText(preferred)
                else:
                    target_combo.setCurrentText(allowed[0])
            target_combo.blockSignals(False)

    def _on_multi_toggled(self, key, option, checked):
        """Case cochée : l'option s'ajoute À LA FIN de la sélection ; décochée : elle en sort."""
        order = self._multi_orders.setdefault(key, [])
        if checked and option not in order:
            order.append(option)
        elif not checked and option in order:
            order.remove(option)
        unit_combo = self.multi_unit_combos.get(key, {}).get(option)
        if unit_combo is not None:
            unit_combo.setEnabled(bool(checked))
        self._apply_conditional_choice_options()
        self._sync_config_preview()

    def apply_values(self):
        for key, edit in self.edits.items():
            self.node.set_param_text(key, edit.text())
        for key, combo in self.combos.items():
            self.node.set_choice_text(key, combo.currentText())
        for key, order in self._multi_orders.items():
            self.node.set_multi_choice(key, order, units={
                option: combo.currentText() for option, combo in self.multi_unit_combos.get(key, {}).items()
                if option in order})
            order[:] = self.node.multi_choice(key)      # sélection vide : le nœud est revenu au défaut
            for option, check in self.multi_checks.get(key, {}).items():
                if check.isChecked() != (option in order):
                    check.blockSignals(True)
                    check.setChecked(option in order)
                    check.blockSignals(False)
                    if option in self.multi_unit_combos.get(key, {}):
                        self.multi_unit_combos[key][option].setEnabled(option in order)
        if self._display_name_edit is not None and self._show_name_checkbox is not None:
            self.node.set_node_display_options(
                display_name=self._display_name_edit.text(),
                show_name=self._show_name_checkbox.isChecked(),
            )
        # Persist values immediately, but do not launch the flowsheet while the
        # modal editor is still open. This also prevents several intermediate
        # simulations while the operator edits multiple fields.
        self._pending_recalculation = True
        print(
            "[APPLY] node=%s id=%s pending_recalc=True (dialog still open)"
            % (self.node.__class__.__name__, getattr(self.node, "id", "?"))
        )
        self.node.markDirty(True)
        self.node.markDescendantsDirty(True)
        if getattr(self, "_status_label", None) is not None:
            self._status_label.setText("🟠 Modifications en attente")
            self._status_label.setStyleSheet(
                "color: #c67c00; font-weight: bold;"
            )
        if getattr(self, "_log_label", None) is not None:
            self._log_label.setText(
                "Le calcul sera lancé une seule fois après fermeture."
            )
        self._sync_config_preview()

    def _sync_config_preview(self):
        if self._config_preview_view is None:
            return

        overrides = {}
        for key, edit in self.edits.items():
            overrides[key] = edit.text()
        for key, combo in self.combos.items():
            overrides[key] = combo.currentText()

        try:
            text = self.node.get_config_preview_text(overrides)
        except TypeError:
            text = self.node.get_config_preview_text()
        except Exception:
            text = "-"

        self._config_preview_view.setPlainText(text if text else "-")

        if self._config_curve_view is not None:
            try:
                plot_data = self.node.get_config_preview_plot_data(overrides)
            except TypeError:
                plot_data = self.node.get_config_preview_plot_data()
            except Exception:
                plot_data = None
            self._config_curve_view.set_plot_data(plot_data)

    def refresh_results(self):
        # Re-évalue pour afficher les valeurs à jour dans la modale -- sauf
        # dans une fenêtre sans calcul automatique (dialog_may_eval) : on y
        # affiche les derniers résultats publiés, le calcul est « Simuler ».
        from PyqtSimulator.calc_node_base import dialog_may_eval
        try:
            if dialog_may_eval(self.node):
                self.node.eval()
        except Exception:
            pass
        self._sync_result_labels()

    def _build_network_curve(self, layout, parent):
        """Ajoute (si le modele du noeud le fournit) l'ACCES a la courbe de reseau.
        Par defaut le trace est DESACTIVE (case a cocher) : l'ouverture du dialog
        reste rapide ; le calcul (balayage + recalculs) n'a lieu qu'a l'activation."""
        # `_network_curve_model` : modele reserve au trace, pour un noeud dont
        # `_model` doit rester vide (solveur nodal : la table des courants lit
        # `_model`, elle doit garder les valeurs du solveur).
        model = (getattr(self.node, "_model", None)
                 or getattr(self.node, "_network_curve_model", None))
        if model is None or not hasattr(model, "network_plot_kwargs"):
            return
        self._net_layout = layout
        self._net_parent = parent
        self._net_fig = None
        self._net_checkbox = QCheckBox("Afficher la courbe de réseau (temps réel)", parent)
        self._net_checkbox.setChecked(False)     # opt-in : rapide par defaut
        self._net_checkbox.toggled.connect(self._toggle_network_curve)
        layout.addWidget(self._net_checkbox)

    def _toggle_network_curve(self, on):
        """Active/desactive la courbe de reseau. Le canvas est cree paresseusement
        a la premiere activation (import matplotlib-Qt seulement alors)."""
        if on and self._net_canvas is None:
            try:
                from matplotlib.figure import Figure
                from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
            except Exception:
                return
            self._net_fig = Figure(figsize=(6, 3.4))
            self._net_canvas = FigureCanvas(self._net_fig)
            self._net_canvas.setMinimumHeight(260)
            self._net_layout.addWidget(self._net_canvas)
        if self._net_canvas is not None:
            self._net_canvas.setVisible(bool(on))
            if on:
                self._refresh_network_curve()

    def _refresh_network_curve(self):
        """Recalcule et retrace la courbe de reseau depuis le modele courant du
        noeud (point de fonctionnement en temps reel)."""
        canvas = getattr(self, "_net_canvas", None)
        if canvas is None:
            return
        # `_network_curve_model` : modele reserve au trace, pour un noeud dont
        # `_model` doit rester vide (solveur nodal : la table des courants lit
        # `_model`, elle doit garder les valeurs du solveur).
        model = (getattr(self.node, "_model", None)
                 or getattr(self.node, "_network_curve_model", None))
        if model is None or not hasattr(model, "network_plot_kwargs"):
            return
        try:
            from ThermodynamicCycles.Hydraulic.network_plot import (
                compute_network_curve, render_network_figure,
            )
            data = compute_network_curve(model, **model.network_plot_kwargs())
            self._net_fig.clear()
            render_network_figure(data, fig=self._net_fig)
            canvas.draw_idle()
        except Exception:
            pass

    # ------------------------------------------------------- flux du pincement
    def _build_pinch_streams(self, layout, parent):
        """Table a cocher des flux releves, pour un noeud qui expose
        `pinch_stream_table()` (etude de pincement).

        L'utilisateur DECOCHE ce qu'il n'integre pas -- comme on desactive un
        flux dans ProSim. Le choix est renvoye au noeud, qui le serialise : il
        survit donc a l'enregistrement de la scene.
        """
        if not hasattr(self.node, 'pinch_stream_table'):
            return
        try:
            table = self.node.pinch_stream_table()
        except Exception:
            return
        colonnes = list(table.get('colonnes') or ())
        lignes = list(table.get('lignes') or ())

        titre = QLabel('Flux releves sur la scene', parent)
        titre.setStyleSheet('font-weight: bold;')
        layout.addWidget(titre)
        aide = QLabel('Decocher un flux le retire de l etude.', parent)
        layout.addWidget(aide)

        widget = QTableWidget(len(lignes), len(colonnes), parent)
        widget.setHorizontalHeaderLabels(colonnes)
        widget.verticalHeader().setVisible(False)
        widget.setEditTriggers(QTableWidget.NoEditTriggers)
        for rang, ligne in enumerate(lignes):
            case = QTableWidgetItem()
            case.setFlags(Qt.ItemIsUserCheckable | Qt.ItemIsEnabled)
            case.setCheckState(Qt.Checked if ligne.get('integre') else Qt.Unchecked)
            case.setData(Qt.UserRole, ligne.get('nom'))
            widget.setItem(rang, 0, case)
            valeurs = (ligne.get('nom'), ligne.get('type'),
                       '%.2f' % (ligne.get('Ti') or 0.0),
                       '%.2f' % (ligne.get('To') or 0.0),
                       '%.4f' % (ligne.get('mCp') or 0.0),
                       '%.2f' % (ligne.get('duty') or 0.0),
                       ligne.get('note') or '')
            for colonne, valeur in enumerate(valeurs, start=1):
                if colonne < len(colonnes):
                    widget.setItem(rang, colonne, QTableWidgetItem(str(valeur)))
        widget.resizeColumnsToContents()
        widget.setMinimumHeight(160)
        widget.itemChanged.connect(self._on_pinch_stream_toggled)
        self._pinch_table = widget
        layout.addWidget(widget)

    def _on_pinch_stream_toggled(self, item):
        """Renvoie la selection au noeud et relance son calcul."""
        widget = getattr(self, '_pinch_table', None)
        if widget is None or item.column() != 0:
            return
        exclus = []
        for rang in range(widget.rowCount()):
            case = widget.item(rang, 0)
            if case is not None and case.checkState() != Qt.Checked:
                exclus.append(str(case.data(Qt.UserRole) or ''))
        try:
            self.node.appliquer_selection([n for n in exclus if n])
        except Exception:
            pass

    # ------------------------------------------------------------------ profil
    def _build_profile_curve(self, layout, parent):
        """Case a cocher + canvas (temps reel) pour un PROFIL fourni par le noeud via
        `realtime_profile_data()` (ex. ballon stratifie : T vs strates). Opt-in :
        l'ouverture du dialog reste rapide, le trace n'a lieu qu'a l'activation."""
        if not hasattr(self.node, "realtime_profile_data"):
            return
        self._prof_layout = layout
        self._prof_fig = None
        self._prof_checkbox = QCheckBox(
            getattr(self.node, "PROFILE_LABEL", "Afficher le profil (temps réel)"), parent)
        self._prof_checkbox.setChecked(False)     # opt-in
        self._prof_checkbox.toggled.connect(self._toggle_profile_curve)
        layout.addWidget(self._prof_checkbox)

    def _toggle_profile_curve(self, on):
        """Active/desactive le profil ; canvas cree paresseusement (matplotlib-Qt)."""
        if on and getattr(self, "_prof_canvas", None) is None:
            try:
                from matplotlib.figure import Figure
                from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
            except Exception:
                return
            self._prof_fig = Figure(figsize=(5, 4))
            self._prof_canvas = FigureCanvas(self._prof_fig)
            self._prof_canvas.setMinimumHeight(300)
            self._prof_layout.addWidget(self._prof_canvas)
        if getattr(self, "_prof_canvas", None) is not None:
            self._prof_canvas.setVisible(bool(on))
            if on:
                self._refresh_profile_curve()

    def _refresh_profile_curve(self):
        """Retrace le profil depuis les donnees LUES du modele du noeud (temps reel).
        Aucun calcul thermo ici : le noeud fournit x/y deja calcules par son modele."""
        canvas = getattr(self, "_prof_canvas", None)
        if canvas is None:
            return
        try:
            data = self.node.realtime_profile_data()
        except Exception:
            data = None
        if not data or not data.get("x") or not data.get("y"):
            return
        try:
            self._prof_fig.clear()
            ax = self._prof_fig.add_subplot(111)
            # Courbes de fond optionnelles (ex. cloche de saturation d'un T-s).
            for serie in data.get("series") or ():
                ax.plot(serie["x"], serie["y"], serie.get("style", "-"),
                        color=serie.get("color"), label=serie.get("label"))
            style = "-o" if data.get("marker", True) else "-"
            ax.plot(data["x"], data["y"], style, color=data.get("color", "#d9534f"),
                    label=data.get("label"))
            if data.get("series") or data.get("label"):
                ax.legend(fontsize=8)
            ax.set_xlabel(data.get("xlabel", ""))
            ax.set_ylabel(data.get("ylabel", ""))
            ax.set_title(data.get("title", ""))
            ax.grid(True, alpha=0.3, linestyle="--")
            self._prof_fig.tight_layout()
            canvas.draw_idle()
        except Exception:
            pass

    def _build_energy_curve(self, layout, parent):
        """Case a cocher + canvas (temps reel) pour une SERIE TEMPORELLE fournie par le
        noeud via `realtime_energy_data()` (ex. ballon : energie stockee/destockee vs
        temps). Opt-in : trace uniquement a l'activation."""
        if not hasattr(self.node, "realtime_energy_data"):
            return
        self._egy_layout = layout
        self._egy_fig = None
        self._egy_checkbox = QCheckBox("Afficher l'énergie stockée/déstockée (temps réel)", parent)
        self._egy_checkbox.setChecked(False)      # opt-in
        self._egy_checkbox.toggled.connect(self._toggle_energy_curve)
        layout.addWidget(self._egy_checkbox)

    def _toggle_energy_curve(self, on):
        """Active/desactive la courbe energie ; canvas cree paresseusement."""
        if on and getattr(self, "_egy_canvas", None) is None:
            try:
                from matplotlib.figure import Figure
                from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
            except Exception:
                return
            self._egy_fig = Figure(figsize=(5, 4))
            self._egy_canvas = FigureCanvas(self._egy_fig)
            self._egy_canvas.setMinimumHeight(300)
            self._egy_layout.addWidget(self._egy_canvas)
        if getattr(self, "_egy_canvas", None) is not None:
            self._egy_canvas.setVisible(bool(on))
            if on:
                self._refresh_energy_curve()

    def _refresh_energy_curve(self):
        """Retrace l'energie vs temps depuis l'HISTORIQUE fourni par le noeud (temps
        reel). Aucun calcul ici : le noeud fournit x (temps) / y (energie) accumules."""
        canvas = getattr(self, "_egy_canvas", None)
        if canvas is None:
            return
        try:
            data = self.node.realtime_energy_data()
        except Exception:
            data = None
        if not data or not data.get("x") or not data.get("y"):
            return
        try:
            self._egy_fig.clear()
            ax = self._egy_fig.add_subplot(111)
            ax.plot(data["x"], data["y"], "-", color=data.get("color", "#337ab7"))
            # Repere du point initial (fin du pas initial) si fourni.
            x0 = data.get("x0")
            y0 = data.get("y0")
            if x0 is not None and y0 is not None:
                ax.plot([x0], [y0], "o", color="#d9534f")
                ax.annotate("pas initial", (x0, y0), textcoords="offset points",
                            xytext=(6, 6), fontsize=8, color="#d9534f")
            ax.axhline(0.0, color="#888888", linewidth=0.8)
            ax.set_xlabel(data.get("xlabel", "Temps (s)"))
            ax.set_ylabel(data.get("ylabel", "Énergie (kWh)"))
            ax.set_title(data.get("title", ""))
            ax.grid(True, alpha=0.3, linestyle="--")
            self._egy_fig.tight_layout()
            canvas.draw_idle()
        except Exception:
            pass

    @staticmethod
    def _fmt_port_value(v):
        if v is None:
            return "-"
        if isinstance(v, float):
            av = abs(v)
            if av != 0 and (av < 1e-3 or av >= 1e6):
                return "%.4e" % v
            return "%.4f" % v
        return str(v)

    def _format_fluidport(self, name, port):
        """Table lisible de toutes les grandeurs de sortie d'un FluidPort."""
        g = lambda a: getattr(port, a, None)
        T = g("T")
        rows = [
            ("Fluide", g("fluid")),
            ("Débit F (kg/s)", g("F")),
            ("Pression P (Pa)", g("P")),
            ("Pression P (bar)", (g("P") / 1e5) if isinstance(g("P"), (int, float)) else None),
            ("Température T (K)", T),
            ("Température T (°C)", (T - 273.15) if isinstance(T, (int, float)) else None),
            ("Enthalpie h (J/kg)", g("h")),
            ("Entropie S (J/kg·K)", g("S")),
            ("Titre vapeur Q", g("Q")),
            ("Masse volumique ρ (kg/m³)", g("rho")),
            ("Chaleur massique cp (J/kg·K)", g("cp")),
            ("Conductivité λ (W/m·K)", g("lamda")),
            ("Viscosité μ (Pa·s)", g("mu")),
        ]
        body = "\n".join("  %-28s %s" % (k, self._fmt_port_value(v))
                         for k, v in rows if v is not None)
        return "▸ %s\n%s" % (name, body if body else "  (vide)")

    def _sync_outlet_ports(self):
        """Affiche toutes les grandeurs des FluidPort d'entree et de sortie."""
        view = getattr(self, "_outlet_view", None)
        if view is None:
            return
        from PyqtSimulator.nodes.signal_bus import node_model
        model = node_model(self.node)
        # Detecte tous les ports d'ENTREE et de SORTIE exposes par le modele.
        inlet_blocks = []
        outlet_blocks = []
        if model is not None:
            from ThermodynamicCycles.FluidPort.FluidPort import FluidPort
            for name in ("Inlet", "Inlet_St", "Inlet_S"):
                port = getattr(model, name, None)
                if isinstance(port, FluidPort):
                    inlet_blocks.append(self._format_fluidport(name, port))
            for name in ("Outlet", "Outlet_St", "Outlet_S"):
                port = getattr(model, name, None)
                if isinstance(port, FluidPort):
                    outlet_blocks.append(self._format_fluidport(name, port))

            # Repli : classifier les autres FluidPort exposes par le modele.
            known = {
                "Inlet", "Inlet_St", "Inlet_S",
                "Outlet", "Outlet_St", "Outlet_S",
            }
            for attr, val in vars(model).items():
                if attr in known or not isinstance(val, FluidPort):
                    continue
                low = attr.lower()
                if "in" in low and "out" not in low:
                    inlet_blocks.append(self._format_fluidport(attr, val))
                elif "out" in low:
                    outlet_blocks.append(self._format_fluidport(attr, val))

        chunks = []
        if inlet_blocks:
            chunks.append("=== Entrées ===\n" + "\n\n".join(inlet_blocks))
        if outlet_blocks:
            chunks.append("=== Sorties ===\n" + "\n\n".join(outlet_blocks))

        self._set_text_preserve_scroll(
            view,
            "\n\n".join(chunks) if chunks else "(ce nœud n'expose pas de FluidPort d'entrée/sortie)",
        )

    @staticmethod
    def _set_text_preserve_scroll(view, text):
        """Met a jour un QTextEdit sans casser la position de scroll.

        Utilise par les panneaux rafraichis periodiquement (timer) pour eviter
        l'effet "retour en haut" qui empeche la lecture/roulette."""
        if view is None:
            return
        new_text = text if text else "-"
        try:
            old_text = view.toPlainText()
        except Exception:
            old_text = None

        # Evite un setPlainText inutile a chaque tick (250 ms) si rien n'a change.
        if old_text == new_text:
            return

        vbar = view.verticalScrollBar()
        hbar = view.horizontalScrollBar()
        vval = vbar.value() if vbar is not None else 0
        hval = hbar.value() if hbar is not None else 0
        at_bottom = bool(vbar is not None and vbar.value() >= max(0, vbar.maximum() - 1))

        view.setPlainText(new_text)

        if hbar is not None:
            hbar.setValue(min(hval, hbar.maximum()))
        if vbar is not None:
            if at_bottom:
                vbar.setValue(vbar.maximum())
            else:
                vbar.setValue(min(vval, vbar.maximum()))

    def _sync_result_labels(self):
        for key, lbl in self.result_labels.items():
            lbl.setText(self.node.get_result_text(key))
        self._sync_status()
        self._sync_dataframe()
        self._sync_outlet_ports()
        # Courbe de reseau : recalcul complet ~1x/s UNIQUEMENT si activee (case cochee).
        cb = getattr(self, "_net_checkbox", None)
        if getattr(self, "_net_canvas", None) is not None and cb is not None and cb.isChecked():
            self._net_tick = getattr(self, "_net_tick", 0) + 1
            if self._net_tick % 4 == 0:      # 250 ms * 4 = 1 s
                self._refresh_network_curve()
        # Profil temps reel (ex. ballon stratifie) : leger -> rafraichi a chaque tick.
        pcb = getattr(self, "_prof_checkbox", None)
        if getattr(self, "_prof_canvas", None) is not None and pcb is not None and pcb.isChecked():
            self._refresh_profile_curve()
        # Energie vs temps (serie temporelle) : leger -> rafraichi a chaque tick.
        ecb = getattr(self, "_egy_checkbox", None)
        if getattr(self, "_egy_canvas", None) is not None and ecb is not None and ecb.isChecked():
            self._refresh_energy_curve()

    def _sync_dataframe(self):
        if self._df_view is None:
            return

        df_obj = getattr(self.node, "df", None)
        if df_obj is None:
            content = getattr(self.node, "content", None)
            df_obj = getattr(content, "df", None) if content is not None else None
        if df_obj is None:
            df_obj = self._node_df()

        if df_obj is None:
            # repli : reconstruire depuis les RESULTS (noeud pas encore adapte au .df)
            rows = []
            for key, label in getattr(self.node, "RESULTS", []):
                val = self.node.get_result_text(key)
                if val not in (None, "", "-"):
                    rows.append(f"{label:<34} {val}")
            texte = "\n".join(rows) if rows else "-"
        else:
            texte = self._format_dataframe(df_obj)
        self._set_text_preserve_scroll(self._df_view, texte + self._complement(df_obj))

    def _complement(self, df_obj):
        """Grandeurs calculées que le tableau ne montre pas : résultats du nœud, puis
        attributs numériques de son modèle. Vide si le nœud n'est pas à jour."""
        from PyqtSimulator.nodes.signal_bus import node_signal_labels, node_signals
        if getattr(df_obj, "attrs", {}).get("time_history"):
            return ""
        try:
            if self.node.isDirty() or self.node.isInvalid():
                return ""
            champs = {str(c[0]) for c in list(getattr(self.node, "FIELDS", None) or [])
                      + list(getattr(self.node, "CHOICES", None) or [])}
            vus = {str(i).strip() for i in getattr(df_obj, "index", ())}
            blocs = []
            if df_obj is not None:
                lignes = []
                for key, label in getattr(self.node, "RESULTS", None) or []:
                    val = self.node.get_result_text(key)
                    if val not in (None, "", "-") and str(label).strip() not in vus and key not in vus:
                        lignes.append(f"{label:<34} {val}")
                blocs.append(("Résultats du nœud", lignes))
            montres = vus | {str(r[0]) for r in getattr(self.node, "RESULTS", None) or []}
            libelles, lignes = node_signal_labels(self.node), []
            for key, val in node_signals(self.node).items():
                if key in champs or key in montres or not isinstance(val, (int, float)) \
                        or isinstance(val, bool) or val != val:
                    continue
                nom = str(libelles.get(key, key))
                lignes.append("%-34s %.6g" % (nom if nom == key else "%s [%s]" % (nom, key), val))
            blocs.append(("Autres grandeurs du modèle", lignes))
            return "".join("\n\n=== %s ===\n%s" % (t, "\n".join(l)) for t, l in blocs if l)
        except Exception:
            return ""

    def _node_df(self):
        """Renvoie le DataFrame du noeud (ou celui de son content), sinon None."""
        df_obj = getattr(self.node, "df", None)
        if df_obj is None:
            content = getattr(self.node, "content", None)
            df_obj = getattr(content, "df", None) if content is not None else None
        if df_obj is None:                       # tableau `.df` de la classe de calcul
            from PyqtSimulator.nodes.signal_bus import node_model
            df_obj = getattr(node_model(self.node), "df", None)
            if pd is None or not isinstance(df_obj, pd.DataFrame) or df_obj.empty:
                df_obj = None
        return df_obj

    def _copy_results(self):
        """Copie les resultats affiches dans le presse-papiers."""
        txt = self._df_view.toPlainText() if self._df_view is not None else ""
        if txt and txt != "-":
            QApplication.clipboard().setText(txt)

    def _export_csv(self):
        """Exporte les resultats en CSV (DataFrame -> to_csv, sinon texte tabule)."""
        title = getattr(self.node, "op_title", "resultats").replace(" ", "_")
        path, _ = QFileDialog.getSaveFileName(self, "Exporter les resultats en CSV",
                                              f"{title}.csv", "CSV (*.csv)")
        if not path:
            return
        df_obj = self._node_df()
        try:
            if pd is not None and isinstance(df_obj, pd.DataFrame):
                # index = noms de variables -> on le garde ; entete "variable,valeur"
                if df_obj.attrs.get("time_history"):
                    # historique : une ligne par instant, Timestamp en 1re colonne
                    df_obj.T.to_csv(path, index=False, encoding="utf-8-sig")
                else:
                    out = df_obj.copy()
                    out.index.name = out.index.name or "variable"
                    out.to_csv(path, encoding="utf-8-sig")
            else:
                with open(path, "w", encoding="utf-8-sig") as f:
                    f.write((self._df_view.toPlainText() if self._df_view else "").replace("  ", ";"))
        except Exception:
            pass

    def _format_dataframe(self, df_obj):
        if df_obj is None:
            return "-"

        if pd is not None:
            try:
                if isinstance(df_obj, pd.DataFrame):
                    if df_obj.empty:
                        return "(DataFrame vide)"
                    # Historique d'une simulation temporelle (une colonne par
                    # instant) : une LIGNE par instant, colonne Timestamp en tete.
                    if df_obj.attrs.get("time_history"):
                        return df_obj.T.to_string(index=False)
                    # Les modeles ESM produisent un df d'UNE colonne dont l'INDEX porte
                    # le nom des variables -> afficher "nom_variable : valeur" (aligne).
                    if df_obj.shape[1] == 1:
                        col = df_obj.columns[0]
                        w = max((len(str(i)) for i in df_obj.index), default=0)
                        return "\n".join(f"{str(idx):<{w}}  {val}"
                                         for idx, val in df_obj[col].items())
                    return df_obj.to_string()          # multi-colonnes : avec l'index
                if isinstance(df_obj, pd.Series):
                    return df_obj.to_string()
            except Exception:
                pass

        if isinstance(df_obj, dict):
            if pd is not None:
                try:
                    return pd.DataFrame([df_obj]).to_string(index=False)
                except Exception:
                    pass
            return str(df_obj)

        if isinstance(df_obj, (list, tuple)):
            if pd is not None:
                try:
                    return pd.DataFrame(df_obj).to_string(index=False)
                except Exception:
                    pass
            return str(df_obj)

        return str(df_obj)

    def _sync_status(self):
        """Met à jour l'état de simulation (couleur + libellé) et le journal."""
        if getattr(self, "_status_label", None) is None:
            return
        try:
            invalid = bool(self.node.isInvalid())
            dirty = bool(self.node.isDirty())
        except Exception:
            invalid = dirty = False

        if invalid:
            self._status_label.setText("⛔ Erreur de simulation")
            self._status_label.setStyleSheet("color: #c0392b; font-weight: bold;")
            message = ""
            try:
                message = self.node.grNode.toolTip() or ""
            except Exception:
                message = ""
            self._log_label.setText(message or "Erreur non détaillée.")
            self._log_label.setStyleSheet("color: #c0392b;")
        elif dirty:
            self._status_label.setText("🟠 À recalculer")
            self._status_label.setStyleSheet("color: #c67c00; font-weight: bold;")
            self._log_label.setText("")
        else:
            self._status_label.setText("🟢 Valide")
            self._status_label.setStyleSheet("color: #2e7d32; font-weight: bold;")
            self._log_label.setText("")

    def _on_accept(self):
        self.apply_values()
        self.accept()

    def done(self, result):
        """Close first, then schedule at most one recalculation."""
        pending = self._pending_recalculation
        self._pending_recalculation = False
        super().done(result)
        if pending:
            print(
                "[APPLY] node=%s id=%s dialog_closed result=%s -> trigger onInputChanged"
                % (self.node.__class__.__name__, getattr(self.node, "id", "?"), result)
            )
            QTimer.singleShot(0, self.node.onInputChanged)
        else:
            print(
                "[APPLY] node=%s id=%s dialog_closed result=%s -> no recalculation"
                % (self.node.__class__.__name__, getattr(self.node, "id", "?"), result)
            )


# ---------------------------------------------------------------------------
# Contenu graphique générique piloté par la description du nœud
# ---------------------------------------------------------------------------

def _is_dialog_driven(node):
    """Le nœud édite ses paramètres par double-clic (dialogue), et non via des
    champs inline sur la face du nœud.

    Vrai pour les nœuds à cadran (`COMPACT_UI`) ET pour les nœuds symbol-only
    (forme SVG) — c'est-à-dire, par défaut, TOUS les nœuds. La source de vérité
    des valeurs est alors `_params`/`_choices` (pilotés par `ParamDialog`), pas
    des `QLineEdit` inline masqués.
    """
    if bool(getattr(node, "COMPACT_UI", False)):
        return True
    return bool(getattr(node, "SYMBOL_ONLY_UI", True))


class ParamContent(QDMNodeContentWidget):
    """IHM générique : champs numériques, listes déroulantes, libellés résultat.

    Lit la description (FIELDS/CHOICES/RESULTS) sur le nœud propriétaire.
    """

    def initUI(self):
        self.edits = {}
        self.combos = {}
        self.result_labels = {}
        self._compact_icon_label = None
        self._compact_icon_size = 72

        self.layout = QVBoxLayout()

        def _sync_symbol_geometry_from_compact_pixmap(pixmap):
            """Construit une shape de survol/selection depuis l'alpha de l'icone compacte.

            La path est exprimee en coordonnees locales du node pour que le hover
            suive le contenu du symbole (meme logique que Heater_Cooler), pas la carte.
            """
            if pixmap is None or pixmap.isNull() or self._compact_icon_label is None:
                return
            # Important: cette logique est reservee aux vrais noeuds COMPACT_UI
            # (capteurs/afficheurs). Ne pas l'appliquer aux noeuds symbol-only
            # classiques sinon on decale la reference sockets/icone.
            if not bool(getattr(self.node, "COMPACT_UI", False)):
                return

            img = pixmap.toImage().convertToFormat(QImage.Format_ARGB32)
            if img.isNull() or img.width() <= 0 or img.height() <= 0:
                return

            icon_geo = self._compact_icon_label.geometry()
            if not icon_geo.isValid() or icon_geo.width() <= 0 or icon_geo.height() <= 0:
                return

            off_x = float(icon_geo.x()) + max(0.0, (float(icon_geo.width()) - float(img.width())) * 0.5)
            off_y = float(icon_geo.y()) + max(0.0, (float(icon_geo.height()) - float(img.height())) * 0.5)

            path = QPainterPath()
            for yy in range(img.height()):
                run_start = -1
                for xx in range(img.width()):
                    alpha = QColor.fromRgba(img.pixel(xx, yy)).alpha()
                    if alpha > 32 and run_start < 0:
                        run_start = xx
                    elif alpha <= 10 and run_start >= 0:
                        path.addRect(off_x + float(run_start), off_y + float(yy), float(xx - run_start), 1.0)
                        run_start = -1
                if run_start >= 0:
                    path.addRect(off_x + float(run_start), off_y + float(yy), float(img.width() - run_start), 1.0)

            path = path.simplified()
            if path.isEmpty():
                return

            self.node._compact_symbol_shape_path = path
            self.node._compact_symbol_bounds = path.boundingRect()
            self.node._node_symbol_shape_path = path
            self.node._node_symbol_bounds = path.boundingRect()
            self.node._node_symbol_draw_rect = QRectF(off_x, off_y, float(img.width()), float(img.height()))
            self.node._node_symbol_pixmap = pixmap

        if _is_dialog_driven(self.node):
            # marge haute : evite que l'afficheur (au-dessus de l'icone) soit rogne
            # par le bord superieur du noeud.
            self.layout.setContentsMargins(0, 8, 0, 0)
            self.layout.setSpacing(0)
            # Pas de « carte » : fond du contenu transparent, comme les autres
            # nœuds symbol-only. Seuls le cadran d'affichage (qui porte son propre
            # style) et le symbole SVG restent visibles.
            self.setAttribute(Qt.WA_TranslucentBackground, True)
            self.setStyleSheet("background: transparent;")
            # Affichage schématique configurable : certains instruments placent
            # leur cadran au-dessus du symbole P&ID.
            compact_results = list(getattr(self.node, "RESULTS", []))
            show_results = getattr(self.node, "COMPACT_SHOW_RESULTS", False)
            max_results = int(getattr(self.node, "COMPACT_RESULT_COUNT", 0))
            results_above = getattr(self.node, "COMPACT_RESULTS_ABOVE_ICON", False)
            results_icon_gap = int(getattr(self.node, "COMPACT_RESULTS_ICON_GAP", 0))

            def add_compact_results():
                if not show_results or max_results <= 0:
                    return
                show_labels = getattr(self.node, "COMPACT_SHOW_RESULT_LABELS", True)
                style = getattr(self.node, "COMPACT_RESULT_STYLE", "")
                for key, label in compact_results[:max_results]:
                    if show_labels:
                        title = QLabel(_compact_label(label), self)
                        title.setAlignment(Qt.AlignCenter)
                        title.installEventFilter(self)
                        self.layout.addWidget(title)
                    value_lbl = QLabel("-", self)
                    value_lbl.setObjectName("compact_result_" + key)
                    value_lbl.setAlignment(Qt.AlignCenter)
                    if style:
                        value_lbl.setStyleSheet(style)
                    value_lbl.installEventFilter(self)
                    self.result_labels[key] = value_lbl
                    # l'afficheur s'ajuste au contenu (longueur du chiffre) et se
                    # centre horizontalement au-dessus de l'icone (au lieu de s'etirer).
                    self.layout.addWidget(value_lbl, 0, Qt.AlignHCenter)
                    value_lbl.raise_()   # afficheur sur le calque superieur (non masque)

            if results_above:
                add_compact_results()
                if results_icon_gap:
                    self.layout.addSpacing(results_icon_gap)

            icon_lbl = RotatingIconLabel(self.node, self)
            icon_lbl.setObjectName("compact_node_icon")
            icon_lbl.setAlignment(Qt.AlignCenter)
            icon_size = int(getattr(self.node, "COMPACT_ICON_SIZE", 64))
            icon_lbl.setFixedSize(icon_size, icon_size)
            self._compact_icon_label = icon_lbl
            self._compact_icon_size = icon_size
            if getattr(self.node, "COMPACT_LABEL_ON_ICON", False):
                pix = _build_compact_icon_with_label(self.node, size=icon_size)
                icon_lbl.setPixmap(pix)
                _sync_symbol_geometry_from_compact_pixmap(pix)
            else:
                icon_path = _resolve_node_icon_path(self.node)
                if icon_path:
                    pix = QIcon(icon_path).pixmap(icon_size, icon_size)
                    if not pix.isNull():
                        pix = _tint_pixmap_for_light_scene(pix)
                        icon_lbl.setPixmap(pix)
                        _sync_symbol_geometry_from_compact_pixmap(pix)
            self.layout.addWidget(icon_lbl)
            icon_lbl.installEventFilter(self)

            # Afficheurs places AU-DESSUS de l'icone : les remonter au premier plan
            # APRES l'ajout de l'icone, sinon celle-ci masque le bas de l'etiquette.
            if results_above:
                for _lbl in self.result_labels.values():
                    _lbl.raise_()

            if getattr(self.node, "COMPACT_SHOW_HINT", True):
                hint = QLabel("Double-clic: config", self)
                hint.setObjectName("compact_config_hint")
                hint.setAlignment(Qt.AlignCenter)
                self.layout.addWidget(hint)
                hint.installEventFilter(self)

            if not results_above:
                add_compact_results()

            self.setLayout(self.layout)
            compact_alignment = getattr(self.node, "COMPACT_LAYOUT_ALIGNMENT", Qt.AlignCenter)
            self.layout.setAlignment(compact_alignment)
            self.layout.setObjectName(self.node.content_label_objname)
            self.installEventFilter(self)
            return

        for key, label, default in getattr(self.node, "FIELDS", []):
            self.layout.addWidget(QLabel(label, self))
            edit = QLineEdit(str(default), self)
            self.edits[key] = edit
            self.layout.addWidget(edit)

        for key, label, options, default in getattr(self.node, "CHOICES", []):
            self.layout.addWidget(QLabel(label, self))
            combo = QComboBox(self)
            for opt in options:
                combo.addItem(str(opt))
            combo.setCurrentText(str(default))
            self.combos[key] = combo
            self.layout.addWidget(combo)

        for key, label in getattr(self.node, "RESULTS", []):
            self.layout.addWidget(QLabel(label, self))
            value_lbl = QLabel("", self)
            self.result_labels[key] = value_lbl
            self.layout.addWidget(value_lbl)

        self.setLayout(self.layout)
        self.layout.setAlignment(Qt.AlignRight)
        self.layout.setObjectName(self.node.content_label_objname)

    def refreshCompactIcon(self):
        if not getattr(self.node, "COMPACT_UI", False):
            return
        if self._compact_icon_label is None:
            return

        icon_size = int(getattr(self.node, "COMPACT_ICON_SIZE", self._compact_icon_size))
        self._compact_icon_size = icon_size
        self._compact_icon_label.setFixedSize(icon_size, icon_size)

        if getattr(self.node, "COMPACT_LABEL_ON_ICON", False):
            pix = _build_compact_icon_with_label(self.node, size=icon_size)
            self._compact_icon_label.setPixmap(pix)
        else:
            icon_path = _resolve_node_icon_path(self.node)
            if icon_path:
                pix = QIcon(icon_path).pixmap(icon_size, icon_size)
                if not pix.isNull():
                    pix = _tint_pixmap_for_light_scene(pix)
                    self._compact_icon_label.setPixmap(pix)

        pix = self._compact_icon_label.pixmap()
        if bool(getattr(self.node, "COMPACT_UI", False)) and pix is not None and not pix.isNull():
            img = pix.toImage().convertToFormat(QImage.Format_ARGB32)
            if not img.isNull() and img.width() > 0 and img.height() > 0:
                icon_geo = self._compact_icon_label.geometry()
                if icon_geo.isValid() and icon_geo.width() > 0 and icon_geo.height() > 0:
                    off_x = float(icon_geo.x()) + max(0.0, (float(icon_geo.width()) - float(img.width())) * 0.5)
                    off_y = float(icon_geo.y()) + max(0.0, (float(icon_geo.height()) - float(img.height())) * 0.5)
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
                    if not path.isEmpty():
                        self.node._compact_symbol_shape_path = path
                        self.node._compact_symbol_bounds = path.boundingRect()
                        self.node._node_symbol_shape_path = path
                        self.node._node_symbol_bounds = path.boundingRect()
                        self.node._node_symbol_draw_rect = QRectF(off_x, off_y, float(img.width()), float(img.height()))
                        self.node._node_symbol_pixmap = pix

    def serialize(self):
        if _is_dialog_driven(self.node):
            return self.node.serialize_param_state()

        data = OrderedDict()
        for key, edit in self.edits.items():
            data[key] = edit.text()
        for key, combo in self.combos.items():
            data["choice_" + key] = combo.currentText()
        return data

    def deserialize(self, data, hashmap={}, restore_id=True):
        try:
            if _is_dialog_driven(self.node):
                self.node.deserialize_param_state(data)
                return True

            for key, edit in self.edits.items():
                if key in data:
                    edit.setText(data[key])
            for key, combo in self.combos.items():
                if "choice_" + key in data:
                    combo.setCurrentText(data["choice_" + key])
            return True
        except Exception as e:
            dumpException(e)
            return False

    def mouseDoubleClickEvent(self, event):
        if _is_dialog_driven(self.node):
            self.node.openParametersDialog()
            event.accept()
            return
        super().mouseDoubleClickEvent(event)

    def eventFilter(self, watched, event):
        if _is_dialog_driven(self.node) and event.type() == QEvent.MouseButtonDblClick:
            self.node.openParametersDialog()
            return True
        return super().eventFilter(watched, event)


# ---------------------------------------------------------------------------
# Nœud de base unique : `CalcNode` (défini dans calc_node_base). Il est réexporté
# ici — via l'import en tête de module — pour que chaque fichier de nœud tire sa
# classe de base ET ses helpers de ports depuis un seul module. Il n'existe donc
# qu'UN SEUL type de nœud dans PyqtSimulator ; tout changement de logique commune
# se fait dans `CalcNode` et se propage à l'ensemble des nœuds.
# ---------------------------------------------------------------------------
