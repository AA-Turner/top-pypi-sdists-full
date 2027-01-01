# -*- coding: utf-8 -*-
"""Nœud Mélangeur (Mixer) : N flux fluides (2 par défaut, jusqu'à 8) -> un flux mélangé.

LE mélangeur de fluides de PyqtSimulator : injection de désurchauffe, port
d'économiseur, aspiration commune... sont ce nœud, renommé dans la scène.

Modèle au choix (02/12/2026, défaut inchangé) : « Historique » =
``Fittings.Mixer`` (P de sortie = entrée a, hypothèse Modelica, sans bilan de
composition) ; « Bilan par constituant » = ``Mixer.Mixer`` (P la plus faible
des entrées ou imposée, composition mélangée constituant par constituant).

Symbole (25/12/2026) : un TRIANGLE isocèle, base verticale du côté des entrées,
pointe sur la sortie (``icons/melangeur_triangle.svg``). Les entrées sont réparties
régulièrement sur la base, symétriques par rapport à l'axe de la pointe : la
k-ième des N entrées est à la fraction (k - 1/2) / N de la base. Jusqu'à 4
entrées le triangle garde sa taille (boîte de 72 px, 14 px entre deux prises à
4 entrées) ; au-delà il grandit de N / 4 pour garder ces 14 px.

Entrées non reliées : à 2 entrées, la seconde peut rester libre (cas historique,
le courant de la première sort tel quel) ; à 3 entrées et plus, toute entrée
affichée doit être reliée, sinon le nœud est invalide (« Connect all inputs ») —
réduire le « Nombre d'entrées » plutôt que de laisser une prise en l'air.

Au-delà de 2 entrées le calcul est celui de ``Mixer.Mixer`` (N courants), avec la
règle de pression du modèle choisi.

« P sortie imposée » (25/12/2026) : le champ agit dans les DEUX modèles. Il était
ignoré sans rien dire en modèle « Historique » ; il y pose désormais la pression
de sortie (débit et enthalpie du mélange inchangés, température relue à cette
pression) : point de pression d'une boucle fermée, collecteur à pression tenue.
Champ vide (défaut) : la règle du modèle, comme avant."""

MODELE_HISTORIQUE = "Historique (P de l'entrée a)"
MODELE_CONSTITUANTS = "Bilan par constituant (P la plus faible)"

#: nombre d'entrées : défaut, et maximum proposé dans la liste
N_ENTREES_DEFAUT = 2
N_ENTREES_MAX = 8
#: hauteur (px, boîte de 72 px) de la base du triangle sur laquelle se répartissent les entrées
_BASE = 56.0
#: abscisses (px depuis l'axe de la boîte de 72 px) de la base et de la pointe du triangle
_DX_BASE, _DX_POINTE = -22.0, 23.0
#: nombre d'entrées jusqu'auquel le triangle garde la taille de la boîte de 72 px
_N_SANS_AGRANDIR = 4


def positions_entrees(n):
    """Positions des `n` entrées sur la base, de haut en bas : la k-ième est à la
    fraction (k - 1/2) / n de la base, donc symétriques par rapport à la pointe."""
    return [("center", 50, _DX_BASE, _BASE * ((k + 0.5) / n - 0.5)) for k in range(n)]


def echelle_symbole(n):
    """Agrandissement du triangle : 1 jusqu'à 4 entrées, n / 4 au-delà (les prises
    restent à 14 px l'une de l'autre)."""
    return max(1.0, n / float(_N_SANS_AGRANDIR))

from PyqtSimulator.calc_conf import register_node, OP_NODE_MIXER
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out
from NodeEditor.nodeeditor.node_socket import LEFT_TOP, LEFT_CENTER, LEFT_BOTTOM

from ThermodynamicCycles.Fittings import Mixer
from ThermodynamicCycles.Mixer import Mixer as MixerN
from ThermodynamicCycles.Connect import Fluid_connect

_COTE_ENTREES = (LEFT_TOP, LEFT_CENTER, LEFT_BOTTOM)


