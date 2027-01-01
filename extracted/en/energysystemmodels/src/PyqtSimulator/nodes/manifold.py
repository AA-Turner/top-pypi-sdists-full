# -*- coding: utf-8 -*-
"""Nœud « Distributeur / Collecteur » à N piquages (10/11/2026).

Modèle : `ThermodynamicCycles.Hydraulic.Manifold` — un assemblage de tronçons
de collecteur et de tés (Idel'chik, Diag. 7.4 / 7.18 / 7.20), résolu par le
solveur NODAL. La répartition des débits entre les piquages est un RÉSULTAT :
elle dépend de ce qui est branché sur chaque piquage.

Le nombre de ports suit la saisie : un piquage par abscisse du champ
« Abscisses des piquages ». Les sockets sont placés le long du corps dans
l'ordre des abscisses.

    Distributeur : 1 entrée (raccord principal) -> N sorties (piquages)
    Collecteur   : N entrées (piquages)         -> 1 sortie (raccord principal)

⚠️ CALCULÉ PAR LE SOLVEUR NODAL SEULEMENT. Le moteur historique propage de
l'amont vers l'aval et ne peut pas rendre une répartition qui dépend de
l'aval : le nœud y lève une erreur explicite plutôt que de partager le débit
à parts égales.
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_MANIFOLD
from PyqtSimulator.nodes.esm_node_helpers import CalcNode

from ThermodynamicCycles.Hydraulic import Manifold


KIND_DISTRIBUTOR = "Distributeur"
KIND_COLLECTOR = "Collecteur"

#: demi-hauteur utile du corps (px) sur laquelle se répartissent les piquages
_SPAN = 62.0
#: décalage horizontal des sockets par rapport à l'axe du corps (px)
_DX = 22.0


def _tap_offsets(positions):
    """Ordonnée (px, par rapport au centre) de chaque piquage, dans l'ordre de
    saisie : proportionnelle à l'abscisse, étalée sur la hauteur du corps."""
    n = len(positions)
    if n == 0:
        return []
    lo, hi = min(positions), max(positions)
    if hi == lo:
        return [0.0] * n
    return [-_SPAN + 2.0 * _SPAN * (x - lo) / (hi - lo) for x in positions]


