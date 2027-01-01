# -*- coding: utf-8 -*-
"""Nœuds du réseau thermique : « Élément thermique » (op 987) et « Limite
thermique » (op 988), reliés par des sockets de CHALEUR (type 7).

Une socket de chaleur porte la température de surface et le flux
(``HeatTransfer.ThermalNetwork.HeatPort``). Elle ne se relie qu'à une autre
socket de chaleur. Les nœuds ainsi reliés forment un **îlot thermique**, résolu
d'un coup par ``ThermalNetwork`` (températures de jonction inconnues, somme des
flux nulle à chaque jonction) : la chaleur n'est jamais « propagée » de nœud en
nœud, car dans une résistance le flux dépend des deux extrémités à la fois.

Tout nœud qui expose une socket de chaleur participe à l'îlot en fournissant
``build_thermal()`` (objets du réseau + un ``HeatPort`` par socket de chaleur,
dans l'ordre de ``heat_sockets(node)``) et ``publish_thermal()``.

Valeurs par défaut des champs : données de scénario, à remplacer.
"""
from PyqtSimulator.calc_conf import (register_node, OP_NODE_THERMAL_ELEMENT,
                                     OP_NODE_THERMAL_BOUNDARY)
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, fmt

from HeatTransfer.ThermalNetwork import (
    Convection, ConductionLayer, CylindricalLayer, FixedHeatFlow, FixedTemperature,
    Heat_connect, NaturalConvectionHorizontalCylinder, Radiation, RadiationExchange, Resistance,
    SurfaceResistance, ThermalNetwork, ThermalNetworkError)

HEAT = 7


# ---------------------------------------------------------------------------
# Îlot thermique
# ---------------------------------------------------------------------------

def heat_sockets(node):
    """Sockets de chaleur d'un nœud, dans un ordre stable (sorties puis entrées)."""
    return [s for s in list(getattr(node, "outputs", []) or []) + list(getattr(node, "inputs", []) or [])
            if getattr(s, "socket_type", None) == HEAT]


def island(start):
    """Nœuds reliés à ``start`` par des liaisons de chaleur, et ces liaisons."""
    nodes, edges, todo = [], [], [start]
    seen_e = set()
    while todo:
        n = todo.pop()
        if n in nodes:
            continue
        nodes.append(n)
        for s in heat_sockets(n):
            for e in list(getattr(s, "edges", []) or []):
                other = e.getOtherSocket(s)
                if other is None or getattr(other, "socket_type", None) != HEAT:
                    continue
                if id(e) not in seen_e:
                    seen_e.add(id(e))
                    edges.append((s, other))
                if other.node not in nodes:
                    todo.append(other.node)
    return nodes, edges


def solve_island(start):
    """Construit et résout l'îlot de ``start`` ; publie les résultats sur chaque
    nœud. En cas d'erreur, tous les nœuds de l'îlot passent en erreur."""
    nodes, edges = island(start)
    ports = {}
    try:
        for n in nodes:
            if not hasattr(n, "build_thermal"):
                raise ThermalNetworkError("« %s » a une socket de chaleur mais ne sait pas "
                                          "construire son modèle thermique." % n.title)
            hp = n.build_thermal()
            socks = heat_sockets(n)
            if len(hp) != len(socks):
                raise ThermalNetworkError("« %s » : %d ports pour %d sockets de chaleur."
                                          % (n.title, len(hp), len(socks)))
            for s, p in zip(socks, hp):
                ports[id(s)] = p
        for s1, s2 in edges:
            Heat_connect(ports[id(s1)], ports[id(s2)])
        net = ThermalNetwork(*ports.values()).solve()
    except Exception as exc:
        for n in nodes:
            n._model = None
            n.markInvalid(True)
            n.grNode.setToolTip("Réseau thermique : %s" % exc)
        raise
    for n in nodes:
        n.publish_thermal(net)
        n.markDirty(False)
        n.markInvalid(False)
        n.grNode.setToolTip("Réseau thermique résolu (%s, %d itération(s), résidu %.2g W)"
                            % (net.status, net.iterations, net.residual_W))
    return net


