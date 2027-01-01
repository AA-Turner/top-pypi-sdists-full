# -*- coding: utf-8 -*-
"""Nœud « Générateur PV » (op 989) : modules en série × chaînes en parallèle.

Frontend de ``PV.Electrique.GenerateurPV`` (socle électrique) : le câblage
(nombre de modules par chaîne, nombre de chaînes) et la loi de maille d'un
groupement série. Le courant d'une chaîne vient de
``PV.Electrique.courant_serie`` ; aucune caractéristique de module n'est
réimplémentée ici (invariant n°6 : PV → pvlib).

Deux façons de fixer la taille du champ :

* **Fiche Sandia** — ``module_name`` lu dans ``pvlib`` ; ``u0_module_V`` et la
  résistance série du module viennent de ``Voco``, ``Vmpo`` et ``Impo``
  (``GenerateurPV.depuis_module``). Ces deux grandeurs sont **publiées en
  résultats** : elles sont lues, pas saisies.
* **Saisie directe** — ``u0_module_V`` et ``r_module_ohm`` remplis à la main
  (cas sans pvlib, ou fiche du constructeur déjà dépouillée).

Le générateur est piloté par l'aval : la puissance qu'il débite est
``S_aval`` (entrée électrique), plafonnée par ``puissance_dispo_kVA`` ; avec
une fiche Sandia et ce champ à 0, par la puissance crête de la fiche
(``Vmpo · Impo`` par module), que la droite U = U0 − R·I dépasserait sinon.
"""
from PyqtSimulator.calc_conf import register_node, OP_NODE_PV_GENERATEUR
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, fmt
from PyqtSimulator.nodes.electrical_port import (PortElectrique, amonts_sur,
                                                 electrique_out, kva, lire_entree,
                                                 make_port_electrique)

from PV.Electrique import GenerateurPV


@register_node(OP_NODE_PV_GENERATEUR)
class CalcNode_PVGenerateur(CalcNode):
    MODEL_DEPENDENCIES = ['PV/Electrique.py']
    icon = "icons/iso_pv_generateur.svg"
    op_code = OP_NODE_PV_GENERATEUR
    op_title = "Générateur PV"
    content_label_objname = "calc_node_pv_generateur"

    SOCKET_POS_INPUTS = [("center", 50, -37, -11)]
    SOCKET_POS_OUTPUTS = [("center", 50, 37, -22)]
    INPUTS = [2]
    OUTPUTS = [1]
    FIELDS = [
        ("module_name", "Module Sandia (vide = saisie directe)", ""),
        ("n_s", "Modules par chaîne", 11),
        ("n_p", "Chaînes en parallèle", 1),
        ("u0", "Tension à vide module (V, si saisie)", 0.0),
        ("r_mod", "Résistance série module (Ω, si saisie)", 0.0),
        ("s_dispo", "Puissance disponible (kVA, 0 = crête de la fiche, ou non limitée)", 0.0),
        ("s_appel", "Puissance appelée si l'entrée est libre (kVA)", 0.0),
    ]
    RESULTS = [
        ("s_out", "Puissance débitée (kVA)"),
        ("u", "Tension de chaîne (V)"),
        ("i", "Courant d'une chaîne (A)"),
        ("nb", "Modules du champ"),
        ("u0_mod", "Voc module lue (V)"),
        ("r_mod_lu", "Résistance module lue (Ω)"),
        ("limite", "Plafond atteint"),
    ]

    def evalImplementation(self):
        """Entrée électrique branchée → elle impose la demande ; libre → champ saisi."""
        self._model = None
        node0, out_idx0 = self.getInputWithSocketIndex(0)
        sources = amonts_sur(node0, out_idx0)
        self.value = self.evalOperation(lire_entree(sources), None)
        self.markDirty(False)
        self.markInvalid(False)
        self.markDescendantsDirty()
        self.grNode.setToolTip("")
        self.evalChildren()
        return self.value

    def evalOperation(self, port_aval, input_signal):
        """``port_aval`` : port électrique (PortElectrique, kVA) ou None si libre."""
        if port_aval is None:                  # entrée libre : demande saisie
            demande = PortElectrique(kva(self.num("s_appel")), 0.0, amont="champ")
        else:
            demande = make_port_electrique(port_aval)
        plafond = float("inf")
        gen = GenerateurPV(nb_modules_par_chaine=self.num("n_s"),
                           nb_chaines=self.num("n_p"))
        nom = str(self.get_param_text("module_name", "") or "").strip()
        if nom:
            module = self._module_sandia(nom)
            lu = GenerateurPV.depuis_module(module,
                                            nb_modules_par_chaine=self.num("n_s"),
                                            nb_chaines=self.num("n_p"))
            gen.u0_module_V = lu.u0_module_V
            gen.resistance_module_ohm = lu.resistance_module_ohm
            plafond = lu.s_dispo_kVA
        else:
            gen.u0_module_V = self.num("u0")
            gen.resistance_module_ohm = self.num("r_mod")
        dispo = self.num("s_dispo")
        gen.s_dispo_kVA = dispo if dispo > 0.0 else plafond
        # bus de signaux (2026-12-02) : ``s_dispo_kVA`` pilotable (production
        # disponible heure par heure, nœud « Séries chronologiques ») ; sans
        # lien de signal, rien ne change
        from PyqtSimulator.nodes.signal_bus import inject_incoming
        inject_incoming(self, gen)
        gen.calculate(demande.S_kVA)
        self._model = gen                     # bus de signaux : I_A, U_V, nb_modules…
        self.show_result("s_out", fmt(gen.S_sortie_kVA, "%.3f"))
        self.show_result("u", fmt(gen.U_V, "%.2f"))
        self.show_result("i", fmt(gen.I_A, "%.2f"))
        self.show_result("nb", "%d" % gen.nb_modules)
        self.show_result("u0_mod", fmt(gen.u0_module_V, "%.3f"))
        self.show_result("r_mod_lu", fmt(gen.resistance_module_ohm, "%.4f"))
        self.show_result("limite", "oui" if gen.limite else "non")
        self.value = electrique_out(
            PortElectrique(gen.S_sortie_kVA, gen.U_V, amont=self.title))
        return self.value

    @staticmethod
    def _module_sandia(nom):
        """Fiche Sandia du module, ou refus nommé (nom inconnu, pvlib absent)."""
        try:
            import pvlib
        except ImportError as erreur:
            raise ValueError("Générateur PV : « %s » demande pvlib pour lire la fiche "
                             "du module (%s). Remplir « Tension à vide module » et "
                             "« Résistance série module » à la place." % (nom, erreur))
        base = pvlib.pvsystem.retrieve_sam("SandiaMod")
        if nom not in base:
            raise ValueError("Générateur PV : module %r absent de la base Sandia "
                             "(retrieve_sam('SandiaMod'))." % (nom,))
        return base[nom]
