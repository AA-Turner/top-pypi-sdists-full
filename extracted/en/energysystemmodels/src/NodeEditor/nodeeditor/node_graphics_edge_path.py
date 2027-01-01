import math
from PyQt5.QtCore import QPointF
from PyQt5.QtGui import QPainterPath
from NodeEditor.nodeeditor.orthogonal_route import outward, shifted_route, simple_route


EDGE_CP_ROUNDNESS = 100     #: Bezier controll point distance on the line


class GraphicsEdgePathBase:
    """Base Class for calculating the graphics path to draw for an graphics Edge"""

    def __init__(self, owner: 'QDMGraphicsEdge'):
        # keep the reference to owner GraphicsEdge class
        self.owner = owner

    def calcPath(self):
        """Calculate the Direct line connection

        :returns: ``QPainterPath`` of the graphics path to draw
        :rtype: ``QPainterPath`` or ``None``
        """
        return None


class GraphicsEdgePathDirect(GraphicsEdgePathBase):
    """Direct line connection Graphics Edge"""
    def calcPath(self) -> QPainterPath:
        """Calculate the Direct line connection

        :returns: ``QPainterPath`` of the direct line
        :rtype: ``QPainterPath``
        """
        path = QPainterPath(QPointF(self.owner.posSource[0], self.owner.posSource[1]))
        path.lineTo(self.owner.posDestination[0], self.owner.posDestination[1])
        return path


class GraphicsEdgePathOrthogonal(GraphicsEdgePathBase):
    """Orthogonal (Manhattan) edge with 90-degree segments only.

    La liaison sort de chaque symbole par le cote de sa prise (voir
    `orthogonal_route`) ; le coude unique ne sert plus qu'a une liaison en
    cours de trace, dont une extremite est la souris."""
    @staticmethod
    def symbol_rect(socket):
        """Dessin visible du symbole, en coordonnees de scene (x, y, l, h)."""
        node = socket.node
        gr = node.grNode
        lire = getattr(gr, "_symbol_drawn_bounds", None)
        rect = None
        if callable(lire):
            try:
                rect = lire()
            except Exception:
                rect = None
        if rect is None or rect.isEmpty():
            rect = gr.boundingRect()
        return (rect.x() + gr.x(), rect.y() + gr.y(), rect.width(), rect.height())

    def _symbol_route(self, s, d):
        edge = self.owner.edge
        a, b = getattr(edge, "start_socket", None), getattr(edge, "end_socket", None)
        if a is None or b is None or getattr(a.node, "grNode", None) is None:
            return None
        points = shifted_route(getattr(edge, "route", None), s, d)
        if points is None:
            ra, rb = self.symbol_rect(a), self.symbol_rect(b)
            points = simple_route(s, outward(s, ra, a.is_output), d,
                                  outward(d, rb, b.is_output), ra, rb)
        return points

    def calcPath(self) -> QPainterPath:
        s = self.owner.posSource
        d = self.owner.posDestination

        sx, sy = float(s[0]), float(s[1])
        dx, dy = float(d[0]), float(d[1])

        path = QPainterPath(QPointF(sx, sy))

        fraction = getattr(self.owner.edge, "route_fraction", None)
        couloir = fraction is not None and 0.0 < fraction < 1.0
        if getattr(self.owner.edge, "route", None) or not couloir:
            points = self._symbol_route((sx, sy), (dx, dy))
            if points is not None:
                for x, y in points[1:]:
                    path.lineTo(x, y)
                return path

        # Aligned sockets: keep a single orthogonal segment.
        if abs(sx - dx) < 1e-6 or abs(sy - dy) < 1e-6:
            path.lineTo(dx, dy)
            return path

        # Couloir pose par « Arranger » : horizontale, verticale dans le
        # couloir, horizontale. Chaque liaison d'un faisceau a le sien, donc
        # leurs verticales ne se superposent pas.
        if couloir:
            xc = sx + fraction * (dx - sx)
            path.lineTo(xc, sy)
            path.lineTo(xc, dy)
            path.lineTo(dx, dy)
            return path

        start_socket = getattr(self.owner.edge, "start_socket", None)
        prefer_horizontal = bool(getattr(start_socket, "is_output", True))

        if prefer_horizontal:
            path.lineTo(dx, sy)
        else:
            path.lineTo(sx, dy)

        path.lineTo(dx, dy)
        return path