class HeatPortMixin:
    """Socket de CHALEUR facultative d'un équipement, créée seulement quand le
    choix ``HEAT_PORT_CHOICE = (clé, valeur)`` est sélectionné. Elle est ajoutée
    EN DERNIER (après la socket de signal) : aucun index existant ne bouge, et un
    équipement sans port garde exactement ses sockets. À placer AVANT ``CalcNode``
    dans les classes de base. L'équipement fournit ``build_thermal`` /
    ``publish_thermal`` comme les nœuds thermiques."""
    HEAT_PORT_CHOICE = ("thermal", "Port de chaleur")
    HEAT_SOCKET_POS = ("center", 50, 0, -22)
    HEAT_SOCKET_TIP = "Port de CHALEUR : à relier à un réseau thermique."

    def _heat_port_wanted(self):
        key, value = self.HEAT_PORT_CHOICE
        return self.choice(key, "") == value

    def _heat_socket(self):
        for s in getattr(self, "outputs", []) or []:
            if getattr(s, "socket_type", None) == HEAT:
                return s
        return None

    def _apply_heat_socket(self):
        want = self._heat_port_wanted()
        sock = self._heat_socket()
        if want and sock is None:
            from NodeEditor.nodeeditor.node_socket import RIGHT_CENTER
            sock = self.__class__.Socket_class(
                node=self, index=len(self.outputs), position=RIGHT_CENTER, socket_type=HEAT,
                count_on_this_node_side=len(self.outputs) + 1, is_input=False)
            self.outputs.append(sock)
            try:
                sock.grSocket.setToolTip(self.HEAT_SOCKET_TIP)
            except Exception:
                pass
        elif not want and sock is not None:
            try:
                sock.removeAllEdges(silent=True)
            except TypeError:
                sock.removeAllEdges()
            sock.delete()
            self.outputs.remove(sock)
        for s in self.outputs:
            try:
                s.setSocketPosition()
            except Exception:
                pass

    def getSocketPosition(self, index, position, num_out_of=1):
        sock = self._heat_socket()
        if sock is not None and index == sock.index and position == sock.position:
            cls = self.__class__
            saved = cls.SOCKET_POS_OUTPUTS
            try:
                specs = list(saved or []) + [None] * (index + 1 - len(saved or []))
                specs[index] = self.HEAT_SOCKET_POS
                cls.SOCKET_POS_OUTPUTS = specs
                return super().getSocketPosition(index, position, num_out_of)
            finally:
                cls.SOCKET_POS_OUTPUTS = saved
        return super().getSocketPosition(index, position, num_out_of)

    def set_choice_text(self, key, value):
        super().set_choice_text(key, value)
        if key == self.HEAT_PORT_CHOICE[0] and hasattr(self, "outputs"):
            self._apply_heat_socket()


class _ThermalNode(CalcNode):
    """Nœud autonome dont les seules connexions sont des sockets de chaleur
    (INPUTS / OUTPUTS déclarés sur chaque classe concrète : la classe de base ne
    lit la topologie que sur la classe elle-même)."""
    SIGNAL_SOCKET_POS = ("center", 100, 0, 0)
    # Évalué par « Simuler » comme un terminal (après la chaîne fluide) : le
    # moteur historique ne remonte que depuis les sorties, capteurs et terminaux,
    # et un nœud thermique n'a pas de sortie fluide.
    TERMINAL_EVAL = True

    def evalImplementation(self):
        # Un équipement de l'îlot (tuyau...) porte l'état du fluide : c'est lui
        # qu'on réévalue, il résout l'îlot et met à jour sa sortie fluide.
        nodes, _edges = island(self)
        equipment = [n for n in nodes if not isinstance(n, _ThermalNode)]
        if equipment:
            for n in equipment:
                n.markDirty()
                n.eval()
            if self.isInvalid():
                return None
        else:
            solve_island(self)
        self.value = None
        return None


# ---------------------------------------------------------------------------
# Élément thermique (deux ports)
# ---------------------------------------------------------------------------

