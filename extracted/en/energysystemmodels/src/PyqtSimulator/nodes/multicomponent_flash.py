# -*- coding: utf-8 -*-
"""Nœud Ballon de flash MULTI-CONSTITUANTS (équilibre liquide-vapeur à T et P).

Le nœud « Ballon de flash » partage un CORPS PUR entre vapeur et liquide
saturés. Celui-ci partage un **mélange** de C constituants : c'est l'appareil
qui rend visible, dans l'interface, la composition saisie sur la source.

    Entrée  --->  |FLASH|  ---> Sortie 1 : vapeur   (V, y_i)
                     |
                     v
                  Sortie 2 : liquide                (L, x_i)

Modèle : `ThermodynamicCycles.FlashTank.MulticomponentFlash`, équation de
Rachford-Rice (Seader, Henley & Roper, *Separation Process Principles*, 3e éd.,
Wiley 2011, Table 4.4).

⚠️ LE MODÈLE TRAVAILLE EN MOLES, ET L'INTERFACE AUSSI
-----------------------------------------------------
Rachford-Rice est un bilan MOLAIRE : `Psi` est un taux de vaporisation molaire
et les K sont des rapports de fractions molaires. Le champ « débit molaire »
est donc dans l'unité de l'étude (kmol/h, mol/s : le modèle ne la contraint
pas, il la propage). Les débits MASSIQUES des sorties ne sont renseignés que si
les masses molaires sont fournies — sans elles, ils restent vides plutôt que
d'afficher des moles déguisées en kilogrammes.

Les K sont saisis espèce par espèce (« K saisis », défaut inchangé) OU calculés
par une équation d'état CoolProp (« CoolProp PR » / « CoolProp SRK »,
``FlashTank.coolprop_eos.CoolPropEOS``, validée contre le flash PT de CoolProp
et la méthode de Michelsen 1982) : les espèces de la composition doivent alors
porter leur nom CoolProp (Methane, n-Propane...), la température du flash est
saisie (le courant multi-constituants ne porte pas de T) et la pression est
celle du port. Option « Test de stabilité » : une alimentation stable est
refusée avec la phase unique nommée (Michelsen 1982, I). Un mélange dont tous les K sont > 1 (ou
tous < 1) est MONOPHASIQUE : le modèle refuse alors de rendre un taux de
vaporisation, et le nœud affiche pourquoi.
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_MULTICOMPONENT_FLASH
from PyqtSimulator.nodes.esm_node_helpers import (CalcNode, make_fluid_port,
                                                  fluid_out, fmt)

from ThermodynamicCycles.FlashTank import MulticomponentFlash, rachford_rice
from ThermodynamicCycles.FlashTank.MulticomponentFlash import FlashNotConvergedError

MODES_K = ["K saisis", "CoolProp PR", "CoolProp SRK"]


def _table(texte, nom_du_champ):
    """« espece:valeur, ... » -> dictionnaire. Lève si la saisie est illisible."""
    table = {}
    for morceau in str(texte or "").replace(";", ",").split(","):
        if not morceau.strip():
            continue
        if ":" not in morceau:
            raise ValueError(
                "%s illisible : %r. Attendu \"espece:valeur, ...\""
                % (nom_du_champ, morceau.strip()))
        espece, valeur = morceau.split(":", 1)
        table[espece.strip()] = float(valeur)
    return table


@register_node(OP_NODE_MULTICOMPONENT_FLASH)
class CalcNode_MulticomponentFlash(CalcNode):
    icon = "icons/iso_flash_multiconstituant.svg"
    op_code = OP_NODE_MULTICOMPONENT_FLASH
    op_title = "Flash multi-constituants"
    content_label_objname = "calc_node_multicomponent_flash"

    SOCKET_POS_INPUTS = [("center", 50, -37, -11)]
    SOCKET_POS_OUTPUTS = [("center", 50, 37, -33), ("center", 50, 37, -11)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2]
    OUTPUTS = [1, 1]
    HEIGHT = 570

    CHOICES = [
        ("kmode", "Source des K", MODES_K, "K saisis"),
        ("stab", "Test de stabilite (Michelsen, modes CoolProp)", ["Non", "Oui"], "Non"),
    ]
    FIELDS = [
        ("kvalues", "Coefficients K (espece:K, ...)", ""),
        ("tflash", "T du flash (C), modes CoolProp", 25.0),
        ("vfimp", "V/F impose (0 = T saisie ; T alors cherchee), modes CoolProp", 0.0),
        ("fmol", "Debit molaire d'alimentation (0 = deduit)", 0.0),
        ("masses", "Masses molaires kg/mol (espece:M, ...)", ""),
    ]
    RESULTS = [
        ("psi", "Taux de vaporisation V/F (-)"),
        ("vmol", "Debit molaire vapeur"),
        ("lmol", "Debit molaire liquide"),
        ("y", "Composition vapeur"),
        ("x", "Composition liquide"),
        ("etat", "Etat du melange"),
        ("keff", "K effectifs"),
        ("tres", "T du flash (C)"),
    ]

    def evalOperation(self, input1, input2):
        entree = make_fluid_port(input1)
        if not getattr(entree, "composition", None):
            raise ValueError(
                "Flash multi-constituants : le courant d'entree ne porte aucune "
                "composition. La saisir sur la source (champ << Composition >>), "
                "ou utiliser le noeud << Ballon de flash >> pour un corps pur.")

        modele = MulticomponentFlash.Object()
        modele.Inlet = entree
        mode = self.choice("kmode", "K saisis")
        if mode != "K saisis":
            from ThermodynamicCycles.FlashTank.coolprop_eos import CoolPropEOS
            modele.eos = CoolPropEOS(list(entree.composition), backend=mode.split()[-1])
            modele.T = self.num("tflash") + 273.15
            modele.P = entree.P
            modele.stability_check = self.choice("stab", "Non") == "Oui"
            if self.num("vfimp", 0.0) > 0:
                modele.vapor_fraction = self.num("vfimp")
            return self._eval_coolprop(modele, entree, mode)
        modele.K_values = _table(self.get_param_text("kvalues", ""),
                                 "coefficients K")
        masses = _table(self.get_param_text("masses", ""), "masses molaires")
        if masses:
            modele.molar_masses = masses
        debit_molaire = self.num("fmol", 0.0)
        if debit_molaire > 0:
            modele.F_mol = debit_molaire

        # Etat du melange AVANT de resoudre : un refus doit se lire, pas se
        # deviner a partir d'une case vide.
        composition = entree.composition
        especes = list(composition)
        manquants = [e for e in especes if e not in modele.K_values]
        if manquants:
            raise ValueError(
                "Flash multi-constituants : K manquant pour %s"
                % ", ".join(manquants))
        etat = rachford_rice.phase_state(
            [composition[e] for e in especes],
            [modele.K_values[e] for e in especes])
        self.show_result("etat", {"two-phase": "diphasique",
                                  "vapor": "vapeur surchauffee",
                                  "liquid": "liquide sous-refroidi"}[etat])
        if etat != "two-phase":
            raise ValueError(
                "Flash multi-constituants : melange %s. Aucun taux de "
                "vaporisation n'existe entre 0 et 1 -- revoir les K, la "
                "temperature ou la pression." % etat)

        modele.calculate()
        self._model = modele

        self.show_result("psi", fmt(modele.psi, "%.4f"))
        self.show_result("vmol", fmt(modele.V_mol, "%.4f"))
        self.show_result("lmol", fmt(modele.L_mol, "%.4f"))
        self.show_result("y", " | ".join(
            "%s=%.4f" % (e, modele.y[e]) for e in especes))
        self.show_result("x", " | ".join(
            "%s=%.4f" % (e, modele.x[e]) for e in especes))

        self.value = [fluid_out(modele.Outlet_vapor),
                      fluid_out(modele.Outlet_liquid)]
        return self.value

    def _eval_coolprop(self, modele, entree, mode):
        """K par l'equation d'etat CoolProp (PR ou SRK), T saisie, P du port
        (eos, T, P et stability_check poses par evalOperation)."""
        especes = list(entree.composition)
        masses = _table(self.get_param_text("masses", ""), "masses molaires")
        if masses:
            modele.molar_masses = masses
        debit_molaire = self.num("fmol", 0.0)
        if debit_molaire > 0:
            modele.F_mol = debit_molaire
        try:
            modele.calculate()
        except rachford_rice.SinglePhaseError as refus:
            self.show_result("etat", "monophasique")
            raise ValueError("Flash multi-constituants (%s) : %s" % (mode, refus))
        except FlashNotConvergedError:
            self.show_result("etat", "non converge")
            raise
        self._model = modele
        self.show_result("etat", "diphasique")
        self.show_result("psi", fmt(modele.psi, "%.4f"))
        self.show_result("vmol", fmt(modele.V_mol, "%.4f"))
        self.show_result("lmol", fmt(modele.L_mol, "%.4f"))
        self.show_result("y", " | ".join("%s=%.4f" % (e, modele.y[e]) for e in especes))
        self.show_result("x", " | ".join("%s=%.4f" % (e, modele.x[e]) for e in especes))
        self.show_result("keff", " | ".join(
            "%s=%.4g" % (e, modele.K_effectifs[e]) for e in especes))
        self.show_result("tres", fmt(modele.T - 273.15, "%.3f"))
        self.value = [fluid_out(modele.Outlet_vapor),
                      fluid_out(modele.Outlet_liquid)]
        return self.value
