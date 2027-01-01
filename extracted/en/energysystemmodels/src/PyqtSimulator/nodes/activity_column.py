# -*- coding: utf-8 -*-
"""Nœud Colonne rigoureuse NRTL : colonne à étages d'équilibre γ-φ (vapeur
idéale), condenseur total, spécifications D et reflux — l'équivalent du bloc
RadFrac d'Aspen Plus avec la méthode de propriétés NRTL.

Bloc autonome. Modèle : ``Distillation.ActivityColumn.ActivityCoefficientColumn``
(Newton de Naphtali-Sandholm, Seader, Henley & Roper 2011 §10.4). Le nœud ne
calcule RIEN lui-même : il lit les champs, construit la colonne, appelle
``solve()`` et affiche ce qu'elle rend, statut et résidu MESURÉS compris.

Saisie :
* constituants : identifiants ``thermo`` séparés par « ; » (ou par « , »
  suivie d'un espace) — « 1,3-butadiene » ou « N,N-dimethylformamide » ne
  sont donc pas coupés ;
* paramètres NRTL (JSON) : liste de couples
  ``[["i", "j", a_ij, a_ji, b_ij, b_ji, alpha_ij], ...]`` au format Aspen ;
  tous les couples sont obligatoires (refus explicite de la classe sinon) ;
* Antoine étendue PLXANT (JSON) : ``{"espèce": [C1, ..., C7], ...}``, T en K ;
* alimentations LIQUIDES : ``étage:débit:z1/z2/.../zn[:T °C]`` séparées par
  « ; » (T absente = liquide à sa bulle) ; débits dans l'unité choisie.

Valeurs pré-remplies = colonne C2 (récupération du DMSO) de Luyben & Chien
2010, ch. 10, Fig. 10.14 p. 312 et Tables 10.1-10.2 p. 302. Écarts publiés /
mesurés DOCUMENTÉS dans ``test/Distillation/test_luyben_extractive_ipa_dmso.py``.
La pression du rebouilleur pré-remplie est celle que ce test DÉDUIT de la
température publiée de B2 (196,61 °C). Depuis le 2026-12-23, la convergence ne
dépend plus des derniers chiffres de cette pression.
"""
import json
import re

from PyqtSimulator.calc_conf import register_node, OP_NODE_ACTIVITY_COLUMN
from PyqtSimulator.calc_node_base import lire_nombre
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, fmt
from NodeEditor.nodeeditor.utils import dumpException

#: unité des débits saisis -> diviseur vers mol/s (division, comme le test
#: de la classe : 2542,50 / 60).
UNITES_DEBIT = {"mol/min": 60.0, "mol/s": 1.0, "kmol/h": 3.6}
#: unité de pression des coefficients d'Antoine -> Pa.
UNITES_PSAT = {"atm": 101325.0, "bar": 1e5, "kPa": 1e3, "Pa": 1.0, "mmHg": 133.322368}

_SEP_ESPECES = re.compile(r";|,(?=\s)")

NRTL_LUYBEN = ('[["isopropanol", "water", 0.0, 0.0, 185.40, 777.30, 0.5], '
               '["isopropanol", "dimethyl sulfoxide", 0.0, 0.0, 115.28, -25.012, 0.3], '
               '["water", "dimethyl sulfoxide", -1.2449, 1.7524, 586.80, -1130.2, 0.3]]')
ANTOINE_LUYBEN = ('{"isopropanol": [64.904, -7607.0, 0, 0, -7.4086, 4.3986e-18, 6], '
                  '"water": [62.123, -7258.2, 0, 0, -7.3037, 4.1653e-6, 2], '
                  '"dimethyl sulfoxide": [44.747, -7620.6, 0, 0, -4.6279, 4.3819e-7, 2]}')


def _nombre(valeur, champ):
    """Nombre obligatoire : vide ou null refusé en nommant le champ."""
    if valeur is None or (isinstance(valeur, str) and not valeur.strip()):
        raise ValueError("Champ « %s » : valeur manquante." % champ)
    return lire_nombre(valeur, 0.0, champ)


