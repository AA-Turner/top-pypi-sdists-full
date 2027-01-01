# -*- coding: utf-8 -*-
"""Nœud Échangeur au pincement (Pinch_Monophasic_HEX) : pincement imposé -> surface.

Entrée 1 = flux chaud, Entrée 2 = flux froid.
Sortie 1 = flux chaud refroidi, Sortie 2 = flux froid réchauffé."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_PINCH_HEX
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out, fmt
from NodeEditor.nodeeditor.node_socket import LEFT_TOP, LEFT_BOTTOM, RIGHT_TOP, RIGHT_BOTTOM

from ThermodynamicCycles.HEX import TwoStreamPinchConstrainedDesignHEX
from ThermodynamicCycles.Connect import Fluid_connect


@register_node(OP_NODE_PINCH_HEX)
class CalcNode_Pinch_HEX(CalcNode):
    icon = "icons/iso_echangeur_pincement.svg"
    op_code = OP_NODE_PINCH_HEX
    op_title = "Échangeur au pincement"
    content_label_objname = "calc_node_pinch_hex"
    # EXCEPTION a la convention SOCKET_POS_* : cet echangeur contre-courant place
    # ses sockets en DIAGONALE (4 coins, cf. INPUT_POSITIONS/OUTPUT_POSITIONS), donc
    # une entree peut etre a DROITE et une sortie a GAUCHE -> le systeme de specs
    # (entrees=gauche / sorties=droite) ne s'applique pas. Placement gere par
    # getSocketPosition ci-dessous (seul node conservant cette methode).
    INPUTS = [2, 2]
    OUTPUTS = [1, 1]
    HEIGHT = 360
    FIELDS = [
        ("u", "Coeff global U (W/m²K)", 200.0),
        ("pinch", "Pincement ΔTmin (K)", 5.0),
    ]
    CHOICES = [
        ("loc", "Localisation pincement", ["auto", "left", "right"], "auto"),
    ]
    RESULTS = [
        ("a", "Surface A (m²)"),
        ("q", "Puissance (kW)"),
        ("dtlm", "DTLM (K)"),
    ]

    # Position visuelle de chaque socket, par index de routage (= index dans la liste).
    # Flux 1 (chaud) : entrée gauche haute -> sortie droite haute.
    # Flux 2 (froid) : entrée droite basse -> sortie gauche basse.
    INPUT_POSITIONS = (LEFT_TOP, RIGHT_BOTTOM)
    OUTPUT_POSITIONS = (RIGHT_TOP, LEFT_BOTTOM)

    def __init__(self, scene):
        super().__init__(scene)
        self._apply_double_flow_socket_layout()

    def onDeserialized(self, data):
        # Force une géométrie lisible en double-flux, même après chargement d'un ancien schéma.
        self._apply_double_flow_socket_layout()

    def deserialize(self, data, hashmap={}, restore_id=True):
        # Migration: les schémas enregistrés avant le correctif de routage portaient
        # index=0 sur les deux sockets de sortie (idem entrées). Le rattachement des
        # arêtes se fait par index -> les deux sorties retombaient sur outputs[0].
        # On réattribue l'index depuis la position, seule donnée fiable dans ces fichiers.
        self._migrate_duplicate_socket_indexes(data.get("inputs"), self.INPUT_POSITIONS)
        self._migrate_duplicate_socket_indexes(data.get("outputs"), self.OUTPUT_POSITIONS)
        return super().deserialize(data, hashmap, restore_id)

    @staticmethod
    def _migrate_duplicate_socket_indexes(sockets_data, positions):
        # La socket de SIGNAL est serialisee avec les autres : la comparaison
        # brute `len(sockets_data) != len(positions)` faisait donc sortir la
        # migration sans rien faire des qu'elle existait -- et les anciens
        # schemas gardaient leurs deux sorties sur index 0, c'est-a-dire
        # exactement le defaut que cette migration corrige. On ne migre que les
        # sockets MATIERE.
        if not sockets_data:
            return
        matiere = [s for s in sockets_data
                   if s.get("socket_type") != CalcNode.SIGNAL_SOCKET_TYPE]
        if len(matiere) != len(positions):
            return
        sockets_data = matiere
        indexes = [s.get("index") for s in sockets_data]
        if len(set(indexes)) == len(indexes):
            return  # déjà sain, rien à migrer
        for socket_data in sockets_data:
            try:
                socket_data["index"] = positions.index(socket_data.get("position"))
            except ValueError:
                pass

    def getSocketPosition(self, index, position, num_out_of=1):
        # Chaque socket est seul sur son coin (LEFT_TOP / RIGHT_TOP / LEFT_BOTTOM /
        # RIGHT_BOTTOM) : la géométrie ne doit donc pas être décalée par l'index de
        # routage, sinon un socket d'index 1 glisserait d'un `socket_spacing`.
        return super().getSocketPosition(0, position, 1)

    def _apply_double_flow_socket_layout(self):
        if len(self.inputs) < 2 or len(self.outputs) < 2:
            return

        # /!\ `socket.index` est l'index de ROUTAGE : il est renvoyé par
        # `getInputWithSocketIndex()` puis consommé par `getOutputValue(index)`, et
        # sert aussi à rattacher les arêtes à la désérialisation. Il doit donc rester
        # égal à la position du socket dans sa liste. La géométrie est gérée par
        # `position` + `getSocketPosition()` ci-dessus.
        for i, socket in enumerate(self.inputs[:2]):
            socket.position = self.INPUT_POSITIONS[i]
            socket.index = i
            socket.count_on_this_node_side = 1

        for i, socket in enumerate(self.outputs[:2]):
            socket.position = self.OUTPUT_POSITIONS[i]
            socket.index = i
            socket.count_on_this_node_side = 1

        for socket in (self.inputs + self.outputs):
            socket.setSocketPosition()

        self.updateConnectedEdges()

    #: calcul sans mémoire ni lecture d'un autre nœud : épargné à lectures identiques (CalcNode.MEMO_EVAL)
    MEMO_EVAL = True

    def evalOperation(self, input1, input2):
        a = make_fluid_port(input1)
        b = make_fluid_port(input2)
        M = TwoStreamPinchConstrainedDesignHEX()
        Fluid_connect(M.Inlet1, a)
        Fluid_connect(M.Inlet2, b)
        M.U = self.num("u")
        M.pinch = self.num("pinch")
        M.pinch_loc = self.choice("loc", "auto")
        M.calculate()
        # Le modele est CONSERVE sur le noeud : l'etude de pincement releve les
        # flux thermiques de la scene en lisant `_model` de chaque noeud
        # (`PinchAnalysis.stream_inventory`). Un modele jete apres calcul est
        # un flux invisible pour l'integration energetique.
        self._model = M

        self.show_result("a", fmt(M.A, "%.4f"))
        self.show_result("q", fmt(M.Q_flow, "%.3f", 1e-3))
        self.show_result("dtlm", fmt(M.LMTD, "%.2f"))
        self.value = [fluid_out(M.Outlet1), fluid_out(M.Outlet2)]
        return self.value


