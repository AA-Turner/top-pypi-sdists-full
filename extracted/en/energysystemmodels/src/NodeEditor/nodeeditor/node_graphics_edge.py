# -*- coding: utf-8 -*-
"""
A module containing Graphics representation of Edge
"""
from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import *
import math

from NodeEditor.nodeeditor.node_graphics_edge_path import GraphicsEdgePathBezier, GraphicsEdgePathDirect, GraphicsEdgePathOrthogonal


class QDMGraphicsEdge(QGraphicsPathItem):
    """Base class for Graphics Edge"""
    def __init__(self, edge:'Edge', parent:QWidget=None):
        """
        :param edge: reference to :class:`~nodeeditor.node_edge.Edge`
        :type edge: :class:`~nodeeditor.node_edge.Edge`
        :param parent: parent widget
        :type parent: ``QWidget``

        :Instance attributes:

            - **edge** - reference to :class:`~nodeeditor.node_edge.Edge`
            - **posSource** - ``[x, y]`` source position in the `Scene`
            - **posDestination** - ``[x, y]`` destination position in the `Scene`
        """
        super().__init__(parent)

        self.edge = edge

        # create instance of our path class
        self.pathCalculator = self.determineEdgePathClass()(self)

        # init our flags
        self._last_selected_state = False
        self.hovered = False

        # init our variables
        self.posSource = [0, 0]
        self.posDestination = [200, 100]

        self.initAssets()
        self.initUI()

    def initUI(self):
        """Set up this ``QGraphicsPathItem``"""
        self.setFlag(QGraphicsItem.ItemIsSelectable)
        self.setAcceptHoverEvents(True)
        self.setZValue(-1)

    def initAssets(self):
        """Initialize ``QObjects`` like ``QColor``, ``QPen`` and ``QBrush``"""
        # Liaisons de transport process: noir par défaut (theme clair).
        self._color = self._default_color = QColor("#000000")
        self._color_selected = QColor("#2ECC71")
        self._color_hovered = QColor("#37A6FF")
        self._base_width = float(getattr(self.edge, "line_width", 2.0) or 2.0)
        self._pen = QPen(self._color)
        self._pen_selected = QPen(self._color_selected)
        self._pen_dragging = QPen(self._color)
        self._pen_hovered = QPen(self._color_hovered)
        # Subtle halo to keep edges visible over dark grids and dark nodes.
        self._pen_outline = QPen(QColor(255, 255, 255, 70))
        self._pen_outline_selected = QPen(QColor(255, 255, 255, 100))
        self._pen_dragging.setStyle(Qt.DashLine)
        self._rebuildPens()
        self._pen.setCapStyle(Qt.RoundCap)
        self._pen_selected.setCapStyle(Qt.RoundCap)
        self._pen_dragging.setCapStyle(Qt.RoundCap)
        self._pen_hovered.setCapStyle(Qt.RoundCap)
        self._pen_outline.setCapStyle(Qt.RoundCap)
        self._pen_outline_selected.setCapStyle(Qt.RoundCap)

    def _rebuildPens(self):
        base = max(0.8, float(getattr(self.edge, "line_width", self._base_width) or self._base_width))
        self._base_width = base
        self._pen.setWidthF(base)
        self._pen_selected.setWidthF(base + 0.2)
        self._pen_dragging.setWidthF(base)
        self._pen_hovered.setWidthF(base + 1.2)
        self._pen_outline.setWidthF(base + 1.1)
        self._pen_outline_selected.setWidthF(base + 1.6)

    def createEdgePathCalculator(self):
        """Create instance of :class:`~nodeeditor.node_graphics_edge_path.GraphicsEdgePathBase`"""
        self.pathCalculator = self.determineEdgePathClass()(self)
        return self.pathCalculator

    def determineEdgePathClass(self):
        """Decide which GraphicsEdgePath class should be used to calculate path according to edge.edge_type value"""
        from NodeEditor.nodeeditor.node_edge import EDGE_TYPE_BEZIER, EDGE_TYPE_DIRECT, EDGE_TYPE_ORTHOGONAL
        if self.edge.edge_type == EDGE_TYPE_BEZIER:
            return GraphicsEdgePathBezier
        if self.edge.edge_type == EDGE_TYPE_DIRECT:
            return GraphicsEdgePathDirect
        if self.edge.edge_type == EDGE_TYPE_ORTHOGONAL:
            return GraphicsEdgePathOrthogonal
        else:
            return GraphicsEdgePathBezier

    def makeUnselectable(self):
        """Used for drag edge to disable click detection over this graphics item"""
        self.setFlag(QGraphicsItem.ItemIsSelectable, False)
        self.setAcceptHoverEvents(False)

    def changeColor(self, color):
        """Change color of the edge from string hex value '#00ff00'"""
        # print("^Called change color to:", color.red(), color.green(), color.blue(), "on edge:", self.edge)
        self._color = QColor(color) if type(color) == str else color
        self._pen = QPen(self._color)
        self._pen.setWidthF(self._base_width)
        self._pen.setCapStyle(Qt.RoundCap)

    def applyVisualSettingsFromEdge(self):
        """Applique les reglages visuels persistants portes par l'edge."""
        self._rebuildPens()
        user_color = getattr(self.edge, "user_color", None)
        if user_color:
            self.changeColor(user_color)
        else:
            self.changeColor(self._default_color)
        self.update()

    def setColorFromSockets(self) -> bool:
        """Change color according to connected sockets. Returns ``True`` if color can be determined"""
        socket_type_start = self.edge.start_socket.socket_type
        socket_type_end = self.edge.end_socket.socket_type
        if socket_type_start != socket_type_end: return False
        self.changeColor(self.edge.start_socket.grSocket.getSocketColor(socket_type_start))

    def onSelected(self):
        """Our event handling when the edge was selected"""
        self.edge.scene.grScene.itemSelected.emit()

    def doSelect(self, new_state:bool=True):
        """Safe version of selecting the `Graphics Node`. Takes care about the selection state flag used internally

        :param new_state: ``True`` to select, ``False`` to deselect
        :type new_state: ``bool``
        """
        self.setSelected(new_state)
        self._last_selected_state = new_state
        if new_state: self.onSelected()

    def mouseDoubleClickEvent(self, event):
        """Double-clic: ouvre le menu de configuration de l'edge."""
        try:
            view = self.edge.scene.getView()
            host = getattr(view, "parent", lambda: None)()
            if host is not None and hasattr(host, "openEdgeConfigMenuForEdge"):
                host.openEdgeConfigMenuForEdge(self.edge, event.screenPos())
                event.accept()
                return
        except Exception:
            pass
        super().mouseDoubleClickEvent(event)

    def mouseReleaseEvent(self, event):
        """Overriden Qt's method to handle selecting and deselecting this `Graphics Edge`"""
        super().mouseReleaseEvent(event)
        if self._last_selected_state != self.isSelected():
            self.edge.scene.resetLastSelectedStates()
            self._last_selected_state = self.isSelected()
            self.onSelected()

    def hoverEnterEvent(self, event: 'QGraphicsSceneHoverEvent') -> None:
        """Handle hover effect"""
        self.hovered = True
        self.update()

    def hoverLeaveEvent(self, event: 'QGraphicsSceneHoverEvent') -> None:
        """Handle hover effect"""
        self.hovered = False
        self.update()

    def setSource(self, x:float, y:float):
        """ Set source point

        :param x: x position
        :type x: ``float``
        :param y: y position
        :type y: ``float``
        """
        self.posSource = [x, y]

    def setDestination(self, x:float, y:float):
        """ Set destination point

        :param x: x position
        :type x: ``float``
        :param y: y position
        :type y: ``float``
        """
        self.posDestination = [x, y]

    def boundingRect(self) -> QRectF:
        """Defining Qt' bounding rectangle"""
        return self.shape().boundingRect()

    def shape(self) -> QPainterPath:
        """Returns ``QPainterPath`` representation of this `Edge`

        :return: path representation
        :rtype: ``QPainterPath``
        """
        base_path = self.calcPath()
        stroker = QPainterPathStroker()
        # Zone de capture elargie pour simplifier selection/double-clic.
        hit_width = max(12.0, float(getattr(self.edge, "line_width", self._base_width) or self._base_width) + 10.0)
        stroker.setWidth(hit_width)
        stroker.setCapStyle(Qt.RoundCap)
        stroker.setJoinStyle(Qt.RoundJoin)
        return stroker.createStroke(base_path)

    def paint(self, painter, QStyleOptionGraphicsItem, widget=None):
        """Qt's overriden method to paint this Graphics Edge. Path calculated in :func:`~nodeeditor.node_graphics_edge.QDMGraphicsEdge.calcPath` method"""
        self.setPath(self.calcPath())

        painter.setBrush(Qt.NoBrush)

        # LIGNE DE SIGNAL (P&ID) : trait FIN, couleur distincte (ambre), tirets,
        # trace ANGULAIRE (orthogonal) et non lisse. Pas de halo epais process.
        if self._is_signal_edge():
            sig = QPen(QColor("#2f7fd7"))
            sig.setStyle(Qt.DashLine)
            sig.setWidthF(max(0.8, float(getattr(self.edge, "line_width", self._base_width))))
            sig.setDashPattern([6, 4])
            sig.setCapStyle(Qt.RoundCap)
            sig = self._applyBehaviorToPen(sig)
            painter.setPen(sig)
            painter.drawPath(self.path())
            if self.edge.end_socket is not None and getattr(self.edge, "show_arrow", False):
                self._drawArrowHead(painter, sig)
            return

        # Prise de mesure capteur sur ligne fluide : trait dedie (cyan tirete)
        # pour ne pas confondre avec une liaison de transport process.
        if self._is_sensor_tap_edge():
            tap = QPen(QColor("#3fbec4"))
            tap.setStyle(Qt.DashLine)
            tap.setWidthF(max(0.8, float(getattr(self.edge, "line_width", self._base_width))))
            tap.setDashPattern([2, 3])
            tap = self._applyBehaviorToPen(tap)
            painter.setPen(tap)
            painter.drawPath(self.path())
            if self.edge.end_socket is not None and getattr(self.edge, "show_arrow", False):
                self._drawArrowHead(painter, tap)
            return

        if self.edge.end_socket is None:
            outline_pen = self._pen_outline
            active_pen = self._pen_dragging
        else:
            outline_pen = self._pen_outline_selected if self.isSelected() else self._pen_outline
            active_pen = self._pen if not self.isSelected() else self._pen_selected

        # Draw a soft outline first to guarantee contrast on dark backgrounds.
        painter.setPen(outline_pen)
        painter.drawPath(self.path())

        if self.hovered and self.edge.end_socket is not None:
            painter.setPen(self._pen_hovered)
            painter.drawPath(self.path())

        # Norme P&ID : une liaison reliee a un noeud de SIGNAL (capteur/instrument)
        # se trace en TIRETS (ligne de signal), et non en trait plein (ligne process).
        if self._is_signal_edge():
            active_pen = QPen(active_pen)
            active_pen.setStyle(Qt.DashLine)

        active_pen = self._applyBehaviorToPen(active_pen)

        painter.setPen(active_pen)

        painter.drawPath(self.path())
        if self.edge.end_socket is not None and getattr(self.edge, "show_arrow", False):
            self._drawArrowHead(painter, active_pen)

    def _applyBehaviorToPen(self, base_pen: QPen) -> QPen:
        """Retourne un pen adapte au comportement visuel choisi pour l'edge."""
        pen = QPen(base_pen)
        behavior = getattr(self.edge, "style_behavior", "normal")
        if behavior == "dashed":
            pen.setStyle(Qt.DashLine)
            pen.setDashPattern([8, 5])
        elif behavior == "bold":
            pen.setWidthF(max(4.2, pen.widthF() + 1.2))
        elif behavior == "subtle":
            pen.setWidthF(max(1.8, pen.widthF() - 1.2))
            c = QColor(pen.color())
            c.setAlpha(170)
            pen.setColor(c)
        return pen

    def _drawArrowHead(self, painter, pen: QPen):
        """Dessine une fleche orientee vers la destination de l'edge."""
        path = self.path()
        if path.isEmpty():
            return

        p_end = path.pointAtPercent(1.0)
        p_prev = path.pointAtPercent(0.96)
        dx = p_end.x() - p_prev.x()
        dy = p_end.y() - p_prev.y()
        if abs(dx) < 1e-3 and abs(dy) < 1e-3:
            return

        angle = math.atan2(dy, dx)
        arrow_len = 13.0
        arrow_w = 7.0

        left = QPointF(
            p_end.x() - arrow_len * math.cos(angle) + arrow_w * math.sin(angle),
            p_end.y() - arrow_len * math.sin(angle) - arrow_w * math.cos(angle),
        )
        right = QPointF(
            p_end.x() - arrow_len * math.cos(angle) - arrow_w * math.sin(angle),
            p_end.y() - arrow_len * math.sin(angle) + arrow_w * math.cos(angle),
        )

        painter.save()
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(pen.color()))
        painter.drawPolygon(QPolygonF([p_end, left, right]))
        painter.restore()

    def _is_signal_edge(self):
        """Vrai si l'edge est une LIAISON DE SIGNAL : soit reliee a une socket de
        signal (socket_type 5), soit a un noeud portant SIGNAL_PORT (capteur)."""
        for sock in (getattr(self.edge, "start_socket", None),
                     getattr(self.edge, "end_socket", None)):
            if sock is None:
                continue
            if getattr(sock, "socket_type", None) == 5:      # socket de signal
                return True
            node = getattr(sock, "node", None)
            if node is not None and getattr(node, "SIGNAL_PORT", False):
                return True
        return False

    def _is_sensor_tap_edge(self):
        """Vrai si l'edge est la prise de mesure d'un capteur (entree capteur
        branchee sur la sortie d'un autre noeud), hors liaison signal type 5."""
        if self._is_signal_edge():
            return False

        for sock in (getattr(self.edge, "start_socket", None),
                     getattr(self.edge, "end_socket", None)):
            if sock is None:
                continue
            node = getattr(sock, "node", None)
            if node is None:
                continue
            if getattr(node, "SENSOR_TAP_PORT", False) and getattr(sock, "is_input", False):
                return True
        return False

    def intersectsWith(self, p1:QPointF, p2:QPointF) -> bool:
        """Does this Graphics Edge intersect with line between point A and point B ?

        :param p1: point A
        :type p1: ``QPointF``
        :param p2: point B
        :type p2: ``QPointF``
        :return: ``True`` if this `Graphics Edge` intersects
        :rtype: ``bool``
        """
        cutpath = QPainterPath(p1)
        cutpath.lineTo(p2)
        path = self.calcPath()
        return cutpath.intersects(path)

    def calcPath(self) -> QPainterPath:
        """Will handle drawing QPainterPath from Point A to B. Internally there exist self.pathCalculator which
        is an instance of derived :class:`~nodeeditor.node_graphics_edge_path.GraphicsEdgePathBase` class
        containing the actual `calcPath()` function - computing how the edge should look like.

        :returns: ``QPainterPath`` of the edge connecting `source` and `destination`
        :rtype: ``QPainterPath``
        """
        if self._is_signal_edge():
            return self._calcSignalPath()
        return self.pathCalculator.calcPath()

    def _calcSignalPath(self):
        """Trace ORTHOGONAL (non lisse) pour une ligne de signal : segment droit si
        le capteur est aligne (meme abscisse ou meme ordonnee) avec sa cible, sinon
        deux angles droits (route en Z horizontale). Option par lien
        `edge.signal_route = "vertical"` : route en Z verticale (voir
        :func:`signal_route_points`)."""
        points = signal_route_points(self.posSource, self.posDestination,
                                     getattr(self.edge, "signal_route", None))
        path = QPainterPath(QPointF(*points[0]))
        for x, y in points[1:]:
            path.lineTo(x, y)
        return path


#: Valeurs admises de `Edge.signal_route` (None = trace historique, Z horizontal).
SIGNAL_ROUTES = ("vertical",)


def signal_route_points(source, destination, route=None):
    """Points du trace d'un lien de signal, de `source` a `destination` :

    * aligne (moins de 3 px d'ecart en x ou en y) : segment droit, quelle que soit l'option ;
    * `route` None (defaut, trace historique) : Z horizontal, coude a mi-distance en x ;
    * `route` "vertical" : Z vertical (vertical d'abord), coude a mi-distance en y, pour un
      lien qui longerait sinon une liaison horizontale.
    """
    sx, sy = source[0], source[1]
    dx, dy = destination[0], destination[1]
    if abs(sx - dx) < 3.0 or abs(sy - dy) < 3.0:
        return [(sx, sy), (dx, dy)]             # aligne -> droit
    if route == "vertical":
        my = (sy + dy) / 2.0                    # coude a mi-parcours (angles droits)
        return [(sx, sy), (sx, my), (dx, my), (dx, dy)]
    mx = (sx + dx) / 2.0                        # coude a mi-parcours (angles droits)
    return [(sx, sy), (mx, sy), (mx, dy), (dx, dy)]
