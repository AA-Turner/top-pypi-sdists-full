# -*- coding: utf-8 -*-
"""Nœud Absorbeur / stripper de Kremser : cascade à contre-courant à UNE
section, N étages d'équilibre, méthode de groupe (équivalent de l'« Absorber »
simplifié des simulateurs de procédés).

Entrées de fluide FACULTATIVES (24/12/2026), dans l'ordre : vapeur en pied, liquide en tête.
Un courant relié remplace le champ correspondant, en kmol/h ; un champ resté saisi doit donc
l'être en kmol/h. Sorties : vapeur en tête, liquide en pied. Modèle : ``Separation.KremserCascade`` (Seader, Henley & Roper
2011 ch. 5 §5.4.1, éq. 5-38 à 5-54). Le nœud ne calcule RIEN lui-même : il lit
les courants, fournit les K-values, appelle ``KremserCascade.calculate()`` et
affiche ce qu'elle rend.

K-values, deux voies :
* « Saisies » : une valeur par espèce (K à la température MOYENNE des entrées,
  comme l'exemple 5.3 de Seader) ;
* « Flash Peng-Robinson (thermo) » : flash PT du mélange des DEUX entrées à la
  T et la P moyennes saisies, K = y/x des phases en équilibre (``thermo``, kij
  ChemSep PR, absent = 0). C'est la voie de Haydary 2019 Example 6.8, rejouée
  dans ``test/ThermodynamicCycles/Haydary/test_haydary_ch5_6_absorbeur_kremser.py``.

Valeurs pré-remplies = Haydary 2019 Example 6.8 (Tables 6.7/6.8 p. 145-147) :
1 970 kmol/h de gaz léger, 3 000 kmol/h de n-dodécane, 32 °C, 502,5 kPa,
30 plateaux à efficacité 0,2 = 6 étages. Écarts à HYSYS DOCUMENTÉS dans ce test
(G-out -1,0 %, C3 -16 % : méthode de groupe isotherme).

Saisie des courants : « espèce:débit » séparés par « ; » ou par « , » suivie
d'un nom d'espèce, donc « methane:1635,1, ethane:165,48 » se lit bien.
"""
import re

from PyqtSimulator.calc_conf import register_node, OP_NODE_KREMSER_CASCADE
from PyqtSimulator.calc_node_base import lire_nombre
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, fluid_out, fmt, port_relie
from NodeEditor.nodeeditor.utils import dumpException

K_SAISIES = "Saisies"
K_PENG_ROBINSON = "Flash Peng-Robinson (thermo)"

_SEPARATEUR = re.compile(r";|,(?=\s*[^\W\d])")


def _debits(text, champ, vide_permis=False):
    """« a:1; b:2,5 » -> {'a': 1.0, 'b': 2.5}. Refus explicite sinon."""
    out = {}
    for part in _SEPARATEUR.split(text or ""):
        if not part.strip():
            continue
        if ":" not in part:
            raise ValueError("%s « %s » : écrire espèce:valeur, séparées par « ; » ou « , »."
                             % (champ, part.strip()))
        sp, x = part.rsplit(":", 1)
        sp = sp.strip()
        if not x.strip():
            raise ValueError("%s de %s manquant." % (champ, sp))
        if sp in out:
            raise ValueError("%s : espèce %s saisie deux fois." % (champ, sp))
        out[sp] = lire_nombre(x, 0.0, "%s de %s" % (champ, sp))
    if not out and not vide_permis:
        raise ValueError("%s vide." % champ)
    return out


def k_values_peng_robinson(vapeur, liquide, T_K, P_Pa):
    """K = y/x d'un flash PT Peng-Robinson (``thermo``) du mélange des entrées.

    Noms d'espèces = identifiants ``thermo``/``chemicals`` (methane, dodecane…).
    Mélange monophasique : refus explicite (pas de K-value sans équilibre)."""
    from thermo import CEOSGas, CEOSLiquid, ChemicalConstantsPackage, FlashVL, PRMIX
    from thermo.interaction_parameters import IPDB
    ids = list(vapeur)
    for sp in liquide:
        if sp not in ids:
            ids.append(sp)
    z = [vapeur.get(sp, 0.0) + liquide.get(sp, 0.0) for sp in ids]
    tot = sum(z)
    if tot <= 0:
        raise ValueError("Flash Peng-Robinson : débits d'entrée tous nuls.")
    try:
        const, cor = ChemicalConstantsPackage.from_IDs(ids)
    except Exception as e:
        raise ValueError("Flash Peng-Robinson : espèce inconnue de thermo (%s). Employer "
                         "les noms chemicals (methane, ethane, dodecane…)." % e)
    kij = IPDB.get_ip_asymmetric_matrix('ChemSep PR', const.CASs, 'kij')
    eos = dict(Tcs=const.Tcs, Pcs=const.Pcs, omegas=const.omegas, kijs=kij)
    gaz = CEOSGas(PRMIX, eos_kwargs=eos, HeatCapacityGases=cor.HeatCapacityGases)
    liq = CEOSLiquid(PRMIX, eos_kwargs=eos, HeatCapacityGases=cor.HeatCapacityGases)
    fl = FlashVL(const, cor, liquid=liq, gas=gaz).flash(T=T_K, P=P_Pa, zs=[v / tot for v in z])
    if fl.phase_count != 2 or fl.gas is None or not fl.liquids:
        raise ValueError("Flash Peng-Robinson à %.2f K / %.1f kPa : mélange des entrées "
                         "MONOPHASIQUE, aucune K-value d'équilibre. Saisir les K-values."
                         % (T_K, P_Pa / 1e3))
    return {sp: y / x for sp, y, x in zip(ids, fl.gas.zs, fl.liquids[0].zs)}


