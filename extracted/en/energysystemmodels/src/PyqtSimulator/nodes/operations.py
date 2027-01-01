# -*- coding: utf-8 -*-
"""Nœuds d'opérations sur les flux/valeurs : mélangeur, addition, soustraction,
multiplication, division.

Les quatre opérateurs arithmétiques (Add/Substract/Multiply/Divide) forment le
groupe « Opérations Math. » de la palette. Ils acceptent :
  - des SCALAIRES (nombres) -- ex. connectés à un générateur de signal
    (`Constante`, `Sinus`, `Rampe`, ...) ;
  - des COURANTS de fluide `[fluid, F, P, h]`.

Courants de fluide (CORRIGÉ LE 28/09/2026 -- auparavant « comportement
historique » terme à terme : Multiply × 2 doublait aussi la pression et
l'enthalpie massique, Add de deux courants sommait leurs pressions et leurs
enthalpies, sans aucun sens physique) :
  - Multiply / Divide d'un courant par un NOMBRE ne changent que le DÉBIT
    (grandeur extensive) ; pression, enthalpie massique et positions
    suivantes (composition) sont conservées ;
  - Add de deux courants du MÊME fluide est le bilan du Mélangeur : débits
    sommés, pression minimale, enthalpie moyenne pondérée par les débits ;
  - toute autre combinaison courant / nombre ou courant / courant (courant +
    nombre, courant × courant, nombre / courant, fluides différents...) lève
    `ValueError` au lieu d'un résultat terme à terme sans signification.
  - Substract garde son comportement documenté : [fluide, écart de débit,
    pression MOYENNE, écart d'enthalpie] ; comme le Mélangeur, il refuse deux
    fluides ou deux compositions différents (10/12/2026).
"""

import math

from PyqtSimulator.calc_conf import (
    register_node,
    OP_NODE_MIX,
    OP_NODE_ADD,
    OP_NODE_SUB,
    OP_NODE_MUL,
    OP_NODE_DIV,
)
from PyqtSimulator.nodes.esm_node_helpers import CalcNode
from ThermodynamicCycles.Mixer.Mixer import mixing_balance


#: Symbole des quatre opérateurs (25/12/2026) : un cercle, le signe au centre. Entrée a en haut à
#: gauche, entrée b en bas à gauche, toutes deux SUR le cercle ; sortie à droite, dans l'axe ; prise de
#: signal en bas du cercle. Positions en px depuis le centre d'une boîte de 72 px (cercle de rayon 23).
_OP_ENTREES = [("center", 50, -20, -11.5), ("center", 50, -20, 11.5)]
_OP_SORTIES = [("center", 50, 23, 0)]
_OP_SIGNAL = ("center", 50, 0, 23)


def _is_scalar(v):
    """Vrai si `v` est un nombre simple (et non un booléen ni un tableau)."""
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _is_stream(v):
    """Vrai si `v` est un courant de fluide `[fluide, F, P, h, ...]`."""
    return (isinstance(v, (list, tuple)) and len(v) >= 4
            and isinstance(v[0], str)
            and all(_is_scalar(x) for x in v[1:4]))


def _identiques(a, b):
    """Égalité de deux fluides ou compositions : casse ignorée, nombres égaux à
    1e-9 près (une même composition recalculée diffère d'un arrondi)."""
    if isinstance(a, str) and isinstance(b, str):
        return a.strip().lower() == b.strip().lower()
    if isinstance(a, dict) and isinstance(b, dict):
        return all(_identiques(a.get(k, 0.0), b.get(k, 0.0)) for k in set(a) | set(b))
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return len(a) == len(b) and all(map(_identiques, a, b))
    if _is_scalar(a) and _is_scalar(b):
        return math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-9)
    return a == b


def _meme_fluide(a, b, nom):
    """Refuse deux courants de fluides ou de compositions différents (eau − air
    rendait un courant « water » jusqu'au 10/12/2026)."""
    if not _identiques(a[0], b[0]):
        raise ValueError(
            f"{nom} : les deux courants n'ont pas le même fluide "
            f"({a[0]!r} et {b[0]!r}).")
    if not _identiques(list(a[4:]), list(b[4:])):
        raise ValueError(f"{nom} : les deux courants n'ont pas la même composition.")


