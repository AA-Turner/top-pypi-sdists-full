# -*- coding: utf-8 -*-
"""Tailles des icônes de nœuds : un seul tableau, par classe de rôle.

Constat (figure 1.7 du handbook, exemple « Chaine de valeur energetique ») : la
chaudière était dessinée plus petite que l'échangeur « Usage », ce qui inverse
l'ordre de grandeur physique. Tous les nœuds avaient la même boîte de 72 px ; la
taille apparente ne dépendait que de la forme du dessin.

Hiérarchie (côté de la boîte du symbole, en px de scène) :

    producteur (100)  ≥  ballon (84)  ≥  échangeur et reste (72)  ≥  vanne (60)

Les machines tournantes (pompe, compresseur, ventilateur), les échangeurs et
tous les nœuds non listés gardent 72 : **rien ne change pour eux**. Les capteurs
et afficheurs (``COMPACT_UI``) ont leur propre dimensionnement et ne passent pas
par ce tableau.

Un nœud peut aussi porter une échelle propre, ``icon_scale`` (1 par défaut, donc
aucune scène existante ne change), sauvegardée dans le JSON de la scène. Les
décalages fins des sockets (``dx``, ``dy`` en px) suivent le facteur, pour rester
alignés sur le dessin.

Un nœud qui fixe lui-même ``SYMBOL_SIZE`` (ex. ``Manifold`` = 150) garde sa valeur.
"""

#: côté de la boîte par défaut (= ``CalcNode.SYMBOL_SIZE``)
BASE_SIDE = 72

#: classe de rôle -> (côté en px, noms des constantes OP_NODE_* de ``calc_conf``)
SIZE_CLASSES = {
    "producteur": (100, (
        "OP_NODE_NG_BOILER", "OP_NODE_CHILLER", "OP_NODE_ABSORPTION_CHILLER",
        "OP_NODE_GAS_TURBINE", "OP_NODE_REFORMER", "OP_NODE_GASIFIER",
        "OP_NODE_FUEL_CELL", "OP_NODE_ELECTROLYZER", "OP_NODE_PV_PRODUCTION",
    )),
    "ballon": (84, (
        "OP_NODE_MIXED_STORAGE", "OP_NODE_STRATIFIED_STORAGE", "OP_NODE_TANK",
    )),
    "vanne": (60, (
        "OP_NODE_TA_VALVE", "OP_NODE_GENERAL_VALVE", "OP_NODE_CHECK_VALVE",
        "OP_NODE_GLOBE_VALVE", "OP_NODE_GATE_VALVE", "OP_NODE_BALL_VALVE",
        "OP_NODE_BUTTERFLY_VALVE", "OP_NODE_PRV", "OP_NODE_PSV", "OP_NODE_FCV",
        "OP_NODE_PBV", "OP_NODE_GPV", "OP_NODE_VALVE3WAY",
    )),
}

_BY_OP = None


def side_by_op():
    """{op_code: côté px} résolu à la demande (``calc_conf`` est importé tard)."""
    global _BY_OP
    if _BY_OP is None:
        from PyqtSimulator import calc_conf
        table = {}
        for side, names in SIZE_CLASSES.values():
            for name in names:
                code = getattr(calc_conf, name, None)
                if code is not None:
                    table[int(code)] = side
        _BY_OP = table
    return _BY_OP


def class_of(op_code):
    """Nom de la classe de rôle d'un op_code ('producteur', 'ballon', 'vanne') ou None."""
    side = side_by_op().get(int(op_code))
    for name, (s, _names) in SIZE_CLASSES.items():
        if s == side and side is not None:
            return name
    return None


def symbol_side(op_code, class_side=None, scale=1.0):
    """Côté de la boîte du symbole : la valeur propre au nœud si elle diffère de
    72 (ex. 150), sinon celle du tableau, sinon 72 ; multipliée par ``scale``."""
    if class_side is not None and int(class_side) != BASE_SIDE:
        base = int(class_side)
    else:
        base = side_by_op().get(int(op_code), BASE_SIDE)
    return max(16, int(round(base * float(scale or 1.0))))