@register_node(OP_NODE_KREMSER_CASCADE)
class CalcNode_KremserCascade(CalcNode):
    icon = "icons/iso_absorbeur_kremser.svg"
    op_code = OP_NODE_KREMSER_CASCADE
    op_title = "Absorbeur / stripper de Kremser"
    content_label_objname = "calc_node_kremser_cascade"

    SOCKET_POS_INPUTS = [('center', 50, 0, 22), ('center', 50, 0, -22)]
    SOCKET_POS_OUTPUTS = [('center', 50, 0, -30), ('center', 50, 0, 30)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2, 2]
    OUTPUTS = [1, 1]
    #: sans liaison, le nœud calcule avec ses champs (comportement d'origine)
    OPTIONAL_INPUT_INDICES = (0, 1)
    HEIGHT = 520
    WIDTH = 300
    CHOICES = [("kmode", "K-values", [K_SAISIES, K_PENG_ROBINSON], K_PENG_ROBINSON)]
    FIELDS = [
        ("n", "Étages d'équilibre N", 6),
        ("vap", "Vapeur entrante en pied, espèce:débit molaire",
         "methane:1635.1; ethane:165.48; propane:94.56; isobutane:17.73; butane:33.49; "
         "isopentane:7.88; pentane:15.76"),
        ("liq", "Liquide entrant en tête, espèce:débit molaire", "dodecane:3000"),
        ("k", "K-values espèce:K (mode Saisies)", ""),
        ("t", "T moyenne des entrées, flash PR (°C)", 32.0),
        ("p", "P moyenne, flash PR (kPa)", 502.5),
    ]
    RESULTS = [
        ("v1", "Vapeur sortante V1 (même unité)"),
        ("y1", "Composition de V1 (fraction molaire)"),
        ("ln", "Liquide sortant LN (même unité)"),
        ("kv", "K-values employées"),
        ("bal", "Écart bilan matière (-)"),
    ]
    SIGNAL_LABELS = {"V1": "Vapeur sortante V1", "LN": "Liquide sortant LN"}

    def evalImplementation(self):
        self._model = None
        self._resultat = None
        try:
            from Separation.KremserCascade import KremserCascade
            n = self.num("n")
            if n != int(n):
                raise ValueError("Étages d'équilibre N = %r : un nombre ENTIER est attendu "
                                 "(N = plateaux réels × efficacité, à arrondir soi-même)." % n)
            gaz, huile = port_relie(self, 0), port_relie(self, 1)
            from ThermodynamicCycles.FluidPort.debits_especes import debits_molaires, porter_debits_molaires
            vapeur = (_debits(self.get_param_text("vap", ""), "Vapeur entrante") if gaz is None
                      else {e: 3.6 * n for e, n in debits_molaires(gaz).items()})
            liquide = (_debits(self.get_param_text("liq", ""), "Liquide entrant") if huile is None
                       else {e: 3.6 * n for e, n in debits_molaires(huile).items()})
            if self.choice("kmode", K_PENG_ROBINSON) == K_SAISIES:
                k_values = _debits(self.get_param_text("k", ""), "K-value")
            else:
                k_values = k_values_peng_robinson(vapeur, liquide, self.num("t") + 273.15,
                                                  1e3 * self.num("p"))
            cascade = KremserCascade(int(n), vapeur, liquide, k_values)
            r = cascade.calculate()
            self._model, self._resultat = cascade, r
            V1 = r.V1
            self.show_result("v1", fmt(V1, "%.2f"))
            self.show_result("y1", ", ".join("%s %.4g" % (sp, v / V1)
                                             for sp, v in r.vapeur_sortante.items()))
            self.show_result("ln", fmt(r.LN, "%.2f"))
            self.show_result("kv", ", ".join("%s %.4g" % (sp, k_values[sp])
                                             for sp in cascade.especes()))
            ecart = max(abs(vapeur.get(sp, 0.0) + liquide.get(sp, 0.0)
                            - r.vapeur_sortante[sp] - r.liquide_sortant[sp])
                        / max(vapeur.get(sp, 0.0) + liquide.get(sp, 0.0), 1e-300)
                        for sp in cascade.especes())
            self.show_result("bal", "%.1e" % ecart)
            self.value = []          # sans courant relié, l'unité de débit est libre
            if gaz is not None or huile is not None:
                from ThermodynamicCycles.FluidPort.FluidPort import FluidPort
                P = (gaz or huile).P
                self.value = [fluid_out(porter_debits_molaires(
                    FluidPort(), {e: v / 3.6 for e, v in d.items()}, P=P))
                    for d in (r.vapeur_sortante, r.liquide_sortant)]
            self.markDirty(False)
            self.markInvalid(False)
            self.grNode.setToolTip("")
            return self.value
        except Exception as e:
            self.markInvalid()
            self.grNode.setToolTip(str(e))
            dumpException(e)
            return None