@register_node(OP_NODE_MIXER)
class CalcNode_Mixer(CalcNode):
    HELP_TEXT = (
        "Réunit deux courants : débits additionnés, enthalpie moyenne pondérée par "
        "les débits, sans perte de chaleur. Le même nœud sert pour une injection de "
        "désurchauffe, un port d'économiseur, une aspiration commune, le barbotage "
        "d'une bouteille intermédiaire ou un réchauffeur ouvert : renommez-le selon "
        "son rôle. Symbole : un triangle, les entrées sur la base, la sortie à la "
        "pointe. « Nombre d'entrées » : de 2 (par défaut) à 8 ; à partir de 3, chaque "
        "entrée affichée doit être reliée.")
    __doc__ = HELP_TEXT
    icon = "icons/melangeur_triangle.svg"
    op_code = OP_NODE_MIXER
    op_title = "Mélangeur fluides"
    content_label_objname = "calc_node_mixer"

    # Emplacement des sockets (editable) : ("side", y%, dx_px, dy_px).
    # Entrées sur la base du triangle (recalculées selon leur nombre, cf.
    # getSocketPosition), sortie sur la pointe, au milieu de la hauteur.
    SOCKET_POS_INPUTS = positions_entrees(N_ENTREES_DEFAUT)
    SOCKET_POS_OUTPUTS = [("center", 50, _DX_POINTE, 0)]
    # Prise de signal DANS le triangle mais hors de l'axe de la pointe : sur l'axe, un lien de signal
    # partant vers la droite se confondait avec la conduite de sortie ; au-dessous, il ne coupe pas le
    # piquage du capteur de la sortie, posé au-dessus.
    SIGNAL_SOCKET_POS = ("center", 50, -4, 9)
    INPUTS = [2, 2]
    OUTPUTS = [1]
    HEIGHT = 340
    CHOICES = [
        ("modele", "Modèle", [MODELE_HISTORIQUE, MODELE_CONSTITUANTS], MODELE_HISTORIQUE),
        ("entrees", "Nombre d'entrées", [str(n) for n in range(2, N_ENTREES_MAX + 1)],
         str(N_ENTREES_DEFAUT)),
    ]
    FIELDS = [
        ("pout", "P sortie imposée (bar ; vide = règle du modèle)", ""),
    ]
    RESULTS = [
        ("t", "T° sortie (°C)"),
        ("f", "Débit mélangé (kg/s)"),
        ("h", "Enthalpie sortie (kJ/kg)"),
    ]

    # -- nombre d'entrées ----------------------------------------------------
    # Les prises sont ajoutées ou retirées UNE À UNE, par la fin : initSockets()
    # referait toutes les prises et détacherait les liaisons. (Le relevé de
    # l'application web cherche « initSockets( » pour savoir que les prises
    # dépendent des réglages.)
    def _n_voulu(self):
        try:
            n = int(str(self.choice("entrees", str(N_ENTREES_DEFAUT))).strip())
        except (TypeError, ValueError):
            n = N_ENTREES_DEFAUT
        return min(max(n, N_ENTREES_DEFAUT), N_ENTREES_MAX)

    def _n_affiche(self):
        """Nombre de prises d'entrée du nœud (2 tant qu'elles ne sont pas créées)."""
        return len(getattr(self, "inputs", None) or ()) or N_ENTREES_DEFAUT

    def symbol_side(self):
        """Côté de la boîte du symbole : le triangle grandit au-delà de 4 entrées."""
        return int(round(super().symbol_side() * echelle_symbole(self._n_affiche())))

    def _ajuster_entrees(self):
        if not self.inputs:
            return
        voulu = self._n_voulu()
        while len(self.inputs) < voulu:
            self.inputs.append(self.__class__.Socket_class(
                node=self, index=len(self.inputs), position=self.input_socket_position,
                socket_type=2, multi_edges=self.input_multi_edged,
                count_on_this_node_side=voulu, is_input=True))
        while len(self.inputs) > voulu:
            prise = self.inputs.pop()
            prise.removeAllEdges()
            self.scene.grScene.removeItem(prise.grSocket)
        for prise in self.inputs:
            prise.count_on_this_node_side = voulu
        # triangle à la taille du nombre d'entrées, puis prises et liaisons à leur place
        if getattr(self, "_legacy_compact", False) \
                and getattr(self, "_symbol_side_px", None) != self.symbol_side():
            self._apply_legacy_compact_mode()
        for prise in self.inputs + self.outputs:
            prise.setSocketPosition()
        self.updateConnectedEdges()
        if getattr(self, "grNode", None) is not None:
            self.grNode.update()

    def getSocketPosition(self, index, position, num_out_of=1):
        cls = self.__class__
        garde = cls.SOCKET_POS_INPUTS
        n = max(len(getattr(self, "inputs", None) or ()),
                num_out_of if position in _COTE_ENTREES else 0, N_ENTREES_DEFAUT)
        try:
            cls.SOCKET_POS_INPUTS = positions_entrees(n)
            return super().getSocketPosition(index, position, num_out_of)
        finally:
            cls.SOCKET_POS_INPUTS = garde

    def set_choice_text(self, key, value):
        super().set_choice_text(key, value)
        if key == "entrees":
            self._ajuster_entrees()

    def evalImplementation(self):
        if len(self.inputs) < 3:
            return super().evalImplementation()
        amont = [self.getInputWithSocketIndex(i) for i in range(len(self.inputs))]
        if any(noeud is None for noeud, _ in amont):
            self.markInvalid()
            self.markDescendantsDirty()
            self.grNode.setToolTip("Connect all inputs")
            return None
        self.value = self.evalOperation(*(noeud.eval(i) for noeud, i in amont))
        self.markDirty(False)
        self.markInvalid(False)
        self.grNode.setToolTip("")
        self.markDescendantsDirty()
        self.evalChildren()
        return self.value

    @staticmethod
    def _imposer_pression(M, p_bar):
        """Modèle « Historique » : pose la pression de sortie imposée sur le courant
        mélangé (débit et enthalpie inchangés) et rend sa température (°C) à cette
        pression, ou None si elle n'est pas calculable."""
        if not p_bar > 0:
            raise ValueError("P sortie imposée : une pression positive (bar), ou vide.")
        M.Outlet.P = p_bar * 1e5
        if M.Outlet.h is None or not M.Outlet.F:
            return None
        from ThermodynamicCycles.FluidPort.FluidPort import ThermoPropsSI
        t = ThermoPropsSI('T', 'P', M.Outlet.P, 'H', M.Outlet.h, M.Outlet.fluid) - 273.15
        for attribut in ("T_degC", "To"):            # grandeur émise par signal : même pression
            if hasattr(M, attribut):
                setattr(M, attribut, t)
        return t

    #: calcul sans mémoire ni lecture d'un autre nœud : épargné à lectures identiques (CalcNode.MEMO_EVAL ;
    #: une ou deux entrées seulement, le mélangeur à plus d'entrées garde son calcul systématique)
    MEMO_EVAL = True

    def evalOperation(self, input1, input2, *suivantes):
        """Mélange de `input1`, `input2` (None = seconde entrée non reliée) et des
        entrées suivantes, dans l'ordre des prises."""
        a = make_fluid_port(input1)
        b = None if input2 is None else make_fluid_port(input2)   # une seule entrée reliée
        par_constituant = self.choice("modele", MODELE_HISTORIQUE) == MODELE_CONSTITUANTS
        suivantes = [x for x in suivantes if x is not None]
        pout = str(self.get_param_text("pout", "")).strip().replace(",", ".")
        if par_constituant or suivantes:
            M = MixerN.Object()
            Fluid_connect(M.Inlet1, a)
            if b is not None:
                Fluid_connect(M.Inlet2, b)
            for courant in suivantes:
                Fluid_connect(M.add_inlet(), make_fluid_port(courant))
            if par_constituant:
                M.Po_bar = float(pout) if pout else None
            else:
                M.pressure_rule = 'inlet_a'
            M.calculate()
            t_out = M.To
        else:
            M = Mixer.Object()
            Fluid_connect(M.Inlet_a, a)
            if b is not None:
                Fluid_connect(M.Inlet_b, b)
            M.calculate()
            t_out = M.T_degC
        if pout and not par_constituant:
            t_out = self._imposer_pression(M, float(pout))
        self._model = M
        self.show_result("t", "%.2f" % t_out if t_out is not None else "-")
        self.show_result("f", "%.4f" % M.Outlet.F if M.Outlet.F is not None else "-")
        self.show_result("h", "%.3f" % (M.Outlet.h / 1e3) if M.Outlet.h is not None else "-")
        self.value = fluid_out(M.Outlet)
        return self.value