def lire_especes(texte):
    """« a; b, c » -> ['a', 'b', 'c'] ; « 1,3-butadiene » reste entier."""
    especes = [s.strip() for s in _SEP_ESPECES.split(texte or "") if s.strip()]
    if len(especes) < 2:
        raise ValueError("Constituants : au moins deux, séparés par « ; ».")
    if len(set(especes)) != len(especes):
        raise ValueError("Constituants : un constituant est saisi deux fois.")
    return especes


def lire_nrtl(texte, especes):
    """JSON [[i, j, a_ij, a_ji, b_ij, b_ji, alpha], ...] -> {(i, j): (...)}."""
    try:
        donnees = json.loads(texte or "")
    except ValueError as e:
        raise ValueError("Paramètres NRTL (JSON) illisibles : %s" % e)
    if not isinstance(donnees, list):
        raise ValueError("Paramètres NRTL (JSON) : une liste de couples "
                         "[i, j, a_ij, a_ji, b_ij, b_ji, alpha] est attendue.")
    out = {}
    for ligne in donnees:
        if not (isinstance(ligne, list) and len(ligne) == 7):
            raise ValueError("Paramètres NRTL : « %s » n'a pas 7 éléments "
                             "[i, j, a_ij, a_ji, b_ij, b_ji, alpha]." % (ligne,))
        i, j = str(ligne[0]).strip(), str(ligne[1]).strip()
        for sp in (i, j):
            if sp not in especes:
                raise ValueError("Paramètres NRTL : « %s » n'est pas dans les "
                                 "constituants %s." % (sp, especes))
        out[(i, j)] = tuple(_nombre(v, "NRTL (%s, %s)" % (i, j))
                            for v in ligne[2:])
    return out


def lire_antoine(texte):
    try:
        donnees = json.loads(texte or "")
    except ValueError as e:
        raise ValueError("Coefficients d'Antoine (JSON) illisibles : %s" % e)
    if not isinstance(donnees, dict):
        raise ValueError("Coefficients d'Antoine (JSON) : un objet "
                         "{\"espèce\": [C1, ..., C7]} est attendu.")
    out = {}
    for sp, c in donnees.items():
        if not (isinstance(c, list) and len(c) == 7):
            raise ValueError("Antoine de %s : 7 coefficients C1..C7 attendus." % sp)
        out[sp.strip()] = tuple(_nombre(v, "Antoine de %s" % sp) for v in c)
    return out


def lire_alimentations(texte, nc, diviseur):
    """« 9:2542,50:0,00033/0,32776/0,67191[:72] ; ... » -> [(étage, F mol/s, z, T K)]."""
    out = []
    for part in (texte or "").split(";"):
        if not part.strip():
            continue
        champs = part.split(":")
        if len(champs) not in (3, 4):
            raise ValueError("Alimentation « %s » : écrire étage:débit:z1/z2/.../zn[:T °C]."
                             % part.strip())
        etage = _nombre(champs[0], "Étage d'alimentation")
        if etage != int(etage):
            raise ValueError("Alimentation « %s » : étage entier attendu." % part.strip())
        F = _nombre(champs[1], "Débit d'alimentation")
        z = [_nombre(x, "Fraction molaire d'alimentation")
             for x in champs[2].split("/")]
        if len(z) != nc:
            raise ValueError("Alimentation « %s » : %d fractions molaires attendues, "
                             "séparées par « / »." % (part.strip(), nc))
        T = None
        if len(champs) == 4 and champs[3].strip():
            T = _nombre(champs[3], "T d'alimentation") + 273.15
        out.append((int(etage), F / diviseur, z, T))
    if not out:
        raise ValueError("Alimentations vides.")
    return out