def _melange(a, b):
    """[fluide, F, P, h] : bilan unique de `ThermodynamicCycles.Mixer.Mixer`."""
    return [a[0], *mixing_balance((a[1], b[1]), (a[2], b[2]), (a[3], b[3]))]


def _mix_streams(a, b, nom):
    """Bilan du Mélangeur : débits sommés, pression minimale, enthalpie
    moyenne pondérée. Refuse deux fluides différents ou un débit total nul."""
    if a[0] != b[0]:
        raise ValueError(
            f"{nom} : impossible de réunir deux fluides différents "
            f"({a[0]!r} et {b[0]!r}).")
    if list(a[4:]) != list(b[4:]):
        raise ValueError(
            f"{nom} : les deux courants n'ont pas la même composition ; "
            "utilisez un mélangeur qui fait le bilan par constituant.")
    if a[1] + b[1] == 0:
        raise ValueError(f"{nom} : débit total nul, enthalpie de mélange indéfinie.")
    return _melange(a, b) + list(a[4:])


def _scale_stream(stream, facteur):
    """Courant dont seul le débit est multiplié par `facteur`."""
    return [stream[0], stream[1] * facteur] + list(stream[2:])


def _refuse(nom, a, b):
    raise ValueError(
        f"{nom} : opération sans signification physique entre "
        f"{'un courant' if _is_stream(a) else type(a).__name__} et "
        f"{'un courant' if _is_stream(b) else type(b).__name__}. "
        "Pour réunir deux courants, Add (même fluide) ou le Mélangeur ; pour "
        "changer un débit, Multiply ou Divide d'un courant par un nombre.")


def _elementwise(a, b, op):
    """Applique `op` terme à terme sur deux tableaux (positions numériques
    uniquement ; les positions non numériques -- ex. le nom du fluide -- sont
    reprises du 1er opérande). Diffuse aussi un scalaire sur un tableau."""
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return [op(a[i], b[i]) if (_is_scalar(a[i]) and _is_scalar(b[i])) else a[i]
                for i in range(min(len(a), len(b)))]
    if isinstance(a, (list, tuple)) and _is_scalar(b):
        return [op(x, b) if _is_scalar(x) else x for x in a]
    if _is_scalar(a) and isinstance(b, (list, tuple)):
        return [op(a, x) if _is_scalar(x) else x for x in b]
    return op(a, b)


@register_node(OP_NODE_MIX)
class CalcNode_Mix(CalcNode):
    """Ancien mélangeur, gardé pour ouvrir les scènes enregistrées. Hors palette
    (`calc_conf.OPCODES_HORS_PALETTE`) : le mélangeur est le nœud 330."""
    icon = "icons/mixer.png"
    op_code = OP_NODE_MIX
    op_title = "Mélangeur"
    content_label_objname = "calc_node_mix"

    # Emplacement des sockets (editable) : ("side", y%, dx_px, dy_px).
    SOCKET_POS_INPUTS = [("center", 50, -37, -22), ("center", 50, -37, 0)]
    SOCKET_POS_OUTPUTS = [("center", 50, 37, -22)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2, 2]
    OUTPUTS = [1]

    def evalOperation(self, input1, input2):
        if input2 is None:                                   # une seule entrée reliée
            self.value = input1
            return self.value
        _meme_fluide(input1, input2, "Mélangeur")
        self.value = _melange(input1, input2)
        return self.value


@register_node(OP_NODE_ADD)
class CalcNode_Add(CalcNode):
    HELP_TEXT = "Additionne a et b. Deux nombres : a + b. Deux courants du même fluide : bilan de mélange (débits sommés, pression la plus faible, enthalpie moyenne pondérée)."
    icon = "icons/operateur_add.svg"
    SOCKET_POS_INPUTS = _OP_ENTREES
    SOCKET_POS_OUTPUTS = _OP_SORTIES
    SIGNAL_SOCKET_POS = _OP_SIGNAL
    op_code = OP_NODE_ADD
    op_title = "Add"
    content_label_objname = "calc_node_add"

    INPUTS = [2, 2]
    OUTPUTS = [1]

    def evalOperation(self, input1, input2):
        if input2 is None:                                   # une seule entrée reliée
            self.value = input1
            return self.value
        if _is_scalar(input1) and _is_scalar(input2):
            self.value = input1 + input2                     # scalaire + scalaire
        elif _is_stream(input1) and _is_stream(input2):
            self.value = _mix_streams(input1, input2, "Add")  # bilan de mélange
        elif _is_stream(input1) or _is_stream(input2):
            _refuse("Add", input1, input2)
        else:
            self.value = _elementwise(input1, input2, lambda x, y: x + y)
        return self.value