class GraphicsEdgePathBezier(GraphicsEdgePathBase):
    """Cubic line connection Graphics Edge"""
    @staticmethod
    def _node_is_transformed(socket):
        node = getattr(socket, "node", None)
        return bool(
            node is not None
            and (
                float(getattr(node, "_rotation", 0.0) or 0.0) % 360.0
                or bool(getattr(node, "_mirror", False))
            )
        )

    @staticmethod
    def _outward_tangent(socket):
        """Return the visual outward direction of a transformed socket.

        Socket ``is_input``/``is_output`` describes process semantics, not the
        side of a rotated or mirrored symbol.  Bézier handles must follow the
        latter or they can loop around the node.
        """
        node = getattr(socket, "node", None)
        gr_node = getattr(node, "grNode", None)
        if node is None or gr_node is None:
            return None
        local = socket.getSocketPosition()
        dx = float(local[0]) - float(gr_node.width) / 2.0
        dy = float(local[1]) - float(gr_node.height) / 2.0
        if abs(dx) < 1e-9 and abs(dy) < 1e-9:
            return (-1.0, 0.0) if socket.is_input else (1.0, 0.0)
        # ISO symbols use orthogonal ports. Snap to the dominant visual axis so
        # the edge leaves the socket cleanly instead of cutting the symbol.
        if abs(dx) >= abs(dy):
            return (1.0 if dx >= 0.0 else -1.0, 0.0)
        return (0.0, 1.0 if dy >= 0.0 else -1.0)

    def calcPath(self) -> QPainterPath:
        """Calculate the cubic Bezier line connection with 2 control points

        :returns: ``QPainterPath`` of the cubic Bezier line
        :rtype: ``QPainterPath``
        """
        s = self.owner.posSource
        d = self.owner.posDestination
        start_socket = getattr(self.owner.edge, "start_socket", None)
        end_socket = getattr(self.owner.edge, "end_socket", None)
        if (
            start_socket is not None
            and end_socket is not None
            and (
                self._node_is_transformed(start_socket)
                or self._node_is_transformed(end_socket)
            )
        ):
            tangent_s = self._outward_tangent(start_socket)
            tangent_d = self._outward_tangent(end_socket)
            if tangent_s is not None and tangent_d is not None:
                distance = math.hypot(d[0] - s[0], d[1] - s[1])
                handle = min(
                    EDGE_CP_ROUNDNESS,
                    max(20.0, distance * 0.35),
                )
                path = QPainterPath(QPointF(s[0], s[1]))
                path.cubicTo(
                    s[0] + tangent_s[0] * handle,
                    s[1] + tangent_s[1] * handle,
                    d[0] + tangent_d[0] * handle,
                    d[1] + tangent_d[1] * handle,
                    d[0],
                    d[1],
                )
                return path

        dist = (d[0] - s[0]) * 0.5

        cpx_s = +dist
        cpx_d = -dist
        cpy_s = 0
        cpy_d = 0

        if self.owner.edge.start_socket is not None:
            ssin = self.owner.edge.start_socket.is_input
            ssout = self.owner.edge.start_socket.is_output

            if (s[0] > d[0] and ssout) or (s[0] < d[0] and ssin):
                cpx_d *= -1
                cpx_s *= -1

                cpy_d = (
                    (s[1] - d[1]) / math.fabs(
                        (s[1] - d[1]) if (s[1] - d[1]) != 0 else 0.00001
                    )
                ) * EDGE_CP_ROUNDNESS
                cpy_s = (
                    (d[1] - s[1]) / math.fabs(
                        (d[1] - s[1]) if (d[1] - s[1]) != 0 else 0.00001
                    )
                ) * EDGE_CP_ROUNDNESS


        path = QPainterPath(QPointF(self.owner.posSource[0], self.owner.posSource[1]))
        path.cubicTo( s[0] + cpx_s, s[1] + cpy_s, d[0] + cpx_d, d[1] + cpy_d, self.owner.posDestination[0], self.owner.posDestination[1])

        return path