@register_node(OP_NODE_MANIFOLD)
class CalcNode_Manifold(CalcNode):
    icon = "icons/hyd_collecteur.svg"
    op_code = OP_NODE_MANIFOLD
    op_title = "Distributeur / Collecteur"
    content_label_objname = "calc_node_manifold"

    SYMBOL_SIZE = 150
    HAS_SIGNAL_SOCKET = False
    # Topologie par défaut : distributeur à 3 piquages (reconstruite à la
    # saisie, cf. _apply_topology).
    SOCKET_POS_INPUTS = [("center", 50, -_DX, 0)]
    SOCKET_POS_OUTPUTS = [("center", 50, _DX, -_SPAN), ("center", 50, _DX, 0),
                          ("center", 50, _DX, _SPAN)]
    INPUTS = [2]
    OUTPUTS = [1, 1, 1]
    HEIGHT = 520

    CHOICES = [
        ("kind", "Type", [KIND_DISTRIBUTOR, KIND_COLLECTOR], KIND_DISTRIBUTOR),
        ("model", "Modèle", ["Détaillé", "Nœud de pression"], "Détaillé"),
    ]
    FIELDS = [
        ("dmm", "Diamètre intérieur du collecteur (mm)", 200.0),
        ("positions", "Abscisses des piquages (m)", "0.5, 1.0, 1.5"),
        ("dtaps", "Diamètre des piquages (mm, un ou un par piquage)", "80"),
        ("feed", "Abscisse du raccord principal (m)", 0.0),
        ("rough", "Rugosité du collecteur (mm)", 0.046),
        # Modèle « Nœud de pression » : perte d'entrée par piquage, rapportée
        # à la vitesse dans le piquage. 0 = nœud de pression pur.
        ("tapzeta", "Perte d'entrée par piquage ζ (-)", 0.0),
    ]
    FIELD_VISIBILITY = {
        "tapzeta": ("model", "Nœud de pression"),
        "rough": ("model", "Détaillé"),
        "feed": ("model", "Détaillé"),
    }
    RESULTS = [
        ("qtaps", "Débits des piquages (m³/h)"),
        ("qtot", "Débit total (m³/h)"),
        ("ptaps", "Pressions aux piquages (bar)"),
        ("p", "Pression au raccord principal (bar)"),
        # Bilan thermique : dans un distributeur, la température d'un piquage
        # est la température de DÉPART du circuit branché.
        ("ttaps", "Températures aux piquages (°C)"),
        ("t", "Température au raccord principal (°C)"),
        ("vcol", "Vitesse dans le collecteur (m/s)"),
        ("dpcol", "Écart de pression le long du collecteur (Pa)"),
        ("maldis", "Écart de répartition max (% de la moyenne)"),
        ("note", "Limite du modèle"),
    ]

    # ------------------------------------------------------------------
    def initSettings(self):
        super().initSettings()
        self._pos_inputs = None
        self._pos_outputs = None
        self._applied_topology = ("distributor", 3)

    def _fields(self):
        data = {key: self.get_param_text(key, default)
                for key, _label, default in self.FIELDS}
        data["choice_kind"] = self.choice("kind", KIND_DISTRIBUTOR)
        data["choice_model"] = self.choice("model", "Détaillé")
        return data

    def spec(self):
        """Géométrie saisie (lève ValueError si elle est incomplète)."""
        return Manifold.spec_from_fields(self._fields())

    # -- sockets par instance (même mécanisme que la vanne 3 voies) ----------
    def _vertical_scale(self):
        """(demi-étendue, décalage du centre) des piquages, en unités de spec.

        Les décalages de socket sont multipliés par le facteur d'agrandissement
        du symbole (``_offset_factor``) : un étalement fixe de ±62 px devenait
        ±129 px sur un corps dessiné de 144 px, et les piquages sortaient de
        l'icône. L'étalement suit donc la hauteur RÉELLE du corps dessiné, moins
        une marge dans les fonds bombés."""
        try:
            from PyQt5.QtGui import QPainterPath
            shape = getattr(self, "_node_symbol_shape_path", None)
            factor = float(self._offset_factor())
            if isinstance(shape, QPainterPath) and not shape.isEmpty() and factor > 0:
                r = shape.boundingRect()
                margin = r.width() / 4.0
                h = float(getattr(self.grNode, "height", 0.0) or 0.0)
                center = (r.center().y() - h / 2.0) / factor if h else 0.0
                return max(0.0, r.height() / 2.0 - margin) / factor, center
        except Exception:
            pass
        return _SPAN, 0.0

    def _specs(self, specs):
        """Spécifications enregistrées en position RELATIVE (-1 haut, +1 bas) ->
        décalages réels dans le corps dessiné."""
        if specs is None:
            return None
        span, center = self._vertical_scale()
        return [(side, y, dx, center + rel * span) for side, y, dx, rel in specs]

    def getSocketPosition(self, index, position, num_out_of=1):
        cls = self.__class__
        saved = (cls.SOCKET_POS_INPUTS, cls.SOCKET_POS_OUTPUTS)
        try:
            if self._pos_inputs is not None:
                cls.SOCKET_POS_INPUTS = self._specs(self._pos_inputs)
            if self._pos_outputs is not None:
                cls.SOCKET_POS_OUTPUTS = self._specs(self._pos_outputs)
            return super().getSocketPosition(index, position, num_out_of)
        finally:
            cls.SOCKET_POS_INPUTS, cls.SOCKET_POS_OUTPUTS = saved

    def _apply_topology(self, force=False):
        """(Re)construit les sockets selon le type et le nombre de piquages."""
        try:
            spec = self.spec()
        except ValueError:
            return False
        # position RELATIVE le long du corps (-1 = haut, +1 = bas), convertie en
        # pixels à l'affichage d'après le dessin réel (cf. _vertical_scale)
        taps = [("center", 50, _DX if spec.kind == "distributor" else -_DX, dy / _SPAN)
                for dy in _tap_offsets(spec.positions)]
        if spec.positions:
            lo, hi = min(spec.positions), max(spec.positions)
            rel = 0.5 if hi == lo else (spec.feed_position - lo) / (hi - lo)
        else:
            rel = 0.5
        rel = min(1.0, max(0.0, rel))
        main_dy = -1.0 + 2.0 * rel
        if spec.model == "pressure_node":
            main_dy = 0.0
        if spec.kind == "distributor":
            self._pos_inputs = [("center", 50, -_DX, main_dy)]
            self._pos_outputs = taps
            inputs, outputs = [2], [1] * spec.n
        else:
            self._pos_inputs = taps
            self._pos_outputs = [("center", 50, _DX, main_dy)]
            inputs, outputs = [2] * spec.n, [1]

        topology = (spec.kind, spec.n)
        if topology != self._applied_topology or force:
            for s in list(self.inputs) + list(self.outputs):
                try:
                    s.removeAllEdges(silent=True)
                except TypeError:
                    s.removeAllEdges()
            self.initSockets(inputs, outputs, reset=True)
            self.SIGNAL_SOCKET_INDEX = None
            self._applied_topology = topology
        for s in list(self.inputs) + list(self.outputs):
            try:
                s.setSocketPosition()
            except Exception:
                pass
        try:
            self.updateConnectedEdges()
        except Exception:
            pass
        if getattr(self, "grNode", None) is not None:
            self.grNode.update()
        return True

    def set_param_text(self, key, value):
        super().set_param_text(key, value)
        if key in ("positions", "feed") and hasattr(self, "_applied_topology"):
            self._apply_topology()

    def set_choice_text(self, key, value):
        super().set_choice_text(key, value)
        if key in ("kind", "model") and hasattr(self, "_applied_topology"):
            self._apply_topology()

    def deserialize(self, data, hashmap={}, restore_id=True, *args, **kwargs):
        # Les sockets doivent exister AVANT que la scène ne rétablisse les
        # arêtes : la topologie est reconstruite d'après le contenu enregistré.
        try:
            content = data.get("content", {}) if isinstance(data, dict) else {}
            for key, _label, _default in self.FIELDS:
                if key in content:
                    CalcNode.set_param_text(self, key, content[key])
            for key in ("kind", "model"):
                if "choice_" + key in content:
                    CalcNode.set_choice_text(self, key, content["choice_" + key])
            self._apply_topology(force=True)
        except Exception:
            pass
        return super().deserialize(data, hashmap, restore_id, *args, **kwargs)

    # ------------------------------------------------------------------
    def evalImplementation(self):
        """Le moteur historique ne sait pas calculer ce nœud : il le dit."""
        self._apply_topology()
        self.markInvalid(True)
        self.markDescendantsDirty()
        self.grNode.setToolTip(
            "Distributeur / Collecteur : calculé par le solveur nodal "
            "seulement (la répartition dépend de l'aval). « Simuler » le "
            "choisit de lui-même ; s'il a été refusé, « Simuler ▾ > Forcer le "
            "solveur nodal » en donne la raison.")
        self.value = None
        return None