@register_node(OP_NODE_SUB)
class CalcNode_Sub(CalcNode):
    HELP_TEXT = "Soustrait b (entrée du bas) de a (entrée du haut) : a − b."
    icon = "icons/operateur_sub.svg"
    SOCKET_POS_INPUTS = _OP_ENTREES
    SOCKET_POS_OUTPUTS = _OP_SORTIES
    SIGNAL_SOCKET_POS = _OP_SIGNAL
    op_code = OP_NODE_SUB
    op_title = "Substract"
    content_label_objname = "calc_node_sub"

    INPUTS = [2, 2]
    OUTPUTS = [1]

    def evalOperation(self, input1, input2):
        if _is_scalar(input1) and _is_scalar(input2):
            self.value = input1 - input2                     # scalaire - scalaire
        else:
            if isinstance(input1, (list, tuple)) and isinstance(input2, (list, tuple)):
                _meme_fluide(input1, input2, "Substract")
            # comportement fluide historique : [fluide, dF, P moyenne, dh]
            self.value = [
                input1[0],                        # fluide
                input1[1] - input2[1],            # diff. débit
                (input1[2] + input2[2]) / 2,      # pression moyenne
                input1[3] - input2[3],            # diff. enthalpie
            ]
        return self.value


@register_node(OP_NODE_MUL)
class CalcNode_Mul(CalcNode):
    HELP_TEXT = "Multiplie a par b. Un courant multiplié par un nombre : seul le débit change."
    icon = "icons/operateur_mul.svg"
    SOCKET_POS_INPUTS = _OP_ENTREES
    SOCKET_POS_OUTPUTS = _OP_SORTIES
    SIGNAL_SOCKET_POS = _OP_SIGNAL
    op_code = OP_NODE_MUL
    op_title = "Multiply"
    content_label_objname = "calc_node_mul"

    INPUTS = [2, 2]
    OUTPUTS = [1]

    def evalOperation(self, input1, input2):
        if _is_scalar(input1) and _is_scalar(input2):
            self.value = input1 * input2                     # scalaire * scalaire
        elif _is_stream(input1) and _is_scalar(input2):
            self.value = _scale_stream(input1, input2)       # débit seul
        elif _is_scalar(input1) and _is_stream(input2):
            self.value = _scale_stream(input2, input1)
        elif _is_stream(input1) or _is_stream(input2):
            _refuse("Multiply", input1, input2)
        else:
            self.value = _elementwise(input1, input2, lambda x, y: x * y)
        return self.value


@register_node(OP_NODE_DIV)
class CalcNode_Div(CalcNode):
    HELP_TEXT = "Divise a (entrée du haut) par b (entrée du bas) : a ÷ b. Un courant divisé par un nombre : seul le débit change."
    icon = "icons/operateur_div.svg"
    SOCKET_POS_INPUTS = _OP_ENTREES
    SOCKET_POS_OUTPUTS = _OP_SORTIES
    SIGNAL_SOCKET_POS = _OP_SIGNAL
    op_code = OP_NODE_DIV
    op_title = "Divide"
    content_label_objname = "calc_node_div"

    INPUTS = [2, 2]
    OUTPUTS = [1]

    def evalOperation(self, input1, input2):
        if _is_scalar(input1) and _is_scalar(input2):
            self.value = input1 / input2                     # scalaire / scalaire
        elif _is_stream(input1) and _is_scalar(input2):
            self.value = _scale_stream(input1, 1.0 / input2)  # débit seul
        elif _is_stream(input1) or _is_stream(input2):
            _refuse("Divide", input1, input2)
        else:
            self.value = _elementwise(input1, input2, lambda x, y: x / y)
        return self.value