@register_node(OP_NODE_ACTIVITY_COLUMN)
class CalcNode_ActivityColumn(CalcNode):
    icon = "icons/iso_colonne_activite.svg"
    op_code = OP_NODE_ACTIVITY_COLUMN
    op_title = "Colonne rigoureuse NRTL (RadFrac)"
    content_label_objname = "calc_node_activity_column"

    SOCKET_POS_INPUTS = []
    SOCKET_POS_OUTPUTS = []
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = []
    OUTPUTS = []
    HEIGHT = 640
    WIDTH = 320
    CHOICES = [
        ("unite", "Unité des débits", list(UNITES_DEBIT), "mol/min"),
        ("upsat", "Unité de P des coefficients d'Antoine", list(UNITES_PSAT), "atm"),
    ]
    FIELDS = [
        ("n", "Étages N (condenseur = 1, rebouilleur = N)", 24),
        ("species", "Constituants (thermo, séparés par « ; »)",
         "isopropanol; water; dimethyl sulfoxide"),
        ("nrtl", "Paramètres NRTL (JSON [[i, j, aij, aji, bij, bji, alpha], ...])",
         NRTL_LUYBEN),
        ("antoine", "Antoine PLXANT (JSON {espèce: [C1..C7]}, T en K)", ANTOINE_LUYBEN),
        ("pc", "Pression du condenseur (Pa)", 101325.0),
        ("pb", "Pression du rebouilleur (Pa)", 117664.73809186446),
        ("feeds", "Alimentations liquides étage:débit:z1/.../zn[:T °C] ; ...",
         "9:2542.50:0.00033/0.32776/0.67191"),
        ("d", "Distillat D (unité des débits)", 834.17),
        ("reflux", "Reflux L (unité des débits)", 371.77),
    ]
    RESULTS = [
        ("xd", "x distillat (ordre des constituants)"),
        ("xb", "x résidu (ordre des constituants)"),
        ("t", "T condenseur / T rebouilleur (°C)"),
        ("qc", "Puissance du condenseur (kW)"),
        ("qr", "Puissance du rebouilleur (kW)"),
        ("b", "Débit de résidu B (unité des débits)"),
        ("statut", "Statut / résidu MESH mesuré"),
    ]

    def evalImplementation(self):
        self._model = None
        try:
            from Distillation.ActivityColumn import ActivityCoefficientColumn
            n = self.num("n")
            if n != int(n):
                raise ValueError("Étages N = %r : un nombre ENTIER est attendu." % n)
            especes = lire_especes(self.get_param_text("species", ""))
            nrtl = lire_nrtl(self.get_param_text("nrtl", ""), especes)
            antoine = lire_antoine(self.get_param_text("antoine", ""))
            diviseur = UNITES_DEBIT[self.choice("unite", "mol/min")]
            col = ActivityCoefficientColumn(
                especes, int(n), nrtl, antoine, (self.num("pc"), self.num("pb")),
                psat_unit_Pa=UNITES_PSAT[self.choice("upsat", "atm")])
            for etage, F, z, T in lire_alimentations(self.get_param_text("feeds", ""),
                                                     len(especes), diviseur):
                col.add_feed(etage, F, z, T=T)
            col.set_specs(self.num("d") / diviseur, self.num("reflux") / diviseur)
            col.solve()
            self._model = col
            self.show_result("xd", " / ".join("%.9g" % v for v in col.x_D))
            self.show_result("xb", " / ".join("%.9g" % v for v in col.x_B))
            self.show_result("t", "%.3f / %.3f" % (col.T[0] - 273.15, col.T[-1] - 273.15))
            self.show_result("qc", fmt(col.QC, "%.2f", 1e-3))
            self.show_result("qr", fmt(col.QR, "%.2f", 1e-3))
            self.show_result("b", fmt(col.B * diviseur, "%.4f"))
            self.show_result("statut", "%s / %.1e" % (col.status, col.residual))
            self.value = []
            self.markDirty(False)
            self.markInvalid(col.status != "converged")
            self.grNode.setToolTip("" if col.status == "converged" else
                                   "Colonne non convergée : résidu MESH %.2e" % col.residual)
            return self.value
        except Exception as e:
            self.markInvalid()
            self.grNode.setToolTip(str(e))
            dumpException(e)
            return None