_TYPES = ["Couche plane", "Couche cylindrique", "Convection", "Convection naturelle (tube horizontal)",
          "Rayonnement", "Résistance (K/W)", "Résistance surfacique (m².K/W)", "Lame d'air",
          "Rayonnement entre deux surfaces"]
_SHOWN = {   # champ -> types où il apparaît
    "e": ["Couche plane", "Lame d'air"],
    "lam": ["Couche plane", "Couche cylindrique"],
    "mat": ["Couche plane"],
    "area": ["Couche plane", "Convection", "Rayonnement", "Résistance surfacique (m².K/W)",
             "Lame d'air", "Rayonnement entre deux surfaces"],
    "din": ["Couche cylindrique"],
    "dout": ["Couche cylindrique", "Convection naturelle (tube horizontal)"],
    "length": ["Couche cylindrique", "Convection naturelle (tube horizontal)"],
    "h": ["Convection"],
    "eps": ["Rayonnement", "Rayonnement entre deux surfaces"],
    "eps_b": ["Rayonnement entre deux surfaces"],
    "area_b": ["Rayonnement entre deux surfaces"],
    "f12": ["Rayonnement entre deux surfaces"],
    "r": ["Résistance (K/W)"],
    "rs": ["Résistance surfacique (m².K/W)"],
    "rh": ["Convection naturelle (tube horizontal)"],
    "beta": ["Convection naturelle (tube horizontal)"],
    "g": ["Convection naturelle (tube horizontal)"],
}


@register_node(OP_NODE_THERMAL_ELEMENT)
class CalcNode_ThermalElement(_ThermalNode):
    MODEL_DEPENDENCIES = ['HeatTransfer/ThermalNetwork.py']
    icon = "icons/thermal_element.svg"
    op_code = OP_NODE_THERMAL_ELEMENT
    op_title = "Élément thermique"
    content_label_objname = "calc_node_thermal_element"
    INPUTS = []
    OUTPUTS = [HEAT, HEAT]                  # port_a (gauche), port_b (droite)
    SOCKET_POS_OUTPUTS = [("center", 50, -37, 0), ("center", 50, 37, 0)]
    HEIGHT = 520
    CHOICES = [("type", "Type", _TYPES, "Couche plane")]
    FIELDS = [
        ("e", "Épaisseur (mm)", 100.0),
        ("lam", "Conductivité λ (W/m.K ; ignorée si matériau)", 0.04),
        ("mat", "Matériau (CompositeWall, facultatif)", ""),
        ("area", "Aire (m²)", 10.0),
        ("din", "Diamètre intérieur (mm)", 60.3),
        ("dout", "Diamètre extérieur (mm)", 140.3),
        ("length", "Longueur (m)", 10.0),
        ("h", "Coefficient h (W/m².K)", 10.0),
        ("eps", "Émissivité (-)", 0.9),
        ("eps_b", "Émissivité surface b (-)", 0.9),
        ("area_b", "Aire surface b (m²)", 10.0),
        ("f12", "Facteur de forme a → b (-)", 1.0),
        ("r", "Résistance (K/W)", 0.1),
        ("rs", "Résistance surfacique (m².K/W)", 0.13),
        ("rh", "Humidité relative de l'air (%)", 40.0),
        ("beta", "Dilatation β (1/K ; 0 = 1/T film, gaz parfait)", 0.0),
        ("g", "Pesanteur g (m/s² ; 0 = valeur normale)", 0.0),
    ]
    FIELD_VISIBILITY = {k: [("type", "!" + t) for t in _TYPES if t not in shown]
                        for k, shown in _SHOWN.items()}
    RESULTS = [
        ("q", "Flux a → b (W)"),
        ("ta", "T côté a (°C)"),
        ("tb", "T côté b (°C)"),
        ("r", "Résistance (K/W)"),
        ("h", "h calculé (W/m².K)"),
    ]
    SIGNAL_LABELS = {"Q_W": "Flux a → b (W)", "Ta_degC": "T côté a (°C)",
                     "Tb_degC": "T côté b (°C)"}

    def build_thermal(self):
        t = self.choice("type", "Couche plane")
        mm = 1e-3
        if t == "Couche plane":
            mat = str(self.get_param_text("mat", "") or "").strip()
            el = ConductionLayer(self.num("e") * mm, self.num("area"),
                                 conductivity=None if mat else self.num("lam"),
                                 material=mat or None)
        elif t == "Lame d'air":
            el = ConductionLayer(self.num("e") * mm, self.num("area"), material="Air")
        elif t == "Couche cylindrique":
            el = CylindricalLayer(self.num("din") * mm, self.num("dout") * mm, self.num("lam"),
                                  self.num("length"))
        elif t == "Convection":
            el = Convection(self.num("h"), self.num("area"))
        elif t == "Convection naturelle (tube horizontal)":
            beta, g = self.num("beta", 0.0), self.num("g", 0.0)
            el = NaturalConvectionHorizontalCylinder(self.num("dout") * mm, self.num("length"),
                                                     RH=self.num("rh"),
                                                     beta=beta if beta > 0 else None,
                                                     g=g if g > 0 else None)
        elif t == "Rayonnement":
            el = Radiation(self.num("eps"), self.num("area"))
        elif t == "Rayonnement entre deux surfaces":
            el = RadiationExchange(self.num("eps"), self.num("area"), self.num("eps_b"),
                                   self.num("area_b"), self.num("f12"))
        elif t == "Résistance (K/W)":
            el = Resistance(self.num("r"))
        else:
            el = SurfaceResistance(self.num("rs"), self.num("area"))
        self._element = el
        return [el.port_a, el.port_b]

    def publish_thermal(self, net):
        el = self._element
        self._model = el
        self.show_result("q", fmt(el.Q_W, "%.2f"))
        self.show_result("ta", fmt(el.Ta_degC, "%.3f"))
        self.show_result("tb", fmt(el.Tb_degC, "%.3f"))
        self.show_result("r", fmt(el.R_K_W, "%.5g"))
        self.show_result("h", fmt(getattr(el, "h", None), "%.3f")
                         if isinstance(el, NaturalConvectionHorizontalCylinder) else "-")


# ---------------------------------------------------------------------------
# Limite thermique (un port)
# ---------------------------------------------------------------------------

@register_node(OP_NODE_THERMAL_BOUNDARY)
class CalcNode_ThermalBoundary(_ThermalNode):
    MODEL_DEPENDENCIES = ['HeatTransfer/ThermalNetwork.py']
    icon = "icons/thermal_boundary.svg"
    op_code = OP_NODE_THERMAL_BOUNDARY
    op_title = "Limite thermique"
    content_label_objname = "calc_node_thermal_boundary"
    INPUTS = []
    OUTPUTS = [HEAT]
    SOCKET_POS_OUTPUTS = [("center", 50, 37, 0)]
    HEIGHT = 300
    CHOICES = [("kind", "Condition", ["Température imposée", "Flux imposé"],
                "Température imposée")]
    FIELDS = [
        ("t", "Température (°C)", 20.0),
        ("q", "Flux entrant dans le réseau (W)", 100.0),
    ]
    FIELD_VISIBILITY = {"t": ("kind", "Température imposée"), "q": ("kind", "Flux imposé")}
    RESULTS = [("qout", "Flux fourni au réseau (W)"), ("tout", "Température (°C)")]
    SIGNAL_LABELS = {"Q_W": "Flux fourni au réseau (W)", "T_degC": "Température (°C)"}

    def build_thermal(self):
        if self.choice("kind", "Température imposée") == "Flux imposé":
            self._boundary = FixedHeatFlow(self.num("q"))
        else:
            self._boundary = FixedTemperature(self.num("t"))
        return [self._boundary.port]

    def publish_thermal(self, net):
        b = self._boundary
        self._model = b
        self.show_result("qout", fmt(b.Q_W, "%.2f"))
        self.show_result("tout", fmt(b.T_degC, "%.3f"))
